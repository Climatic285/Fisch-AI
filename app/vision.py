"""Computer vision at reference resolution 640x360; no game memory access."""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
try:
    import cv2
except ImportError:
    cv2 = None

BASE = Path(__file__).resolve().parent
@dataclass
class Reel:
    left: int
    right: int
    fish: int | None
    y: int
    progress: float
    confidence: float
    progress_valid: bool = True  # False when only the active track/marker is visible
    source: str = "standard"  # finite detector path labels for local diagnostics
    @property
    def center(self): return (self.left + self.right) / 2

@dataclass
class Detection:
    kind: str = 'WAIT'
    shake: tuple[int,int] | None = None
    reel: Reel | None = None
    confidence: float = 0.0
    selected: bool = False  # confirmed cyan SHAKE outline in this frame
    selection_confidence: float = 0.0
    result: str = ""  # fresh result evidence is associated by Controller
    result_confidence: float = 0.0
    result_sampled: bool = True
    reel_visible: bool = False  # independent hint/track evidence, even without progress
    idle_visible: bool = False  # hotbar visible; corroborates a genuinely ended reel


def runs(mask, gap=0):
    p = np.flatnonzero(mask)
    if not len(p): return []
    chunks = np.split(p, np.where(np.diff(p)>gap+1)[0]+1)
    return [(int(a[0]), int(a[-1])+1, len(a)) for a in chunks]


def normalize(rgb):
    if rgb.shape[:2] == (360,640): return rgb
    if cv2 is not None:
        return cv2.resize(rgb,(640,360),interpolation=cv2.INTER_AREA if rgb.shape[1]>=640 else cv2.INTER_LINEAR)
    from PIL import Image
    return np.asarray(Image.fromarray(rgb).resize((640,360)))


def grayscale(rgb):
    if cv2 is not None: return cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)
    return rgb.astype(np.float32) @ np.array([.299,.587,.114],np.float32)


def template_scores(gray, weights):
    if cv2 is not None:
        return cv2.matchTemplate(gray, weights, cv2.TM_CCOEFF_NORMED)
    # Offline fallback, used to validate in an environment without OpenCV.
    from scipy.signal import fftconvolve
    h,w=weights.shape
    ones=np.ones((h,w),np.float32)
    sums=fftconvolve(gray,ones,mode='valid')
    sq=fftconvolve(gray**2,ones,mode='valid')
    numerator=fftconvolve(gray,weights[::-1,::-1],mode='valid')
    return numerator/np.sqrt(np.maximum(sq-sums**2/(h*w),1))


class Vision:
    def __init__(self, yolo_path=None, threshold=.45):
        self.weights=np.load(BASE/'shake_model.npz')['weight'].astype(np.float32)
        self.threshold=threshold
        self.yolo=None
        if yolo_path:
            from ultralytics import YOLO
            self.yolo=YOLO(yolo_path)
        self.prev_reel=None;self.reel_misses=0;self.reel_anchor_stamp=-1e9
        self.shake_filters=[]
        proto_path=BASE/'shake_prototypes.npz'
        self.prototypes=np.load(proto_path)['prototypes'] if proto_path.exists() else None
        def resize_filter(p,size):
            if cv2 is not None:out=cv2.resize(p,size,interpolation=cv2.INTER_LINEAR)
            else:
                from PIL import Image
                out=np.asarray(Image.fromarray(p).resize(size),dtype=np.float32).copy()
            out=out.astype(np.float32);out-=out.mean();out/=max(float(np.linalg.norm(out)),1e-6);return out
        for scale in (1.,.80,1.20,1.45):
            h,w=self.weights.shape;size=(max(8,round(w*scale)),max(5,round(h*scale)))
            weight=self.weights if scale==1. else resize_filter(self.weights,size)
            protos=None if self.prototypes is None else np.stack([resize_filter(p,size).ravel() for p in self.prototypes])
            self.shake_filters.append((scale,weight,protos))
        self._init_result_model()
        self._init_reel_hint()

    def _init_result_model(self):
        self.result_filters=[]
        path=BASE/'result_model.npz'
        if not path.exists():return
        with np.load(path) as data:
            sources=[*data['success'],data['loss_prefix'],data['loss_suffix']]
        def resize(p,scale):
            if scale==1:return p.astype(np.float32)
            h,w=p.shape;shape=(max(5,round(w*scale)),max(4,round(h*scale)))
            if cv2 is not None:a=cv2.resize(p,shape,interpolation=cv2.INTER_LINEAR)
            else:
                from PIL import Image
                a=np.asarray(Image.fromarray(p).resize(shape),dtype=np.float32).copy()
            a-=a.mean();a/=max(float(np.linalg.norm(a)),1e-6);return a
        for scale in (1.,.85,1.15,1.30):
            filters=[resize(p,scale) for p in sources]
            self.result_filters.append((scale,filters[:3],filters[3],filters[4]))

    def _init_reel_hint(self):
        self.hint_filters=[]
        path=BASE/'reel_hint_model.npz'
        if not path.exists():return
        with np.load(path) as data:
            for p in data['hint']:
                for scale in (1.,.85,1.15):
                    if scale==1:a=p.astype(np.float32)
                    else:
                        h,w=p.shape;shape=(round(w*scale),round(h*scale))
                        if cv2 is not None:a=cv2.resize(p,shape,interpolation=cv2.INTER_LINEAR)
                        else:
                            from PIL import Image
                            a=np.asarray(Image.fromarray(p).resize(shape),dtype=np.float32).copy()
                    a-=a.mean();a/=max(float(np.linalg.norm(a)),1e-6);self.hint_filters.append(a)

    def reel_hint(self,rgb):
        if not self.hint_filters:return False
        # The player's fixed "Click & Hold Anywhere!" instructional text,
        # independent of the progress stripe and moving fish.
        g=self._result_highpass(grayscale(rgb[238:344,272:369]))[1:-1,1:-1]
        for p in self.hint_filters:
            m=template_scores(g,p)
            if float(m.max())>=.70:return True
        return False

    @staticmethod
    def idle_hotbar(rgb):
        # Nine inventory slots have evenly spaced, sustained vertical outlines.
        # This is corroborating UI evidence, never evidence of a caught fish.
        g=grayscale(rgb[315:360,185:456])
        # All 24 candidate slot layouts use the same local edge map.
        # Batch them without prescribing an inventory size or reducing evidence.
        layouts=np.rint(np.array([318.,320.,322.])[None,:,None]-185+
                        (np.arange(10)-4.5)[None,None,:]*np.arange(20.,28.)[:,None,None]).astype(int).reshape(-1,10)
        for y in range(0,37,3):
            edges=np.percentile(np.abs(np.diff(g[y:y+9],axis=1)),40,axis=0)
            xs=layouts[(layouts[:,0]>=2)&(layouts[:,-1]<len(edges)-2)]
            if not len(xs):continue
            vals=np.max(edges[xs[:,:,None]+np.arange(-2,3)[None,None,:]],axis=2)
            if np.any(((vals>=15).sum(1)>=8)&(vals[:,0]>=12)&(vals[:,-1]>=12)):return True
        return False

    @staticmethod
    def _result_highpass(gray):
        if cv2 is not None:return gray-cv2.blur(gray,(3,3),borderType=cv2.BORDER_REPLICATE)
        a=np.pad(gray,1,mode='edge');h,w=gray.shape
        return gray-sum(a[dy:dy+h,dx:dx+w] for dy in range(3) for dx in range(3))/9.

    def find_result(self,rgb):
        if not self.result_filters:return '',0.
        # Search only the player's result notification band, not other
        # players' nametags, chat, inventory, or the top HUD.
        gray=grayscale(rgb[234:321,119:531]);g=self._result_highpass(gray)[1:-1,1:-1]
        best=('',0.)
        for scale,success,prefix,suffix in self.result_filters:
            for p in success:
                scores=template_scores(g,p);scores[:,max(1,330-120):]=0
                conf=float(scores.max())
                if conf>=.74 and conf>best[1]:best=('success',conf)
            # Loss: two different phrases on the same row, with the streak
            # number allowed to vary between them. Prefix alone is insufficient.
            m=template_scores(g,prefix);yy,xx=np.unravel_index(m.argmax(),m.shape);a=float(m[yy,xx])
            if a>=.70 and 65<=xx<=175:
                n=template_scores(g,suffix);y0=max(0,yy-3);y1=min(n.shape[0],yy+4)
                x0=max(0,xx+prefix.shape[1]-2);x1=min(n.shape[1],xx+prefix.shape[1]+round(39*scale))
                if y1>y0 and x1>x0:
                    b=float(n[y0:y1,x0:x1].max());certainty=min(a,b)
                    if b>=.70 and certainty>best[1]:best=('loss',certainty)
            if best[1]>=.86:return best[0],min(1.,best[1])
        return best[0],min(1.,best[1])

    @staticmethod
    def _prototype_score(gray,x,y,h,w,protos):
        if protos is None:return 0.
        from numpy.lib.stride_tricks import sliding_window_view
        y0=y-h//2-2;x0=x-w//2-2
        if y0<0 or x0<0 or y0+h+4>360 or x0+w+4>640:return 0.
        local=gray[y0:y0+h+4,x0:x0+w+4]
        windows=sliding_window_view(local,(h,w)).reshape(25,-1).copy();windows-=windows.mean(1,keepdims=True)
        windows/=np.maximum(np.linalg.norm(windows,axis=1,keepdims=True),1e-6)
        return float(np.max(windows@protos.T))

    @staticmethod
    def _ring_evidence(gray,x,y,radius):
        # Verify the surrounding circular UI, particularly on a brighter scene.
        angles=np.arange(24)*np.pi/12
        def samples(r):
            xs=np.clip(np.rint(x+np.cos(angles)*r).astype(int),0,639);ys=np.clip(np.rint(y+np.sin(angles)*r).astype(int),0,359)
            return gray[ys,xs]
        inner=samples(radius*.76);rim=samples(radius);outer=samples(radius*1.14)
        gradients=np.maximum(np.abs(rim-inner),np.abs(rim-outer));return float(np.median(gradients)),float(np.median(outer-inner))

    def find_selected_shake(self,rgb):
        """Independently locate the blue circular UI-navigation focus and verify SHAKE text.
        The center must be dark, the outline near-circular, and the learned text recognizable.
        This works even if the global SHAKE detector missed the current target.
        """
        a=rgb.astype(np.int16);r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
        mask=(r<170)&(g>125)&(b>170)&(b-r>48)&(g-r>28)&(b-g>-20)&(b-g<115)
        # Close small breaks caused by antialiasing and compression.
        if cv2 is not None:
            joined=cv2.morphologyEx(mask.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
            n,_,stats,_=cv2.connectedComponentsWithStats(joined,connectivity=8)
            boxes=[tuple(map(int,st[:4])) for st in stats[1:]]
        else:
            from scipy.ndimage import binary_closing,label,find_objects
            labs,n=label(binary_closing(mask,structure=np.ones((3,3))),np.ones((3,3)))
            boxes=[(x.start,y.start,x.stop-x.start,y.stop-y.start) for y,x in find_objects(labs)]
        candidates=[];gray=grayscale(rgb)
        for x,y,w,h in boxes:
            if not (19<=w<=78 and 19<=h<=78 and .70<=w/h<=1.43):continue
            cx=x+(w-1)/2;cy=y+(h-1)/2
            if not (15<cx<625 and 18<cy<326):continue
            rx=(w-1)/2;ry=(h-1)/2
            angles=np.arange(32)*2*np.pi/32
            annular=[]
            for rad in (.75,.82,.89,.96,1.03,1.10):
                xs=np.rint(cx+np.cos(angles)*rx*rad).astype(int).clip(0,639)
                ys=np.rint(cy+np.sin(angles)*ry*rad).astype(int).clip(0,359)
                annular.append(mask[ys,xs])
            coverage=float(np.any(annular,axis=0).mean())
            if coverage<.78:continue
            xx=np.arange(max(0,x),min(640,x+w));yy=np.arange(max(0,y),min(360,y+h))
            rr=((xx[None,:]-cx)/rx)**2+((yy[:,None]-cy)/ry)**2
            patch=gray[yy[:,None],xx[None,:]];inner=rr<.65**2
            if not inner.any() or float(np.median(patch[inner]))>145 or mask[yy[:,None],xx[None,:]][inner].mean()>.18:continue
            # Verify lettering at the center, not just blue color. Check all text scales
            # because UI size and screenshot aspect may vary.
            ix,iy=round(cx),round(cy);raw=0.
            for scale,weights,protos in self.shake_filters:
                th,tw=weights.shape
                if tw>w*.9 or th>h*.55:continue
                raw=max(raw,self._prototype_score(gray,ix,iy,th,tw,protos))
            if raw<.69:continue
            # A bright local text stroke inside the darker disc is a final guard.
            if float(np.percentile(patch[inner],95))-float(np.median(patch[inner]))<19:continue
            quality=.6*coverage+.4*raw
            if quality<.78:continue
            candidates.append((quality,(ix,iy)))
        if not candidates:return None,0.
        quality,pos=max(candidates)
        return pos,quality

    def find_shake(self,rgb,multiscale=True):
        gray=grayscale(rgb);best=None
        # First use the well-calibrated resolution; fallback scales accommodate UI scaling.
        for scale,weights,protos in self.shake_filters if multiscale else self.shake_filters[:1]:
            scores=template_scores(gray,weights);h,w=weights.shape
            scores[:max(0,18-h//2),:]=0;scores[max(0,306-h//2):,:]=0
            scores[:,:max(0,18-w//2)]=0;scores[:,max(0,622-w//2):]=0
            for _ in range(5):
                yy,xx=np.unravel_index(scores.argmax(),scores.shape);confidence=float(scores[yy,xx]);x=xx+w//2;y=yy+h//2
                # Weak learned scores require additional circle evidence.
                if confidence<max(.39,self.threshold-.04):break
                radius=max(13,round(18*scale));patch=gray[max(0,y-radius):min(360,y+radius+1),max(0,x-radius):min(640,x+radius+1)]
                text=gray[max(0,y-max(3,h//2)):min(360,y+max(3,h//2)+1),max(0,x-w//2):min(640,x+w//2+1)]
                if patch.size and text.size:
                    median=float(np.median(patch));contrast=float(np.percentile(text,90))-median;ring,disk=self._ring_evidence(gray,x,y,radius)
                    old_text=gray[max(0,y-5):min(360,y+5),max(0,x-14):min(640,x+14)]
                    baseline=scale==1 and confidence>=self.threshold and old_text.size and float(np.percentile(old_text,90))-median>27 and median<145
                    raw=self._prototype_score(gray,x,y,h,w,protos)
                    if scale!=1. and self.shake_filters[0][2] is not None:
                        bh,bw=self.shake_filters[0][1].shape
                        raw=max(raw,self._prototype_score(gray,x,y,bh,bw,self.shake_filters[0][2]))
                    # Text prototype matching is an independent guard: background labels,
                    # chat, quest text and hotbar patterns must not trigger expanded search.
                    extra=confidence>=max(.39,self.threshold-.04) and raw>=.73 and contrast>20 and median<190 and (raw>=.82 or ring>=5 or disk>=12)
                    if baseline or extra:
                        effective=confidence-(0.025 if scale!=1 else 0)
                        if best is None or effective>best[0]:best=(effective,(int(x),int(y)),confidence)
                        break
                scores[max(0,yy-15):yy+16,max(0,xx-25):xx+26]=0
            if scale==1. and best is not None and best[2]>=self.threshold:return best[1],best[2]
        if best is not None:return best[1],best[2]
        return None,0.

    def find_reel(self,rgb,allow_brown=True,colored_grace=2,hint=False):
        a=rgb.astype(np.int16); gray=grayscale(rgb)
        # Every standard/warm/white progress lookup is inside this fixed
        # reference region. Avoid reducing RGB over the whole scene; keep
        # full coordinates and exactly the same per-pixel bright predicate.
        region=a[260:356,180:460];red,green,blue=region[:,:,0],region[:,:,1],region[:,:,2]
        lo=np.minimum(np.minimum(red,green),blue);hi=np.maximum(np.maximum(red,green),blue)
        bright=np.zeros(a.shape[:2],dtype=bool);bright[260:356,180:460]=(lo>185)&(hi-lo<35)
        # Full-track geometry from the supplied video. Search around nominal Y.
        x0,x1=190,451
        candidates=[];progress_cache={}
        def progress_at(py):
            if py not in progress_cache:
                best=0.
                for p0,p1,pn in runs(bright[py-1:py+2,248:392].mean(0)>.66,gap=1):
                    if p0<=5 and p1>=4 and p1-p0<=144:
                        above=bright[max(0,py-5):py-3,248+p0:248+p1].mean()
                        below=bright[py+3:py+5,248+p0:248+p1].mean()
                        if max(above,below)<.55:best=max(best,(p1-p0)/140)
                progress_cache[py]=best
            return progress_cache[py]
        for y in range(280,311):
            col=bright[y-3:y+4,x0:x1].mean(0)>.69
            for l,r,n in runs(col,gap=12):
                width=r-l
                if not (30<=width<=215 and n/width>.68): continue
                left,right=l+x0,r+x0
                # White control rectangle has almost horizontal top and bottom.
                top=bright[y-9:y-6,left:right].mean(); bottom=bright[y+6:y+10,left:right].mean()
                center=bright[y-3:y+4,left:right].mean()
                if center < .65 or min(top,bottom)>.55: continue
                # Thin progress bar anchored near screen center, about 19px below.
                prog=0.; progress_y=None
                for py in range(y+16,y+25):
                    value=progress_at(py)
                    if value>prog:prog=min(1.,value);progress_y=py
                if progress_y is None: continue
                # Prefer center of the original control bar (roughly y=295).
                score=center+.20*(1-min(1,abs((progress_y-y)-19)/8))+.05*(1-min(1,abs(y-295)/15))
                candidates.append((score,left,right,y,prog))
        if not candidates:
            # When the marker leaves the control bar, it changes from white to
            # olive/brown and then dark red. Only track these colors in a known reel.
            prev=self.prev_reel
            if prev is None or not allow_brown or (self.reel_misses>=colored_grace and not hint):return None
            colored=self._track_colored_reel(a,gray,bright,prev,allow_no_progress=hint)
            if colored:return colored
            if hint:return self._track_white_without_progress(a,gray,bright,prev)
            return None
        _,left,right,y,prog=max(candidates)
        # Fish marker is a thin dark line extending through the white area.
        fish=self._white_interior_marker(gray,left,right,y)
        interior=fish is not None
        # The fish line can overlap the left/right boundary by a few pixels.
        # The interior search intentionally excludes that region; recover it
        # from a thin, dark vertical line extending beyond BOTH bar edges.
        if fish is None and allow_brown and self.prev_reel is not None:
            fish=self._white_edge_marker(a,gray,left,right,y,self.prev_reel)
        return Reel(left,right,fish,y,prog,.90 if interior else (.82 if fish is not None else .62))

    @staticmethod
    def _white_interior_marker(gray,left,right,y):
        # The same per-column contrast and vertical variance, in one batch.
        xs=np.arange(left+4,right-4)
        if not len(xs):return None
        row=gray[y-4:y+5].mean(0);v=gray[y-6:y+7,xs]
        side=((row[xs-4]+row[xs-3])*.5+(row[xs+2]+row[xs+3])*.5)*.5
        contrast=side-v.mean(0)
        good=np.flatnonzero((contrast>24)&(v.std(0)<36))
        if not len(good):return None
        return int(max((float(contrast[i]),int(xs[i])) for i in good)[1])

    @staticmethod
    def _white_edge_marker(a,gray,left,right,y,prev):
        width=right-left;old_width=prev.right-prev.left
        if abs(width-old_width)>max(9,.20*old_width) or abs(y-prev.y)>6:return None
        best=[]
        for x in set(range(left-5,left+6))|set(range(right-5,right+6)):
            if not 194<=x<=446:continue
            v=gray[y-5:y+6,x];value=float(np.median(v))
            if not 42<=value<=155 or float(np.std(v))>20:continue
            # A bright control edge alone has no dark vertical extension.
            # Require both shoulders and a cool-gray marker, not a directional arrow.
            color=np.median(a[y-5:y+6,x],axis=0)
            if color[2]-color[0]<5:continue
            interior=gray[y-5:y+6,x+2:x+5] if x<left+width/2 else gray[y-5:y+6,x-4:x-1]
            contrast=float(np.median(interior))-value
            if contrast<32:continue
            shoulders=[]
            for rows in (slice(y-10,y-7),slice(y+8,y+11)):
                c=gray[rows,x];flanks=gray[rows,x-4:x-1],gray[rows,x+2:x+5]
                shoulders.append(float(np.median(np.concatenate(flanks,axis=1))-np.median(c)))
            if min(shoulders)<7 or sum(shoulders)<22:continue
            distance=abs(x-prev.fish) if prev.fish is not None else 0
            score=.20*contrast+sum(shoulders)-.09*distance-.2*float(np.std(v))
            best.append((score,x))
        return max(best)[1] if best else None

    @staticmethod
    def _blank_progress_track(a,y):
        """Independent narrow, empty-looking progress trough. Not a progress value.

        New reels can begin before any light fill is present. Require a nearly
        full-width, shallow dark rectangle with independently contrasted rows
        above AND below, not arbitrary dark scenery or the control track.
        """
        for py in range(y+16,min(351,y+25)):
            mid=np.median(a[py-1:py+2,248:392],axis=0)
            above=np.median(a[py-5:py-3,248:392],axis=0)
            below=np.median(a[py+3:py+5,248:392],axis=0)
            shade=np.median(mid,axis=0)
            if shade.mean()>82:continue
            valid=(np.max(np.abs(mid-shade),axis=1)<=16)&(above.mean(1)-mid.mean(1)>=18)&(below.mean(1)-mid.mean(1)>=18)
            if any(l<=6 and r>=136 and n>=126 for l,r,n in runs(valid,gap=2)):
                return True
        return False

    @staticmethod
    def _marker_extensions(a,x,y,value):
        """Two adjacent thin contrast rows on either side of the control strip.
        A 1–2 px difference between candidate y and actual y is expected.
        """
        strengths=[]
        for rows in (range(y-10,y-5),range(y+6,y+11)):
            evidence=[]
            for yy in rows:
                stripe=a[yy,x-5:x+6];v=stripe[5]
                first=np.median(stripe[:3],axis=0);second=np.median(stripe[-3:],axis=0)
                if np.max(np.abs(v-value))>30 or np.max(np.abs(first-second))>26 or np.sum(np.max(np.abs(stripe-v),axis=1)<=18)>5:
                    evidence.append(0.);continue
                evidence.append(float(min(np.max(np.abs(v-first)),np.max(np.abs(v-second)))))
            strength=max(min(one,two) for one,two in zip(evidence,evidence[1:]))
            if strength<15:return None
            strengths.append(strength)
        return sum(strengths)

    @staticmethod
    def _geometry_edge_marker(a,left,right,y,known=None):
        """Thin marker overlapping a colored rectangle's border.

        Away from the main fill its two extensions have contrast against
        BOTH sides; a simple rectangle edge, arrow or broad effect cannot
        substitute for the fish. No previous fish position is reused.
        """
        candidates=[]
        for x in sorted(set(range(left-4,left+5))|set(range(right-4,right+5))):
            if not 200<=x<=440:continue
            mid=a[y-6:y+7,x].astype(float);value=np.median(mid,axis=0)
            if np.max(np.std(mid,axis=0))>27:continue
            inward=a[y-4:y+5,x+3:x+6] if x<(left+right)/2 else a[y-4:y+5,x-5:x-2]
            contrast=float(np.max(np.abs(np.median(inward,axis=(0,1))-value)))
            if contrast<24:continue
            strength=Vision._marker_extensions(a,x,y,value)
            if strength is None:continue
            distance=abs(x-known.fish) if known and known.fish is not None else 0
            candidates.append((contrast*.25+strength-.03*distance,x))
        return max(candidates)[1] if candidates else None

    def _geometry_reel(self,rgb,known=None,allow_no_progress=False,strict=False):
        """Shape/contrast candidate independent of hue; callers require the reel hint.
        Track and progress locations are still the established 640x360 layout.
        """
        a=rgb.astype(np.int16);g=grayscale(rgb);x0,x1=196,445
        candidates=[]
        for y in range(280,312,2):
            line=np.median(a[y-3:y+4,x0:x1],axis=0)
            dark=line[line.mean(1)<82]
            if len(dark)<24:continue
            # Most common coarse dark-track colour, not the surrounding scene.
            colors,counts=np.unique((dark//8).astype(np.int16),axis=0,return_counts=True)
            dominant=colors[np.argmax(counts)]
            bg=np.median(dark[np.max(np.abs(dark//8-dominant),axis=1)<=1],axis=0)
            diff=np.max(np.abs(line-bg),axis=1)
            for l,r,n in runs(diff>=26,gap=8):
                w=r-l;extreme=not 30<=w<=215
                # The hint-confirmed geometry path can handle very narrow or
                # nearly full-width control bars. Keep the standard detector
                # unchanged and demand stronger marker/rectangle evidence.
                if not 16<=w<=225 or n/w<(.9 if extreme else .82):continue
                if known and not .75*(known.right-known.left)<=w<=1.28*(known.right-known.left):continue
                left,right=l+x0,r+x0
                rect=a[y-3:y+4,left:right];fill=np.median(rect,axis=(0,1))
                if np.max(np.abs(fill-bg))<26:continue
                uniform=(np.max(np.abs(rect-fill),axis=2)<23).mean()
                outside=np.concatenate((line[:max(0,l-3)],line[min(len(line),r+3):]),axis=0)
                if len(outside)<18 or uniform<(.80 if extreme else .72) or (np.max(np.abs(outside-bg),axis=1)<24).mean()<.70:continue
                # A shallow rectangular fill has horizontal edges above and below.
                top=np.median(a[y-11:y-8,left:right],axis=(0,1));bottom=np.median(a[y+9:y+12,left:right],axis=(0,1))
                if min(np.max(np.abs(top-fill)),np.max(np.abs(bottom-fill)))<15:continue
                # Find a thin progress stripe anchored to the fixed left end.
                progs=[]
                for py in range(y+16,min(351,y+25)):
                    mid=np.median(a[py-1:py+2,248:392],axis=0)
                    top2=np.median(a[py-5:py-3,248:392],axis=0)
                    bot2=np.median(a[py+3:py+5,248:392],axis=0)
                    contrast=np.minimum(np.max(np.abs(mid-top2),axis=1),np.max(np.abs(mid-bot2),axis=1))
                    stripe=(contrast>=36)&(mid.mean(1)>top2.mean(1)+12)&(mid.mean(1)>bot2.mean(1)+12)&(mid.max(1)>=140)
                    for pl,pr,pn in runs(stripe,gap=1):
                        if pl<=5 and pn>=4 and pr-pl<=144 and pn/(pr-pl)>.85:
                            progs.append((1-abs(py-y-19)/10,min(1.,(pr-pl)/140)))
                # A known reel may retain geometry while its progress is
                # occluded; an initial reel needs the independent hint plus
                # a visibly empty trough. Neither creates a fake progress.
                empty=not progs and allow_no_progress and self._blank_progress_track(a,y)
                if not progs and not (empty or (known is not None and allow_no_progress and abs(y-known.y)<=6)):continue
                if strict and (not progs or known is None or abs(y-known.y)>6):continue
                ps,prog=max(progs) if progs else (0.,known.progress if known is not None else 0.)
                # A narrow, vertically consistent marker, with two matching flanks.
                markers=[]
                # Vectorized scan: one median/variance calculation for all
                # columns, then expensive extension checks only for candidates.
                xs=np.arange(x0+4,x1-4)
                center=a[y-6:y+7,xs,:].astype(float)
                value=np.median(center,axis=0)
                f1=np.median(np.concatenate((a[y-3:y+4,xs-4,:],a[y-3:y+4,xs-3,:]),axis=0),axis=0)
                f2=np.median(np.concatenate((a[y-3:y+4,xs+2,:],a[y-3:y+4,xs+3,:]),axis=0),axis=0)
                delta=np.max(np.abs(value-(f1+f2)/2),axis=1)
                good=(np.abs(xs-left)>=5)&(np.abs(xs-right)>=5)&(np.max(np.abs(f1-f2),axis=1)<=20)&(delta>=24)&(np.max(np.std(center,axis=0),axis=1)<30)
                for i in np.flatnonzero(good):
                    x=int(xs[i])
                    if (strict or empty or extreme) and self._marker_extensions(a,x,y,value[i]) is None:continue
                    markers.append((float(delta[i])-.03*abs(x-(known.fish if known and known.fish is not None else x)),x))
                fish=max(markers)[1] if markers else self._geometry_edge_marker(a,left,right,y,known)
                if fish is None:continue
                score=uniform+.25*ps-.015*abs(y-295)
                quality=.84 if progs else (.82 if empty else .77)
                source='recent_geometry' if strict else ('geometry' if progs else ('empty_track' if empty else 'hint_track'))
                candidates.append((score,Reel(left,right,fish,y,prog,quality,bool(progs),source)))
        return max(candidates,key=lambda it:it[0])[1] if candidates else None

    def _hinted_geometry(self,rgb,known=None,hint=False):
        if not (hint or self.reel_hint(rgb)):return None
        return self._geometry_reel(rgb,known,allow_no_progress=True)

    def _track_white_without_progress(self,a,gray,bright,prev):
        # The instructional prompt confirms REEL independently. Recover the
        # moving white rectangle and marker even when the progress stripe
        # is momentarily occluded, without inventing a progress reading.
        opts=[];x0,x1=190,451;old_width=prev.right-prev.left
        for y in range(max(278,prev.y-10),min(327,prev.y+11)):
            col=bright[y-3:y+4,x0:x1].mean(0)>.69
            for l,r,n in runs(col,gap=12):
                w=r-l
                if not (.78*old_width<=w<=1.22*old_width and n/w>=.70):continue
                l+=x0;r+=x0
                rect=bright[y-3:y+4,l:r]
                if rect.mean()<.68:continue
                outside=np.concatenate((gray[y-3:y+4,x0:max(x0,l-3)].ravel(),gray[y-3:y+4,min(x1,r+3):x1].ravel()))
                if outside.size<50 or np.median(outside)>108:continue
                top=bright[y-9:y-6,l:r].mean();bottom=bright[y+6:y+10,l:r].mean()
                if min(top,bottom)>.55:continue
                score=float(rect.mean())-.4*abs(w-old_width)/old_width-.012*abs(y-prev.y)
                opts.append((score,l,r,y))
        if not opts:return None
        _,left,right,y=max(opts);fish=self._white_interior_marker(gray,left,right,y)
        if fish is None:fish=self._white_edge_marker(a,gray,left,right,y,prev)
        return Reel(left,right,fish,y,prev.progress,.78 if fish is not None else .52,False,'hint_track')

    def _track_colored_reel(self,a,gray,bright,prev,allow_no_progress=False):
        red,green,blue=a[:,:,0],a[:,:,1],a[:,:,2]
        # Include the observed olive (79,69,55) and dark red (79,32,37).
        # Color alone is never enough to establish a new reel.
        warm=(red>=45)&(red<=165)&(red-green>=3)&(red-blue>=12)&(green-blue>=-22)
        x0,x1=196,445;old_width=prev.right-prev.left
        options=[]
        for y in range(max(278,prev.y-6),min(321,prev.y+7)):
            col=warm[y-3:y+4,x0:x1].mean(0)>.69
            for l,r,n in runs(col,gap=18):
                width=r-l
                if not (.78*old_width<=width<=1.17*old_width and n/width>.70):continue
                left,right=l+x0,r+x0
                rect=a[y-3:y+4,left:right]
                med=np.median(rect,axis=(0,1))
                if not (45<=med[0]<=165 and med[0]-med[1]>=3 and med[0]-med[2]>=12):continue
                # A broad, nearly flat warm rectangle bordered by a dark track.
                uniform=float((np.max(np.abs(rect-med),axis=2)<19).mean())
                outside=np.concatenate((gray[y-3:y+4,x0:max(x0,left-3)].ravel(),
                                        gray[y-3:y+4,min(x1,right+3):x1].ravel()))
                if outside.size<50 or np.median(outside)>77 or uniform<.58:continue
                # Verify a thin white progress stripe at the correct vertical offset.
                progs=[]
                for py in range(y+16,min(356,y+25)):
                    for pl,pr,pn in runs(bright[py-1:py+2,248:392].mean(0)>.62,gap=1):
                        if pl<=5 and pr-pl>=2:
                            above=bright[max(0,py-5):py-3,248+pl:248+pr].mean()
                            below=bright[py+3:py+5,248+pl:248+pr].mean()
                            if max(above,below)<.55:progs.append((1-abs(py-y-19)/10,min(1.,(pr-pl)/140)))
                if not progs and not allow_no_progress:continue
                offset_score,prog=max(progs) if progs else (0.,prev.progress)
                valid=bool(progs)
                score=uniform+.24*n/width+.2*offset_score-.45*abs(width-old_width)/old_width-.015*abs(y-prev.y)
                options.append((score,left,right,y,prog,valid))
        if not options:return None
        _,left,right,y,prog,valid=max(options)
        # The marker is a narrow, vertically consistent bluish/gray stripe:
        # dark on white and lighter than the surrounding dark track.
        row=gray[y-3:y+4].mean(0);xs=np.arange(x0+4,x1-4)
        v=gray[y-4:y+5,xs];side=((row[xs-4]+row[xs-3])*.5+(row[xs+2]+row[xs+3])*.5)*.5
        contrast=v.mean(0)-side;color=a[y-4:y+5,xs,:].mean(0);cool=color[:,2]-color[:,0]
        good=np.flatnonzero(((xs<left-2)|(xs>right+2))&(contrast>=13)&(v.std(0)<28)&(cool>=3))
        distance=np.abs(xs-prev.fish) if prev.fish is not None else np.zeros(len(xs))
        score=contrast+.18*cool-.06*distance
        fish=max((float(score[i]),int(xs[i])) for i in good)[1] if len(good) else None
        return Reel(left,right,fish,y,prog,.78 if fish is not None else .52,valid,'warm_track')

    def _yolo_shake(self,rgb):
        if self.yolo is not None:
            result=self.yolo.predict(rgb[:,:,::-1].copy(),imgsz=640,conf=.70,verbose=False)[0]
            for box in result.boxes:
                name=str(result.names[int(box.cls.item())]).lower()
                if name=='shake':
                    x0,y0,x1,y1=map(float,box.xyxy[0].tolist());x=int((x0+x1)/2);y=int((y0+y1)/2)
                    if 15<x<625 and 18<y<326:return Detection('SHAKE',shake=(x,y),confidence=float(box.conf.item()))
        return None

    def detect(self,rgb,reel_active=None,scan_result=True,stamp=None):
        rgb=normalize(rgb)
        early=stamp is not None and reel_active is False and self.prev_reel is not None and 0<=stamp-getattr(self,'white_stamp',-100)<=.45
        if early:reel_active=True
        self.provisional_reel=early
        hint=self.reel_hint(rgb) if reel_active is True else False
        # A special effect can cover the instruction text. Only a recent
        # independently verified reel may use the strict shape+progress
        # fallback; that fallback cannot refresh its own anchor.
        self.allow_recent_geometry=bool(reel_active is True and stamp is not None and 0<=stamp-self.reel_anchor_stamp<=.80)
        self.recent_geometry_used=False
        d=self._detect_state(rgb,reel_active,hint)
        if stamp is not None:
            if not self.recent_geometry_used and d.reel and d.reel.fish is not None and d.reel.confidence>=.80:
                self.reel_anchor_stamp=stamp
            elif reel_active is False and d.kind!='REEL':self.reel_anchor_stamp=-1e9
        d.reel_visible=d.kind=='REEL' or hint
        if stamp is not None and not early and reel_active is False and d.reel and d.reel.confidence>=.8:self.white_stamp=stamp
        if not d.reel_visible and d.kind=='WAIT':d.idle_visible=self.idle_hotbar(rgb)
        d.result_sampled=scan_result
        if scan_result:d.result,d.result_confidence=self.find_result(rgb)
        return d

    def _detect_state(self,rgb,reel_active=None,hint=False):
        # Explicit live state: during casting/bite, SHAKE gets priority. The brown
        # fallback is reserved exclusively for a current, already confirmed reel.
        # None keeps the offline replay state inferred from recent frames.
        waiting=reel_active is False
        if waiting:
            self.prev_reel=None;self.reel_misses=0
            selected,quality=self.find_selected_shake(rgb)
            if selected:return Detection('SHAKE',shake=selected,confidence=quality,selected=True,selection_confidence=quality)
            pos,conf=self.find_shake(rgb)
            # A bright arrow on the control bar sometimes looks like SHAKE
            # lettering. If the apparent text lies on the actual bar, prefer
            # strong simultaneous reel geometry (but genuine blue selection
            # and normal SHAKE elsewhere still keep their priority).
            near_track=pos is not None and 185<=pos[0]<=455 and 270<=pos[1]<=321
            if pos and conf>=self.threshold and not near_track:
                return Detection('SHAKE',shake=pos,confidence=conf)
            reel=self.find_reel(rgb,allow_brown=False)
            if reel is None or reel.fish is None:
                geometric=self._hinted_geometry(rgb)
                if geometric is not None:reel=geometric
            overlap=bool(pos and reel and reel.fish is not None and reel.confidence>=.80 and
                         185<=pos[0]<=455 and abs(pos[1]-reel.y)<=13)
            if pos and not overlap and (conf>=self.threshold or reel is None or reel.confidence<.8):
                return Detection('SHAKE',shake=pos,confidence=conf)
        else:
            reel=self.find_reel(rgb,allow_brown=True,colored_grace=120 if reel_active is True else 2,hint=hint)
            # A zero-fill acquisition remains provisional until the
            # controller's 3-frame confirmation. A lower-confidence warm or
            # white continuation must re-prove the empty trough in this phase.
            provisional=getattr(self,'provisional_reel',False) and reel is not None and not reel.progress_valid and reel.confidence<.80
            if (reel is None or reel.fish is None or provisional) and hint:
                geometric=self._hinted_geometry(rgb,self.prev_reel,hint=True)
                if geometric is not None and (not provisional or geometric.confidence>=reel.confidence):reel=geometric
            elif (reel is None or reel.fish is None) and getattr(self,'allow_recent_geometry',False) and self.prev_reel is not None:
                geometric=self._geometry_reel(rgb,self.prev_reel,allow_no_progress=False,strict=True)
                if geometric is not None:reel=geometric;self.recent_geometry_used=True
        if reel:
            self.prev_reel=reel;self.reel_misses=0
            return Detection('REEL',reel=reel,confidence=reel.confidence)
        recent_reel=self.prev_reel
        self.reel_misses+=1
        if self.reel_misses>=(120 if reel_active is True else 2) and not hint:self.prev_reel=None
        if not waiting:
            selected,quality=self.find_selected_shake(rgb)
            if selected:return Detection('SHAKE',shake=selected,confidence=quality,selected=True,selection_confidence=quality)
            pos,conf=self.find_shake(rgb)
            if pos:
                if reel_active is True and recent_reel and 185<=pos[0]<=455 and abs(pos[1]-recent_reel.y)<=13:
                    return Detection()
                return Detection('SHAKE',shake=pos,confidence=conf)
        if waiting and pos:return Detection('SHAKE',shake=pos,confidence=conf)
        return self._yolo_shake(rgb) or Detection()

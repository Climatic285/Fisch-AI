# Fisch AI Mac • 1.5.1 Beta

Az Apple menü „A Mac névjegye” ablakában ellenőrizd a chipet. Apple M sorozathoz az arm64, Intel processzorhoz az x86_64 (x64) lemezkép tartozik.

1. Nyisd meg a DMG-t vagy csomagold ki a Mac ZIP-et, húzd a FischAI alkalmazást az Applications mappába. A csomaghoz nincs Apple Developer ID és közjegyzői hitelesítés. A macOS blokkolhatja az indítást. Ne kapcsold ki a Gatekeepert. Ha nem indul, a forrásból is futtathatod.
2. A Rendszerbeállítások → Adatvédelem és biztonság alatt a képfelismeréshez képernyőfelvétel, az F9-hez bevitelfigyelés, az aktív vezérléshez kisegítő lehetőségek szükségesek. Csak a kívánt módhoz adj engedélyt. Indítsd újra az alkalmazást a változtatás után.
3. Elsőként a Kalibrációval próbáld ki, az egér és a billentyűzet automatikus vezérlése maradjon kikapcsolva. A Roblox legyen előtérben, lehetőleg 16:9-ben. A teljes képernyős külön Space helyett azonos íróasztalon, ablakban tesztelj. A címsor levágása közelítő. Ha a jelölés pontatlan, ne kapcsold be a vezérlést.
4. Leállítás F9, médiabillentyűknél Fn + F9. Próbáld ki még a kalibrációban. F6 megfigyelés, F7 jóváhagyott terv, F8 horgászat. A Mac a Dockba minimalizál. A UI Navigation billentyű fizikai helye a kiosztás szerint eltérhet. A helyi tanítás CPU-n fut.

A mentések a ~/Library/Application Support/FischAI mappába kerülnek. A közösségi kliens alapból ki van kapcsolva. A külön szerverhez a forrásból futtasd a python community_server.py parancsot. A KOZOSSEG.md Windows-útvonalai helyett a ~/.fisch-community könyvtárat használd.

## Futtatás forrásból

A projekt gyökerében, Tk-t tartalmazó Python 3.12-vel:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt pyobjc-framework-Quartz==11.1
python app/main.py --demo
python app/main.py
```

A bash build-mac.sh parancs a futtató Mac architektúrájára készít csomagot. Az automatikus tesztek nem vezérlik a játékot. A képrögzítés, a Retina koordináták és a billentyűk működését valódi Roblox-ablakban külön kell ellenőrizni.


## Automatikus frissítés

Az automatikus telepítés v1.5.1-től külön bekapcsolható. Csak a szabványos, írható `/Applications/FischAI.app` vagy `~/Applications/FischAI.app` hely támogatott. A GitHub ZIP-csomag ellenőrzése után a frissítő az appot külön helyen bontja ki, ellenőrzi, és cseréli. Nem kér magasabb jogosultságot; nem írható hely vagy transzlokált app esetén kézi telepítés marad. A hozzáférési engedélyek újbóli jóváhagyása szükséges lehet. A folyamat szimulált tesztekkel ellenőrzött, valódi végpontok közötti automatikus Mac frissítés még nincs igazolva.

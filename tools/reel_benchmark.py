"""Deterministic, approximate numerical REEL control benchmark (no game inputs).
Run with PYTHONPATH=app python tools/reel_benchmark.py.
For historical comparison, point PYTHONPATH at the old checkout's app folder.
The simulated motion is not a verified model of Fisch physics; the output is
fraction of time tracked within the control bar, NOT live fish-catch success.
"""
import argparse
import numpy as np
from main import Controller
from vision import Detection, Reel

class FakeInput:
    def __init__(self): self.down = False
    def press(self): self.down = True
    def release(self): self.down = False
    def move(self, *_): pass
    def click(self, *_): pass


def run(seed, width, accel, lag, noisy):
    rng = np.random.default_rng(seed)
    io = FakeInput(); controller = Controller(io, confirm_reel=False, auto_cast=False)
    controller.reset(0)
    fish = center = 320.; fv = cv = t = 0.; state = .15; dt = .04
    inside = 0; errors = []; commands = []
    target_speed = rng.uniform(-170, 170); switch = 0.
    for _ in range(600):
        if t >= switch:
            target_speed = rng.uniform(-180, 180); switch = t + rng.uniform(.25, 1.3)
        fv += (target_speed - fv) * .16; fish += fv * dt
        if fish < 200 or fish > 440:
            fish = np.clip(fish, 200, 440); target_speed = -target_speed; fv = -fv*.6
        commands.append(io.down); applied = commands[max(0, len(commands)-1-lag)]
        cv = np.clip(cv + (accel if applied else -accel)*dt, -190, 190)*.965; center += cv*dt
        if center < 196+width/2 or center > 445-width/2:
            center = np.clip(center, 196+width/2, 445-width/2); cv = 0.
        ok = abs(fish-center) <= width/2; inside += ok; errors.append(abs(fish-center)/width)
        state = np.clip(state+(.007 if ok else -.011), 0., 1.); t += dt
        if noisy and rng.random() < .05:
            detection = Detection(reel_visible=True)
        else:
            jitter = rng.normal(0, 1.1) if noisy else 0
            detection = Detection('REEL', reel=Reel(round(center-width/2), round(center+width/2),
                          round(fish+jitter), 295, float(state), .9), reel_visible=True)
        controller.tick(detection, t)
    return inside/600, float(np.mean(errors)), int(controller.phase == 'PAUSED')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', type=int, default=20, choices=range(1, 101), metavar='1..100')
    args = parser.parse_args()
    print('Synthetic benchmark only (24 seconds per scenario); no live catch rate.')
    print('Width | In-bar time | Mean normalized error | Paused')
    for width in (48, 76, 124, 170):
        rows = [run(seed, width, accel, lag, noise) for seed in range(args.seeds)
                for accel in (160, 280, 420) for lag in (0, 2) for noise in (False, True)]
        a, b, c = np.mean(rows, axis=0)
        print(f'{width:5} | {100*a:10.2f}% | {b:21.3f} | {100*c:5.2f}% ({len(rows)} scenarios)')

if __name__ == '__main__': main()

"""Synthetic geometry-only speed check; not the live screen capture rate.
Run from the repository root with PYTHONPATH=app python tools/geometry_benchmark.py.
To compare versions, set PYTHONPATH to the other checkout's app directory.
"""
import statistics
import time
from vision import Vision
from test_colored_reel import colored


def main():
    model=Vision()
    frames=[colored(color=c,y=295,fish=x,progress=.46)
            for c in [(20,180,190),(110,50,160),(79,69,55)] for x in (385,400,415)]
    times=[]
    for _ in range(5):
        for frame in frames:
            start=time.perf_counter();result=model._geometry_reel(frame)
            times.append((time.perf_counter()-start)*1000)
            assert result and result.fish is not None, 'Missing marker in a synthetic image'
    print(f'{len(times)} geometry calls: median {statistics.median(times):.2f} ms, mean {statistics.mean(times):.2f} ms')

if __name__=='__main__':main()

"""Repeatable synthetic workload; does not measure production performance."""
import argparse, json, random, statistics, time
from correlate import correlate

def run(count, repeats):
    rng=random.Random(42)
    events=[{"timestamp":rng.randrange(86400),"service":str(rng.randrange(100))} for _ in range(count)]
    timings=[]
    for _ in range(repeats):
        start=time.perf_counter()
        groups=correlate(events)
        timings.append(time.perf_counter()-start)
        assert sum(len(g["events"]) for g in groups)==count
    return {"events":count,"repeats":repeats,"median_seconds":statistics.median(timings),"samples_seconds":timings}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--count",type=int,default=10000)
    p.add_argument("--repeats",type=int,default=5)
    a=p.parse_args()
    if not 1<=a.count<=1000000 or not 1<=a.repeats<=20:
        p.error("count or repeats outside safe bounds")
    print(json.dumps(run(a.count,a.repeats),indent=2))

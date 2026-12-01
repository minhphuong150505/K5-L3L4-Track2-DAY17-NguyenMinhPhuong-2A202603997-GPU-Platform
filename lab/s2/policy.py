from __future__ import annotations
import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5

@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float

def policy_cpu(obs: Obs, mem: dict) -> int:
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired

def policy_queue(obs: Obs, mem: dict) -> int:
    current = obs.ready + obs.starting
    prev_wait = mem.get("prev_waiting", obs.waiting)
    arrival_now = max(0.0, float(obs.waiting - prev_wait + obs.running))
    old_rate = mem.get("arrival_rate", arrival_now)
    arrival_rate = 0.5 * float(old_rate) + 0.5 * arrival_now
    mem["prev_waiting"] = obs.waiting
    mem["arrival_rate"] = arrival_rate

    demand_rate = arrival_rate * 1.15 + obs.waiting / 2.0
    desired = math.ceil(demand_rate / max(obs.capacity, 1e-6))
    desired = max(MIN_WORKERS, min(MAX_WORKERS, desired))

    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    # Keep the scale-down recommendation stable for at least 30s and at least one cold-start interval.
    down_window = max(30.0, float(obs.cold_s))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= down_window]
    if desired < current:
        desired = max(d for _, d in hist)
    return max(MIN_WORKERS, min(MAX_WORKERS, desired))

POLICIES = {"cpu": policy_cpu, "queue": policy_queue}

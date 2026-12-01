from __future__ import annotations
import asyncio
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from itertools import repeat

def _invoke_task(fn, task):
    return fn(*task)

def run_sequential(fn, tasks, n=1):
    return [fn(*task) for task in tasks]

def run_threads(fn, tasks, n):
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(_invoke_task, repeat(fn), tasks))

def run_processes(fn, tasks, n):
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=n, mp_context=ctx) as ex:
        return list(ex.map(_invoke_task, repeat(fn), tasks))

async def run_async(afn, tasks, n):
    if n < 1:
        raise ValueError("n must be >= 1")
    sem = asyncio.Semaphore(n)
    async def one(task):
        async with sem:
            return await afn(*task)
    return await asyncio.gather(*(one(task) for task in tasks))

RUNNERS = {"sequential": run_sequential, "threads": run_threads, "processes": run_processes}

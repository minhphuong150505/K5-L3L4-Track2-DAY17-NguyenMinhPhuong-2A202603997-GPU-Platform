from __future__ import annotations
import hashlib

def shard_key(parcel_id: str) -> str:
    return parcel_id

def shard_of(key: str, n: int) -> int:
    if n < 1:
        raise ValueError("n must be >= 1")
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % n

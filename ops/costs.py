"""Illustrative 30-day media budget. Decimal GB. See docs/storage.md."""

import sys
from math import ceil


def estimate(n, traffic=1):
    objects = 7 * n
    stored = 0.00092 * n
    db = 0.000016 * n
    changes = 0.05
    storage = stored * (1 + changes / 30)
    writes = objects * changes * 2
    checks = objects * changes
    # One full export a month, plus bounded image checks
    admin = stored + stored * changes
    requests = objects + checks
    views = n * traffic * 23
    transfer = n * traffic * 0.0014
    reads = views + requests
    r2 = (
        max(0, ceil(storage) - 10) * 0.0185
        + max(0, ceil(writes / 1e6) - 1) * 4.5
        + max(0, ceil(reads / 1e6) - 10) * 0.36
    )
    b2 = max(0, storage - 10) * 0.00695 + max(0, transfer + admin - 3 * storage) * 0.01
    oss = storage * 0.15 + admin * 0.5 + (writes + requests) * 0.000001
    direct = oss + transfer * 0.5 + views * 0.000001
    # Only public traffic goes to this hypothetical CDN
    cdn = (
        oss
        + transfer * (0.24 + 0.2 * 0.15)
        + views * 0.2 * 0.000001
        + max(0, views - 5e6) * 0.05 / 10000
    )
    return [n, db, storage, transfer, admin, writes, reads, r2, b2, direct, cdn]


if __name__ == "__main__":
    print(
        "recipes DB_GB media_GB views_GB export_and_check_GB writes reads R2_USD B2_USD OSS_CNY CDN_CNY"
    )
    for n in (10000, 100000, 1000000):
        print(*(round(v, 3) for v in estimate(n, float(sys.argv[1]) if len(sys.argv) > 1 else 1)))

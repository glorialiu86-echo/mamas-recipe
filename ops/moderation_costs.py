"""Planning scenarios only. No vendor calls or account data."""

import sys


def estimate(users, review_rate=0.02):
    submissions = users * 0.20
    text = 2 * submissions
    images = submissions
    cases = submissions * review_rate
    appeals = cases * 0.1
    hours = (cases * 3 + appeals * 8) / 60
    return (
        users,
        submissions,
        cases,
        appeals,
        hours,
        hours * 50,
        (7.5 * text + 15 * images) / 10000,
        (15 * text + 30 * images) / 10000,
        (2.2 * text + 1.50 * images) / 1000,
    )


if __name__ == "__main__":
    rate = float(sys.argv[1]) if len(sys.argv) > 1 else 0.02
    if not 0 <= rate <= 1:
        raise SystemExit("Expected a fraction from 0 to 1")
    print(
        "MAU submissions cases appeals hours labor_CNY ali_standard_CNY ali_global_CNY tencent_CNY"
    )
    for users in (1000, 10000, 100000, 1000000):
        print(*(round(v, 2) for v in estimate(users, rate)))

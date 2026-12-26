"""Planning scenarios only. No vendor calls or account data."""

import argparse
from fractions import Fraction
from math import ceil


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


def compare(posts, segments, images, risk, cases):
    # Round once per input type, not once per post. Count independent uploads.
    for plan, text_rate, image_rate in (
        ("rules", 0, 0),
        ("risk", risk, risk),
        ("new_images", risk, 1),
        ("full", 1, 1),
    ):
        texts = ceil(posts * segments * text_rate)
        pictures = ceil(posts * images * image_rate)
        yuan = (15 * texts + 45 * pictures) / 10000
        usd = (0.30 * texts + 1.20 * pictures) / 1000
        hours = posts * cases * 3.8 / 60
        yield plan, texts, pictures, yuan, usd, hours, hours * 50, yuan + hours * 50


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rate", nargs="?", type=Fraction, help="case fraction, default 0.01")
    parser.add_argument("--posts", type=int, default=10000)
    parser.add_argument("--segments", type=Fraction, default=2)
    parser.add_argument("--images", type=Fraction, default=3)
    parser.add_argument("--risk", type=Fraction, default=Fraction(1, 10))
    parser.add_argument("--legacy-mau", action="store_true", help="historical one-image MAU table")
    args = parser.parse_args()
    if args.rate is not None and not 0 <= args.rate <= 1 or not 0 <= args.risk <= 1:
        parser.error("rates must be fractions from 0 to 1")
    if min(args.posts, args.images, args.segments) < 0:
        parser.error("counts cannot be negative")
    if args.legacy_mau:
        print(
            "MAU submissions cases appeals hours labor_CNY ali_standard_CNY ali_global_CNY tencent_CNY"
        )
        for users in (1000, 10000, 100000, 1000000):
            print(
                *(
                    round(v, 2)
                    for v in estimate(users, float(args.rate) if args.rate is not None else 0.02)
                )
            )
    else:
        cases = args.rate if args.rate is not None else Fraction(1, 100)
        print("plan text_calls image_calls API_CNY API_USD hours labor_CNY total_CN_CNY")
        for name, texts, images, *values in compare(
            args.posts, args.segments, args.images, args.risk, cases
        ):
            print(name, texts, images, *(f"{value:.2f}" for value in values))

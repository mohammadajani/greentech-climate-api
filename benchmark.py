"""Measure a small workload against a deployment you control."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from math import ceil
import os
from statistics import median
from time import perf_counter
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("endpoint")
    parser.add_argument("city")
    parser.add_argument("--requests", type=int, default=20, choices=range(1, 51), metavar="1–50")
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 6), metavar="1–5")
    args = parser.parse_args()
    url = urlsplit(args.endpoint)
    if url.scheme != "https" or not url.hostname or url.query or url.fragment or url.username:
        parser.error("Supply your deployed HTTPS endpoint without query parameters or credentials.")
    token = os.getenv("CLIMATE_ACCESS_TOKEN")
    if not token:
        parser.error("Set CLIMATE_ACCESS_TOKEN to your deployment's OAuth access token.")

    def measure(_):
        request = Request(
            args.endpoint + "?" + urlencode({"city": args.city}),
            headers={"Authorization": "Bearer " + token},
        )
        started = perf_counter()
        try:
            with urlopen(request, timeout=15) as response:
                result = json.load(response)
                if response.status == 200 and "historical_mean_c" in result:
                    return (perf_counter() - started) * 1000
        except (URLError, OSError, ValueError, TypeError):
            pass
        return None

    with ThreadPoolExecutor(max_workers=args.workers) as workers:
        observations = list(workers.map(measure, range(args.requests)))
    times = sorted(value for value in observations if value is not None)
    print(json.dumps({
        "requests": args.requests,
        "workers": args.workers,
        "failures": args.requests - len(times),
        "median_ms": round(median(times), 2) if times else None,
        "p95_ms": round(times[ceil(0.95 * len(times)) - 1], 2) if times else None,
    }, indent=2))


if __name__ == "__main__":
    main()

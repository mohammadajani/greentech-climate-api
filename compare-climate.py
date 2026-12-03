"""Compare the deployed GreenTech APIs and save the benchmark results as CSV."""

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from time import sleep

from msal import PublicClientApplication


ENDPOINTS = {
    "AWS (Sydney)": "https://uu6b3dwhd9.execute-api.ap-southeast-2.amazonaws.com/climate-summary",
    "Azure (East Asia)": "https://greentech-climate-mohammad-g2fydma5hxf4gcgn.eastasia-01.azurewebsites.net/climate-summary",
}
CITY = "Nagpur,IN"
REQUESTS_PER_RUN = 20
BENCHMARK_SCRIPT = Path(__file__).with_name("benchmark.py")


def run_benchmark(url, workers, token):
    result = subprocess.run(
        [sys.executable, str(BENCHMARK_SCRIPT), url, CITY, "--requests",
         str(REQUESTS_PER_RUN), "--workers", str(workers)],
        env={**os.environ, "CLIMATE_ACCESS_TOKEN": token},
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def main():
    tenant_id = input("Directory (tenant) ID: ").strip()
    api_id = input("GreenTech Climate API application (client) ID: ").strip()
    client_id = input("GreenTech Test Client application (client) ID: ").strip()
    client = PublicClientApplication(
        client_id, authority=f"https://login.microsoftonline.com/{tenant_id}"
    )
    result = client.acquire_token_interactive(scopes=[f"api://{api_id}/climate.read"])
    token = result.get("access_token")
    if not token:
        print(result.get("error_description", "Microsoft Entra did not return an access token."))
        return 1

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    output = Path.cwd() / f"climate-performance-{run_id}-UTC.csv"
    columns = ["provider", "city", "started_utc", "ended_utc", "requests",
               "workers", "failures", "median_ms", "p95_ms"]
    with output.open("w", newline="", encoding="utf-8") as file:
        report = csv.DictWriter(file, fieldnames=columns)
        report.writeheader()
        for workers in (1, 5):
            if workers == 5:
                print("Waiting 60 seconds between rounds to space out OpenWeatherMap calls.", flush=True)
                sleep(60)
            for provider, url in ENDPOINTS.items():
                print(f"{provider}: {REQUESTS_PER_RUN} requests with {workers} worker(s)", flush=True)
                started = datetime.now(timezone.utc).isoformat(timespec="seconds")
                metrics = run_benchmark(url, workers, token)
                ended = datetime.now(timezone.utc).isoformat(timespec="seconds")
                report.writerow({"provider": provider, "city": CITY, "started_utc": started,
                                 "ended_utc": ended, **metrics})
                file.flush()
                print(json.dumps(metrics), flush=True)

    print(f"Results saved to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

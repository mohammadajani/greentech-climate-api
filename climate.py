"""Shared processing for both cloud functions."""

import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
from statistics import mean
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


HISTORY = Path(__file__).with_name("history.csv")


def current_weather(city, key):
    query = urlencode({"q": city, "units": "metric", "appid": key})
    url = "https://api.openweathermap.org/data/2.5/weather?" + query
    with urlopen(url, timeout=5) as response:
        data = json.load(response)
    return (
        float(data["main"]["temp"]),
        datetime.fromtimestamp(data["dt"], timezone.utc),
    )


def summarize(city, weather=current_weather, history=HISTORY):
    city = (city or "").strip()
    if not city or len(city) > 100:
        return 400, {"error": "Supply a city and country code, e.g. Delhi,IN."}

    try:
        with history.open(encoding="utf-8-sig", newline="") as source:
            records = [
                (datetime.strptime(row["date"], "%Y-%m-%d"), float(row["temperature_c"]))
                for row in csv.DictReader(source)
                if row["city"].strip().casefold() == city.casefold()
            ]
    except (OSError, KeyError, ValueError):
        return 503, {"error": "Historical data is unavailable or invalid."}

    if not records:
        return 404, {"error": "Location is absent from the historical dataset."}

    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        return 503, {"error": "Weather service is not configured."}
    try:
        temperature, observed = weather(city, key)
        if not math.isfinite(temperature):
            raise ValueError("Invalid live temperature")
    except (OSError, URLError, ValueError, KeyError, TypeError, OverflowError):
        return 502, {"error": "Weather service could not return a valid observation."}

    matched = [
        (date.year, value)
        for date, value in records
        if date.month == observed.month and math.isfinite(value)
    ]
    if not matched:
        return 404, {"error": "No historical data for the observation month."}

    years, values = zip(*matched)
    average = mean(values)
    return 200, {
        "city": city,
        "observed_at_utc": observed.isoformat(),
        "current_temperature_c": temperature,
        "historical_mean_c": round(average, 2),
        "difference_c": round(temperature - average, 2),
        "baseline_first_year": min(years),
        "baseline_last_year": max(years),
        "historical_samples": len(values),
    }

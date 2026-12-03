"""Shared processing for both cloud functions."""

import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
from statistics import mean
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
    name, separator, country_code = city.rpartition(",")
    country_code = country_code.strip().upper()
    if not separator or not name.strip() or len(country_code) != 2 or len(city) > 100:
        return 400, {"error": "Supply a city and country code, e.g. Delhi,IN."}
    city = f"{name.strip()},{country_code}"

    try:
        with history.open(encoding="utf-8-sig", newline="") as source:
            records = {
                int(row["year"]): (
                    float(row["temperature_c"]),
                    float(row["co2_tons_per_capita"]),
                    int(row["source_rows"]),
                )
                for row in csv.DictReader(source)
                if row["country_code"] == country_code
            }
    except (OSError, KeyError, ValueError):
        return 503, {"error": "Historical data is unavailable or invalid."}

    if not records:
        return 404, {"error": "Country is absent from the historical dataset."}

    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        return 503, {"error": "Weather service is not configured."}
    try:
        temperature, observed = weather(city, key)
        if not math.isfinite(temperature):
            raise ValueError("Invalid live temperature")
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return 502, {"error": "Weather service could not return a valid observation."}

    temperatures, emissions, counts = zip(*records.values())
    if not all(math.isfinite(value) for value in (*temperatures, *emissions)):
        return 503, {"error": "Historical data contains invalid numeric values."}
    return 200, {
        "city": city,
        "observed_at_utc": observed.isoformat(),
        "current_temperature_c": temperature,
        "historical_country_code": country_code,
        "historical_granularity": "country_year",
        "historical_mean_c": round(mean(temperatures), 2),
        "historical_mean_co2_tons_per_capita": round(mean(emissions), 2),
        "baseline_first_year": min(records),
        "baseline_last_year": max(records),
        "historical_years": len(records),
        "historical_source_rows": sum(counts),
    }

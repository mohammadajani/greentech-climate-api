"""Build the India country-year dataset from the original Kaggle ZIP."""

import argparse
from collections import defaultdict
import csv
from io import TextIOWrapper
from pathlib import Path
from statistics import mean
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("history.csv"))
    args = parser.parse_args()

    years = defaultdict(list)
    with ZipFile(args.archive) as archive:
        with archive.open("climate_change_dataset.csv") as raw:
            for row in csv.DictReader(TextIOWrapper(raw, encoding="utf-8-sig")):
                if row["Country"] == "India":
                    years[int(row["Year"])].append((
                        float(row["Avg Temperature (°C)"]),
                        float(row["CO2 Emissions (Tons/Capita)"]),
                    ))
    if not years:
        parser.error("The archive contains no India records.")

    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["country_code", "year", "temperature_c", "co2_tons_per_capita", "source_rows"])
        for year, readings in sorted(years.items()):
            temperatures, emissions = zip(*readings)
            writer.writerow(["IN", year, f"{mean(temperatures):.10g}", f"{mean(emissions):.10g}", len(readings)])


if __name__ == "__main__":
    main()

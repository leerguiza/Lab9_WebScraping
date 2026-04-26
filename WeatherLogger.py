"""
Exercise 1: Daily Weather Logger Simulation
Scrapes weather data for a Philippine city from timeanddate.com
and logs it to a CSV file across multiple simulated days.
"""

import csv
import os
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

CSV_FILE = "weather_data.csv"
CSV_COLUMNS = [
    "timestamp", "city", "forecast_date",
    "temperature", "temperature_min", "temperature_max",
    "condition", "wind", "humidity", "pressure",
    "visibility", "dew_point", "feels_like"
]


def clean(text: str) -> str:
    """Remove non-breaking spaces and extra whitespace."""
    if not text:
        return "N/A"
    return text.replace("\xa0", " ").replace("\u00b0", "°").strip()


def build_url(city: str) -> str:
    """Convert city name to a timeanddate URL slug."""
    slug = city.lower().replace(" ", "-")
    return f"https://www.timeanddate.com/weather/philippines/{slug}"


def scrape_weather(city: str, forecast_days: int = 3) -> list[dict]:
    """Scrape current + forecast weather for a Philippine city."""
    url = build_url(city)
    print(f"\n  Fetching: {url}")

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  [ERROR] Could not fetch data: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    records = []

    # ── Current weather ────────────────────────────────────────────────────────
    temp = "N/A"
    feels_like = "N/A"
    condition = "N/A"
    wind = "N/A"
    humidity = "N/A"
    pressure = "N/A"
    visibility = "N/A"
    dew_point = "N/A"
    hi = "N/A"
    lo = "N/A"

    # Temperature
    temp_tag = soup.select_one("#qlook .h2") or soup.select_one(".h2")
    if temp_tag:
        temp = clean(temp_tag.get_text())

    # Condition
    cond_tag = soup.select_one("#qlook p")
    if cond_tag:
        condition = clean(cond_tag.get_text())

    # Feels like / hi / lo from the summary table under #qlook
    qlook = soup.select_one("#qlook")
    if qlook:
        rows = qlook.find_all("tr")
        for row in rows:
            cells = row.find_all("td")
            if len(cells) >= 2:
                label = clean(cells[0].get_text()).lower()
                value = clean(cells[1].get_text())
                if "feels" in label:
                    feels_like = value
                elif "wind" in label:
                    wind = value

    # Detailed stats from the bq-details table
    detail_table = soup.select_one("#bq-details") or soup.select_one(".bq-box")
    if detail_table:
        rows = detail_table.find_all("tr")
        for row in rows:
            cells = row.find_all("td")
            if len(cells) >= 2:
                label = clean(cells[0].get_text()).lower()
                value = clean(cells[1].get_text())
                if "humidity" in label:
                    humidity = value
                elif "pressure" in label:
                    pressure = value
                elif "visibility" in label:
                    visibility = value
                elif "dew" in label:
                    dew_point = value
                elif "wind" in label and wind == "N/A":
                    wind = value

    # ── Forecast rows ──────────────────────────────────────────────────────────
    forecast_table = soup.select_one("#wt-ext") or soup.select("table.zebra")
    forecast_rows = []
    if forecast_table:
        if isinstance(forecast_table, list):
            forecast_table = forecast_table[0] if forecast_table else None
        if forecast_table:
            forecast_rows = forecast_table.select("tbody tr")

    collected = 0
    for row in forecast_rows:
        if collected >= forecast_days:
            break
        cells = row.find_all("td")
        if len(cells) < 3:
            continue

        try:
            f_date = clean(cells[0].get_text())
            f_cond = clean(cells[1].get_text()) if len(cells) > 1 else condition
            # Min/max temps are often in separate columns; try common positions
            f_lo = clean(cells[-2].get_text()) if len(cells) >= 4 else lo
            f_hi = clean(cells[-1].get_text()) if len(cells) >= 3 else hi
        except IndexError:
            continue

        records.append({
            "timestamp": timestamp,
            "city": city.title(),
            "forecast_date": f_date,
            "temperature": temp,
            "temperature_min": f_lo,
            "temperature_max": f_hi,
            "condition": f_cond,
            "wind": wind,
            "humidity": humidity,
            "pressure": pressure,
            "visibility": visibility,
            "dew_point": dew_point,
            "feels_like": feels_like,
        })
        collected += 1

    # If no forecast rows were parsed, still save at least one current record
    if not records:
        records.append({
            "timestamp": timestamp,
            "city": city.title(),
            "forecast_date": datetime.now().strftime("%Y-%m-%d"),
            "temperature": temp,
            "temperature_min": lo,
            "temperature_max": hi,
            "condition": condition,
            "wind": wind,
            "humidity": humidity,
            "pressure": pressure,
            "visibility": visibility,
            "dew_point": dew_point,
            "feels_like": feels_like,
        })

    return records


def write_csv(records: list[dict]):
    """Append records to CSV; write header only if file is new."""
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerows(records)
    print(f"  Saved {len(records)} record(s) to {CSV_FILE}")


def main():
    print("=== Daily Weather Logger Simulation ===")
    city = input("Enter Philippine city name: ").strip()
    if not city:
        city = "Manila"

    try:
        days = int(input("Number of simulated days (default 3): ").strip())
        if days < 1:
            raise ValueError
    except (ValueError, EOFError):
        days = 3

    forecast_days = 3  # forecast days per scrape run

    for day in range(1, days + 1):
        print(f"\n{'='*45}")
        print(f"  Simulation Day {day} of {days} — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*45}")

        records = scrape_weather(city, forecast_days)
        if records:
            write_csv(records)
            print(f"  Current temp  : {records[0]['temperature']}")
            print(f"  Feels like    : {records[0]['feels_like']}")
            print(f"  Condition     : {records[0]['condition']}")
            print(f"  Wind          : {records[0]['wind']}")
            print(f"  Humidity      : {records[0]['humidity']}")
            print(f"  Pressure      : {records[0]['pressure']}")
            print(f"  Visibility    : {records[0]['visibility']}")
            print(f"  Dew Point     : {records[0]['dew_point']}")
        else:
            print("  No data could be retrieved for this run.")

        if day < days:
            delay = 10
            print(f"\n  Waiting {delay}s before next run...")
            time.sleep(delay)

    print(f"\n✅ Done! All data saved to '{CSV_FILE}'.")


if __name__ == "__main__":
    main()
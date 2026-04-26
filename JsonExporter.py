"""
Exercise 2: JSON Weather Exporter
Scrapes current and forecast weather for a Philippine city from
timeanddate.com and exports the data to a structured JSON file.
"""

import json
import os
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

JSON_FILE = "weather_data.json"


def clean(text: str) -> str:
    """Remove non-breaking spaces and extra whitespace."""
    if not text:
        return "N/A"
    return text.replace("\xa0", " ").replace("\u00b0", "°").strip()


def build_url(city: str) -> str:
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
    temp = feels_like = condition = wind = "N/A"
    humidity = pressure = visibility = dew_point = "N/A"
    hi = lo = "N/A"

    temp_tag = soup.select_one("#qlook .h2") or soup.select_one(".h2")
    if temp_tag:
        temp = clean(temp_tag.get_text())

    cond_tag = soup.select_one("#qlook p")
    if cond_tag:
        condition = clean(cond_tag.get_text())

    qlook = soup.select_one("#qlook")
    if qlook:
        for row in qlook.find_all("tr"):
            cells = row.find_all("td")
            if len(cells) >= 2:
                label = clean(cells[0].get_text()).lower()
                value = clean(cells[1].get_text())
                if "feels" in label:
                    feels_like = value
                elif "wind" in label:
                    wind = value

    detail_table = soup.select_one("#bq-details") or soup.select_one(".bq-box")
    if detail_table:
        for row in detail_table.find_all("tr"):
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
    forecast_table = soup.select_one("#wt-ext")
    if not forecast_table:
        tables = soup.select("table.zebra")
        forecast_table = tables[0] if tables else None

    forecast_rows = []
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


def load_existing_json() -> list:
    """Load existing JSON data or return empty list."""
    if os.path.isfile(JSON_FILE):
        try:
            with open(JSON_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except (json.JSONDecodeError, IOError):
            pass
    return []


def save_json(records: list[dict]):
    """Append new records to JSON file."""
    existing = load_existing_json()
    existing.extend(records)
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    print(f"  Saved {len(records)} record(s) to {JSON_FILE} (total: {len(existing)})")


def main():
    print("=== JSON Weather Exporter ===")
    city = input("Enter Philippine city name: ").strip()
    if not city:
        city = "Manila"

    try:
        forecast_days = int(input("Number of forecast days (1–7, default 3): ").strip())
        forecast_days = max(1, min(7, forecast_days))
    except (ValueError, EOFError):
        forecast_days = 3

    records = scrape_weather(city, forecast_days)

    if records:
        save_json(records)
        print("\n── Sample Record ──────────────────────────────")
        for k, v in records[0].items():
            print(f"  {k:<18}: {v}")
        print("───────────────────────────────────────────────")
        print(f"\n✅ Done! Data exported to '{JSON_FILE}'.")
    else:
        print("\n❌ No data retrieved. Check the city name or your connection.")


if __name__ == "__main__":
    main()
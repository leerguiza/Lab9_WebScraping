"""
Exercise 3: Forecast Data Visualizer (Animated)
Reads weather_data.csv and produces an animated temperature
trend chart (GIF) for a specified Philippine city.
"""

import sys
import re
import csv
import warnings
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for saving files
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from datetime import datetime

warnings.filterwarnings("ignore")

CSV_FILE = "weather_data.csv"
OUTPUT_GIF = "forecast_plot.gif"


# ── Helpers ────────────────────────────────────────────────────────────────────

def extract_number(text: str) -> float | None:
    """Pull the first numeric value out of a string like '31 °C' or '28°C'."""
    if not text or text.strip() in ("N/A", "", "-"):
        return None
    m = re.search(r"[-+]?\d+\.?\d*", text.replace(",", "."))
    return float(m.group()) if m else None


def load_city_data(city: str, forecast_days: int) -> tuple[list, list, list]:
    """
    Read CSV and return (dates, min_temps, max_temps) for the given city.
    Uses the first `forecast_days` unique forecast_date values found.
    """
    rows_by_date: dict[str, dict] = {}

    try:
        with open(CSV_FILE, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("city", "").strip().lower() != city.strip().lower():
                    continue
                date = row.get("forecast_date", "").strip()
                if not date:
                    continue
                if date not in rows_by_date:
                    rows_by_date[date] = row   # keep first occurrence per date
    except FileNotFoundError:
        print(f"[ERROR] '{CSV_FILE}' not found. Run Exercise 1 first to generate it.")
        sys.exit(1)

    if not rows_by_date:
        print(f"[ERROR] No records found for city '{city}' in {CSV_FILE}.")
        sys.exit(1)

    # Sort by date string and take the first N
    sorted_dates = sorted(rows_by_date.keys())[:forecast_days]

    dates, mins, maxs = [], [], []
    for d in sorted_dates:
        row = rows_by_date[d]
        lo = extract_number(row.get("temperature_min", ""))
        hi = extract_number(row.get("temperature_max", ""))
        # Fallback: use current temperature if min/max are missing
        if lo is None:
            lo = extract_number(row.get("temperature", ""))
        if hi is None:
            hi = extract_number(row.get("temperature", ""))
        if lo is None or hi is None:
            continue
        dates.append(d)
        mins.append(lo)
        maxs.append(hi)

    return dates, mins, maxs


# ── Animation ──────────────────────────────────────────────────────────────────

def build_animation(city: str, dates: list, mins: list, maxs: list) -> animation.FuncAnimation:
    """Build a matplotlib FuncAnimation of the temperature trend."""
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("#f9f9f9")
    ax.set_facecolor("#f0f4f8")

    ax.set_xlim(-0.5, len(dates) - 0.5)
    y_lo = min(mins) - 3
    y_hi = max(maxs) + 3
    ax.set_ylim(y_lo, y_hi)

    ax.set_xticks(range(len(dates)))
    ax.set_xticklabels(dates, rotation=30, ha="right", fontsize=9)
    ax.set_xlabel("Forecast Date", fontsize=11)
    ax.set_ylabel("Temperature (°C)", fontsize=11)
    ax.set_title(
        f"Temperature Forecast — {city.title()}\n"
        f"({dates[0]} to {dates[-1]})",
        fontsize=13, fontweight="bold"
    )
    ax.grid(True, linestyle="--", alpha=0.5)

    line_max, = ax.plot([], [], "o-", color="#e05c5c", lw=2.5,
                        markersize=7, label="Max Temp (°C)")
    line_min, = ax.plot([], [], "o-", color="#4a90d9", lw=2.5,
                        markersize=7, label="Min Temp (°C)")
    fill = [None]  # mutable container so closure can update it

    ann_max: list = []
    ann_min: list = []
    ax.legend(loc="upper right", fontsize=10)

    def init():
        line_max.set_data([], [])
        line_min.set_data([], [])
        return line_max, line_min

    def update(frame):
        x = list(range(frame + 1))
        y_max = maxs[:frame + 1]
        y_min = mins[:frame + 1]

        line_max.set_data(x, y_max)
        line_min.set_data(x, y_min)

        # Remove old fill
        if fill[0] is not None:
            fill[0].remove()
        fill[0] = ax.fill_between(x, y_min, y_max,
                                  color="#a8c8e8", alpha=0.3)

        # Remove old annotations and add fresh ones
        for a in ann_max + ann_min:
            a.remove()
        ann_max.clear()
        ann_min.clear()

        for i, (xv, yh, yl) in enumerate(zip(x, y_max, y_min)):
            ann_max.append(ax.annotate(
                f"{yh}°", (xv, yh),
                textcoords="offset points", xytext=(0, 8),
                ha="center", fontsize=8, color="#c0392b"
            ))
            ann_min.append(ax.annotate(
                f"{yl}°", (xv, yl),
                textcoords="offset points", xytext=(0, -14),
                ha="center", fontsize=8, color="#2c6fa8"
            ))

        return line_max, line_min, fill[0]

    anim = animation.FuncAnimation(
        fig, update,
        frames=len(dates),
        init_func=init,
        interval=800,
        blit=False,
        repeat=True
    )
    return anim


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("=== Forecast Data Visualizer (Animated) ===")
    city = input("Enter Philippine city name: ").strip()
    if not city:
        city = "Manila"

    try:
        forecast_days = int(input("Number of forecast days to visualize (≤7, default 3): ").strip())
        forecast_days = max(1, min(7, forecast_days))
    except (ValueError, EOFError):
        forecast_days = 3

    print(f"\n  Loading data for '{city}' from {CSV_FILE}...")
    dates, mins, maxs = load_city_data(city, forecast_days)

    if not dates:
        print("[ERROR] Not enough numeric temperature data to plot.")
        sys.exit(1)

    print(f"  Found {len(dates)} date(s) with valid temperature data.")
    for d, lo, hi in zip(dates, mins, maxs):
        print(f"    {d}: min={lo}°C, max={hi}°C")

    print("\n  Building animation...")
    anim = build_animation(city, dates, mins, maxs)

    print(f"  Saving to '{OUTPUT_GIF}' (this may take a moment)...")
    try:
        writer = animation.PillowWriter(fps=1)
        anim.save(OUTPUT_GIF, writer=writer)
        print(f"\n✅ Animation saved to '{OUTPUT_GIF}'.")
    except Exception as e:
        print(f"[ERROR] Could not save GIF: {e}")
        # Try saving as PNG sequence fallback
        print("  Trying static PNG fallback instead...")
        fig2, ax2 = plt.subplots(figsize=(10, 5))
        ax2.plot(range(len(dates)), maxs, "o-r", label="Max Temp (°C)")
        ax2.plot(range(len(dates)), mins, "o-b", label="Min Temp (°C)")
        ax2.fill_between(range(len(dates)), mins, maxs, alpha=0.2, color="skyblue")
        ax2.set_xticks(range(len(dates)))
        ax2.set_xticklabels(dates, rotation=30, ha="right")
        ax2.set_title(f"Temperature Forecast — {city.title()}")
        ax2.set_ylabel("Temperature (°C)")
        ax2.legend()
        ax2.grid(True, linestyle="--", alpha=0.5)
        plt.tight_layout()
        plt.savefig("forecast_plot.png", dpi=150)
        print("  Static chart saved as 'forecast_plot.png'.")


if __name__ == "__main__":
    main()
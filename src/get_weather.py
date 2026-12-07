"""Download daily weather for the 7 clinic cities from Open-Meteo.

Free, no API key. Weather data by Open-Meteo.com (CC BY 4.0).
Output: data/external/weather.csv (date, city, temp_max_c, temp_min_c, rain_mm, is_rainy_day)
"""
import time
import pandas as pd
import requests
from config import DATA_EXTERNAL

# City names must match the 'city' column in the analysis dataset
CITIES = {
    "Accra": (5.6037, -0.1870),
    "Cairo": (30.0444, 31.2357),
    "Casablanca": (33.5731, -7.5898),
    "Johannesburg": (-26.2041, 28.0473),
    "Kigali": (-1.9441, 30.0619),
    "Lagos": (6.5244, 3.3792),
    "Nairobi": (-1.2921, 36.8219),
}
START, END = "2025-11-01", "2026-11-20"
URL = "https://archive-api.open-meteo.com/v1/archive"


def main():
    frames = []
    for city, (lat, lon) in CITIES.items():
        params = {
            "latitude": lat, "longitude": lon,
            "start_date": START, "end_date": END,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto",  # local days, to match local appointment dates
        }
        r = requests.get(URL, params=params, timeout=60)
        r.raise_for_status()
        d = pd.DataFrame(r.json()["daily"])
        d["city"] = city
        frames.append(d)
        print(f"{city}: {len(d)} days")
        time.sleep(1)  # be polite to the free service

    df = pd.concat(frames, ignore_index=True).rename(columns={
        "time": "date",
        "temperature_2m_max": "temp_max_c",
        "temperature_2m_min": "temp_min_c",
        "precipitation_sum": "rain_mm",
    })
    df["is_rainy_day"] = df["rain_mm"] >= 1  # 1 mm or more counts as rainy

    DATA_EXTERNAL.mkdir(parents=True, exist_ok=True)
    out = DATA_EXTERNAL / "weather.csv"
    df.to_csv(out, index=False)
    print("Written:", out)


if __name__ == "__main__":
    main()
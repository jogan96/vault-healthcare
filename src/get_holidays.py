"""Create a table of public holidays for the 7 clinic countries.

Uses the 'holidays' package (built-in rules, no download).
Output: data/external/holidays.csv (date, country, holiday_name)
"""
import pandas as pd
import holidays
from config import DATA_EXTERNAL, DATA_PROCESSED

# Country names must match the 'country' column in the analysis dataset
COUNTRIES = {
    "Ghana": "GH",
    "Egypt": "EG",
    "Morocco": "MA",
    "South Africa": "ZA",
    "Rwanda": "RW",
    "Nigeria": "NG",
    "Kenya": "KE",
}
START, END = "2025-11-01", "2026-11-20"  # same period as the appointments


def main():
    rows = []
    for country, code in COUNTRIES.items():
        for date, name in holidays.country_holidays(code, years=[2025, 2026]).items():
            rows.append({"date": pd.Timestamp(date), "country": country, "holiday_name": name})

    df = pd.DataFrame(rows)
    df = df[(df["date"] >= START) & (df["date"] <= END)].sort_values(["country", "date"])

    # Check the country names match the dataset, so the join will work (skipped on a fresh setup)
    dataset = DATA_PROCESSED / "analysis_dataset.parquet"
    if dataset.exists():
        data_countries = set(pd.read_parquet(dataset, columns=["country"])["country"].unique())
        missing = set(COUNTRIES) - data_countries
        if missing:
            print("WARNING - these names are not in the dataset:", missing)
            print("Dataset uses:", sorted(data_countries))

    DATA_EXTERNAL.mkdir(parents=True, exist_ok=True)
    out = DATA_EXTERNAL / "holidays.csv"
    df.to_csv(out, index=False)

    print(df.groupby("country").size().to_string())
    print("Written:", out)


if __name__ == "__main__":
    main()
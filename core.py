
import re
import csv
import json
import requests
import numpy as np
import pandas as pd

from datetime import date, datetime
from pathlib import Path
from io import BytesIO, StringIO
from functools import lru_cache


# ==========================================
# 1. CONFIGURATION AND VALIDATION PATTERNS
# ==========================================

PADDY_CSV_PATH = Path(__file__).resolve().parent / "india_paddy_market_arrivals.csv"

PATTERNS = {
    "farmer_code": r"^[A-Za-z0-9_-]{2,30}$",
    "crop_code": r"^[A-Za-z0-9_-]{2,30}$",
    "land_code": r"^[A-Za-z0-9_-]{2,30}$",
    "cultivation_code": r"^[A-Za-z0-9_-]{2,30}$",
    "inventory_code": r"^[A-Za-z0-9_-]{2,30}$",
    "market_code": r"^[A-Za-z0-9_-]{2,30}$",
    "phone": r"^(?:\+91[- ]?)?[6-9]\d{9}$",
    "email": r"^[\w.+-]+@[\w-]+\.[\w.-]+$"
}


# ==========================================
# 2. DATA VALIDATION
# ==========================================

def validate_data(data):
    errors = []

    if not isinstance(data, dict):
        return ["Invalid data format. Expected a JSON object."]

    for field, pattern in PATTERNS.items():
        value = data.get(field)

        if value is None or value == "":
            continue

        if not re.fullmatch(pattern, str(value).strip()):
            errors.append(f"Invalid {field.replace('_', ' ')} format.")

    if "name" in data and data["name"] is not None:
        if not str(data["name"]).strip():
            errors.append("Name cannot be empty.")

    if "area_acres" in data and data["area_acres"] is not None:
        try:
            if float(data["area_acres"]) <= 0:
                errors.append("Area must be greater than zero.")
        except (ValueError, TypeError):
            errors.append("Area must be a valid number.")

    if "quantity" in data and data["quantity"] is not None:
        try:
            if float(data["quantity"]) < 0:
                errors.append("Quantity cannot be negative.")
        except (ValueError, TypeError):
            errors.append("Quantity must be a valid number.")

    return errors


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def safe_float(value):
    try:
        if value is None:
            return 0.0
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def average(values):
    numbers = [safe_float(value) for value in values if value is not None]

    if not numbers:
        return 0.0

    return round(float(np.mean(numbers)), 2)


def object_to_dict(record):
    if isinstance(record, dict):
        return record

    result = {}

    for key, value in vars(record).items():
        if key.startswith("_"):
            continue

        if isinstance(value, (date, datetime)):
            value = value.isoformat()

        result[key] = value

    return result


# ==========================================
# 4. PRODUCTION ANALYSIS
# ==========================================

def production_analysis(records):
    total_records = len(records)

    expected = [
        safe_float(getattr(record, "expected_production", 0))
        for record in records
    ]

    actual = [
        safe_float(getattr(record, "actual_production", 0))
        for record in records
    ]

    total_expected = round(sum(expected), 2)
    total_actual = round(sum(actual), 2)

    status_counts = {}

    for record in records:
        status = getattr(record, "status", None) or "Unknown"
        status_counts[status] = status_counts.get(status, 0) + 1

    return {
        "total_cultivations": total_records,
        "total_expected_production": total_expected,
        "total_actual_production": total_actual,
        "production_difference": round(total_actual - total_expected, 2),
        "average_expected_production": average(expected),
        "average_actual_production": average(actual),
        "status_distribution": status_counts
    }


# ==========================================
# 5. YIELD ANALYSIS
# ==========================================

def yield_analysis(records):
    yields = [
        safe_float(getattr(record, "yield_per_acre", 0))
        for record in records
        if getattr(record, "yield_per_acre", None) is not None
    ]

    if not yields:
        return {
            "total_records": 0,
            "average_yield": 0,
            "highest_yield": 0,
            "lowest_yield": 0
        }

    return {
        "total_records": len(yields),
        "average_yield": average(yields),
        "highest_yield": round(max(yields), 2),
        "lowest_yield": round(min(yields), 2)
    }


# ==========================================
# 6. SEASONAL ANALYSIS
# ==========================================

def seasonal_analysis(records):
    seasons = {}

    for record in records:
        season = getattr(record, "season", None) or "Unknown"

        if season not in seasons:
            seasons[season] = {
                "cultivations": 0,
                "expected_production": 0.0,
                "actual_production": 0.0
            }

        seasons[season]["cultivations"] += 1
        seasons[season]["expected_production"] += safe_float(
            getattr(record, "expected_production", 0)
        )
        seasons[season]["actual_production"] += safe_float(
            getattr(record, "actual_production", 0)
        )

    for season_data in seasons.values():
        season_data["expected_production"] = round(
            season_data["expected_production"], 2
        )
        season_data["actual_production"] = round(
            season_data["actual_production"], 2
        )

    return {
        "total_seasons": len(seasons),
        "seasonal_data": seasons
    }


# ==========================================
# 7. WEATHER ANALYSIS
# ==========================================

def weather_analysis(records):
    temperatures = []
    rainfall = []
    humidity = []
    soil_moisture = []

    for record in records:
        for attribute, collection in [
            ("temperature", temperatures),
            ("rainfall", rainfall),
            ("humidity", humidity),
            ("soil_moisture", soil_moisture)
        ]:
            value = getattr(record, attribute, None)

            if value is not None:
                collection.append(safe_float(value))

    return {
        "total_records": len(records),
        "average_temperature": average(temperatures),
        "average_rainfall": average(rainfall),
        "average_humidity": average(humidity),
        "average_soil_moisture": average(soil_moisture)
    }


# ==========================================
# 8. MARKET PRICE ANALYSIS
# ==========================================

def market_analysis(records):
    if not records:
        return {
            "total_records": 0,
            "average_modal_price": 0,
            "highest_modal_price": 0,
            "lowest_modal_price": 0,
            "markets": {}
        }

    prices = []
    markets = {}

    for record in records:
        price = safe_float(getattr(record, "modal_price", 0))
        prices.append(price)

        market_name = (
            getattr(record, "market_name", None) or "Unknown"
        )

        markets.setdefault(market_name, []).append(price)

    market_averages = {
        name: average(values)
        for name, values in markets.items()
    }

    return {
        "total_records": len(records),
        "average_modal_price": average(prices),
        "highest_modal_price": round(max(prices), 2),
        "lowest_modal_price": round(min(prices), 2),
        "markets": market_averages
    }


# ==========================================
# 9. LIVE WEATHER API
# ==========================================

def get_weather(latitude, longitude):
    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,"
            "precipitation,rain,wind_speed_10m"
        ),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto"
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        return {
            "location": {
                "latitude": latitude,
                "longitude": longitude
            },
            "current": data.get("current", {}),
            "daily": data.get("daily", {}),
            "source": "Open-Meteo"
        }

    except requests.RequestException as error:
        raise RuntimeError(f"Weather service unavailable: {error}")


# ==========================================
# 10. DATA SOURCE INFORMATION
# ==========================================

def get_data_sources():
    return {
        "weather": {
            "name": "Open-Meteo",
            "description": "Live weather and forecast information",
            "url": "https://open-meteo.com/",
            "status": "Available"
        },
        "agmarknet": {
            "name": "Agmarknet",
            "description": "Agricultural commodity market prices",
            "url": "https://agmarknet.gov.in/",
            "status": "External source"
        },
        "data_gov_in": {
            "name": "data.gov.in",
            "description": "Government open datasets",
            "url": "https://data.gov.in/",
            "status": "External source"
        },
        "paddy_dataset": {
            "name": "India Paddy Market Arrivals",
            "description": "Historical paddy market arrivals from 1978 to 2021",
            "file": PADDY_CSV_PATH.name,
            "status": (
                "Available" if PADDY_CSV_PATH.exists()
                else "File not found"
            )
        }
    }


# ==========================================
# 11. REPORT GENERATION
# ==========================================

def create_report(records, report_format):
    report_format = report_format.lower().strip()

    data = [object_to_dict(record) for record in records]

    if report_format == "json":
        content = json.dumps(data, indent=4, default=str)
        return content, "application/json"

    if report_format == "csv":
        if not data:
            return "", "text/csv"

        output = StringIO()
        fieldnames = list(data[0].keys())

        writer = csv.DictWriter(
            output,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(data)

        return output.getvalue(), "text/csv"

    if report_format == "txt":
        lines = []

        for index, record in enumerate(data, start=1):
            lines.append(f"RECORD {index}")
            lines.append("-" * 40)

            for key, value in record.items():
                lines.append(f"{key}: {value}")

            lines.append("")

        return "\n".join(lines), "text/plain"

    if report_format == "binary":
        content = json.dumps(data, default=str).encode("utf-8")
        output = BytesIO(content)
        return output.getvalue(), "application/octet-stream"

    raise ValueError(
        "Unsupported report format. Use json, csv, txt or binary."
    )


# ==========================================
# 12. PADDY DATASET LOADING
# ==========================================

@lru_cache(maxsize=1)
def load_paddy_dataset():
    if not PADDY_CSV_PATH.exists():
        raise FileNotFoundError(
            f"Paddy dataset not found: {PADDY_CSV_PATH}"
        )

    df = pd.read_csv(
        PADDY_CSV_PATH,
        na_values=["NA", "N/A", "", "null", "NULL"]
    )

    if "District/Year" not in df.columns:
        raise ValueError(
            "CSV must contain a 'District/Year' column."
        )

    df["District/Year"] = df["District/Year"].astype(str).str.strip()

    df = df.rename(columns={"District/Year": "district"})

    year_columns = [
        str(column)
        for column in df.columns
        if re.fullmatch(r"\d{4}", str(column))
    ]

    for year in year_columns:
        df[year] = pd.to_numeric(df[year], errors="coerce")

    df = df.dropna(subset=["district"])
    df = df[df["district"] != ""]
    df = df.drop_duplicates(subset=["district"], keep="first")

    df.attrs["year_columns"] = sorted(year_columns, key=int)

    return df


# ==========================================
# 13. PADDY MARKET SUMMARY
# ==========================================

def paddy_market_summary():
    df = load_paddy_dataset()
    years = df.attrs["year_columns"]

    if not years:
        return {"error": "No year columns found in the dataset."}

    latest_year = years[-1]
    latest_values = df[latest_year].dropna()

    highest_index = latest_values.idxmax() if not latest_values.empty else None
    lowest_index = latest_values.idxmin() if not latest_values.empty else None

    return {
        "dataset": "India Paddy Market Arrivals",
        "total_districts": len(df),
        "start_year": int(years[0]),
        "end_year": int(years[-1]),
        "total_years": len(years),
        "latest_year": int(latest_year),
        "latest_year_total_arrivals": round(
            float(latest_values.sum()), 2
        ),
        "latest_year_average_arrivals": round(
            float(latest_values.mean()), 2
        ) if not latest_values.empty else 0,
        "highest_arrival_district": (
            {
                "district": str(df.loc[highest_index, "district"]),
                "arrivals": float(df.loc[highest_index, latest_year])
            } if highest_index is not None else None
        ),
        "lowest_arrival_district": (
            {
                "district": str(df.loc[lowest_index, "district"]),
                "arrivals": float(df.loc[lowest_index, latest_year])
            } if lowest_index is not None else None
        ),
        "missing_values": int(df[years].isna().sum().sum())
    }


# ==========================================
# 14. PADDY YEARLY ANALYSIS
# ==========================================

def paddy_yearly_analysis():
    df = load_paddy_dataset()
    years = df.attrs["year_columns"]

    yearly_data = []

    for year in years:
        values = df[year].dropna()

        yearly_data.append({
            "year": int(year),
            "total_arrivals": round(float(values.sum()), 2),
            "average_arrivals": round(float(values.mean()), 2)
            if not values.empty else 0,
            "reporting_rows": int(values.count())
        })

    return {
        "dataset": "India Paddy Market Arrivals",
        "yearly_data": yearly_data
    }


# ==========================================
# 15. PADDY DISTRICT ANALYSIS
# ==========================================

def paddy_district_analysis():
    df = load_paddy_dataset()
    years = df.attrs["year_columns"]
    latest_year = years[-1]

    result = df[["district", latest_year]].copy()
    result = result.dropna(subset=[latest_year])
    result = result.sort_values(latest_year, ascending=False)

    district_data = []

    for _, row in result.iterrows():
        district_name = str(row["district"])

        district_data.append({
            "district": district_name,
            "arrivals": round(float(row[latest_year]), 2),
            "row_type": (
                "state_aggregate"
                if district_name.casefold() == "punjab"
                else "district"
            )
        })

    return {
        "year": int(latest_year),
        "district_data": district_data
    }


# ==========================================
# 16. PADDY DISTRICT HISTORICAL TREND
# ==========================================

def paddy_district_trend(district):
    df = load_paddy_dataset()
    years = df.attrs["year_columns"]

    district = str(district).strip().casefold()

    matched = df[
        df["district"].str.casefold() == district
    ]

    if matched.empty:
        return {
            "error": "District not found.",
            "available_districts": paddy_available_districts()
        }

    row = matched.iloc[0]

    trend = []

    for year in years:
        value = row[year]

        trend.append({
            "year": int(year),
            "arrivals": (
                round(float(value), 2)
                if pd.notna(value) else None
            )
        })

    return {
        "district": str(row["district"]),
        "historical_data": trend
    }


# ==========================================
# 17. AVAILABLE PADDY DISTRICTS
# ==========================================

def paddy_available_districts():
    df = load_paddy_dataset()

    return sorted(
        df["district"].dropna().astype(str).unique().tolist()
    )

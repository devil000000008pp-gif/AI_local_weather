
import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]

KNOWN_LOCATIONS = {
    ("gubbi", "tumakuru", "karnataka", "india"): {
        "name": "Gubbi",
        "admin1": "Karnataka",
        "admin2": "Tumakuru",
        "country": "India",
        "country_code": "IN",
        "latitude": 13.3109779,
        "longitude": 76.9391284
    }
}


def clean(value):
    return str(value or "").strip().lower().replace(".", "")


# WORLDWIDE LOCATION SEARCH
@st.cache_data(ttl=1800)
def geocode(place, district="", state="", country=""):

    place_key = clean(place)
    district_key = clean(district)
    state_key = clean(state)
    country_key = clean(country)

    if not place_key:
        raise ValueError("Please enter a city or town.")

    known_key = (
        place_key,
        district_key,
        state_key,
        country_key
    )

    if known_key in KNOWN_LOCATIONS:
        return KNOWN_LOCATIONS[known_key]

    url = "https://geocoding-api.open-meteo.com/v1/search"

    response = requests.get(
        url,
        params={
            "name": place,
            "count": 100,
            "language": "en",
            "format": "json"
        },
        timeout=(20, 60)
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError(
            f"{place} was not found. Check spelling."
        )

    aliases = {
        "usa": "united states",
        "us": "united states",
        "uk": "united kingdom",
        "uae": "united arab emirates"
    }

    country_key = aliases.get(country_key, country_key)

    # Filter by requested country
    if country_key:

        matches = [
            item for item in results
            if clean(item.get("country")) == clean(country_key)
            or clean(item.get("country_code")) == country_key
        ]

        if not matches:
            raise ValueError(
                f"{place} was not found in {country}."
            )

        results = matches

    # Rank matching state and district
    def score(item):

        points = 0

        name = clean(item.get("name"))
        admin1 = clean(item.get("admin1"))
        admin2 = clean(item.get("admin2"))
        admin3 = clean(item.get("admin3"))

        if name == place_key:
            points += 100

        if state_key and state_key in [
            admin1, admin2, admin3
        ]:
            points += 40

        if district_key and district_key in [
            admin1, admin2, admin3
        ]:
            points += 30

        if country_key and clean(item.get("country")) == country_key:
            points += 60

        return points

    unique = {}

    for item in results:
        key = (
            item.get("latitude"),
            item.get("longitude")
        )
        unique[key] = item

    results = list(unique.values())

    results.sort(key=score, reverse=True)

    return results[0]


# CURRENT WEATHER AND FORECAST
@st.cache_data(ttl=1800)
def get_forecast(lat, lon):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(FEATURES),
        "hourly": ",".join(FEATURES),
        "forecast_days": 3,
        "timezone": "auto"
    }

    response = requests.get(
        url,
        params=params,
        timeout=(20, 90)
    )

    response.raise_for_status()

    return response.json()


# HISTORICAL WEATHER
@st.cache_data(ttl=86400)
def get_history(lat, lon):

    end = date.today() - timedelta(days=6)
    start = end - timedelta(days=365)

    url = "https://archive-api.open-meteo.com/v1/archive"

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(FEATURES),
        "timezone": "auto"
    }

    response = requests.get(
        url,
        params=params,
        timeout=(20, 120)
    )

    response.raise_for_status()

    data = response.json().get("hourly", {})

    frame = pd.DataFrame(data)

    if frame.empty:
        raise ValueError(
            "Historical weather data is unavailable."
        )

    missing = [
        feature for feature in FEATURES
        if feature not in frame.columns
    ]

    if missing:
        raise ValueError(
            f"Missing historical weather features: {missing}"
        )

    return frame

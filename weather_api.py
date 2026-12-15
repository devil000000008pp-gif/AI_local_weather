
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

# Known location coordinates
KNOWN_LOCATIONS = {
    ("gubbi", "tumakuru", "karnataka"): {
        "name": "Gubbi",
        "admin1": "Karnataka",
        "admin2": "Tumakuru",
        "country": "India",
        "latitude": 13.3109779,
        "longitude": 76.9391284
    }
}


def clean(value):
    return str(value or "").strip().lower().replace(".", "")


# LOCATION SEARCH
@st.cache_data(ttl=1800)
def geocode(place, district, state):

    place_key = clean(place)
    district_key = clean(district)
    state_key = clean(state)

    # Check known locations first
    known_key = (place_key, district_key, state_key)

    if known_key in KNOWN_LOCATIONS:
        return KNOWN_LOCATIONS[known_key]

    # Search location using Open-Meteo
    url = "https://geocoding-api.open-meteo.com/v1/search"

    response = requests.get(
        url,
        params={
            "name": place,
            "count": 100,
            "language": "en",
            "format": "json",
            "countryCode": "IN"
        },
        timeout=(20, 60)
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError(
            f"{place} was not found. Check the spelling."
        )

    # Match state and district
    matches = []

    district_aliases = {
        "tumkur": ["tumkur", "tumakuru"],
        "tumakuru": ["tumakuru", "tumkur"],
        "bangalore": ["bangalore", "bengaluru"],
        "bengaluru": ["bengaluru", "bangalore"]
    }

    district_names = district_aliases.get(
        district_key, [district_key]
    )

    for item in results:

        if clean(item.get("country_code")) != "in":
            continue

        if clean(item.get("name")) != place_key:
            continue

        state_name = clean(item.get("admin1"))

        if state_name != state_key:
            continue

        district_values = [
            clean(item.get("admin2")),
            clean(item.get("admin3"))
        ]

        if any(d in district_values for d in district_names):
            matches.append(item)

    if not matches:
        raise ValueError(
            f"Could not find {place} in {district}, {state}, India. "
            "Try another spelling or nearby town."
        )

    if len(matches) > 1:
        raise ValueError(
            "Multiple locations found. Enter a more specific town name."
        )

    return matches[0]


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

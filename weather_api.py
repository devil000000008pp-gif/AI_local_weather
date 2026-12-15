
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

# VERIFIED LOCATION FALLBACKS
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

    # First check verified locations
    key = (place_key, district_key, state_key)

    if key in KNOWN_LOCATIONS:
        return KNOWN_LOCATIONS[key]

    # Otherwise use Open-Meteo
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
        timeout=(15, 60)
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    matches = []

    for item in results:

        if clean(item.get("name")) != place_key:
            continue

        if clean(item.get("country_code")) != "in":
            continue

        if clean(item.get("admin1")) != state_key:
            continue

        matches.append(item)

    # Prefer matching district if available
    district_matches = [
        item for item in matches
        if district_key in [
            clean(item.get("admin2")),
            clean(item.get("admin3"))
        ]
    ]

    if len(district_matches) == 1:
        return district_matches[0]

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        raise ValueError(
            "Multiple locations found. Please enter a more specific town or village."
        )

    raise ValueError(
        f"{place} not found in {district}, {state}, India. "
        "Check spelling or try another location."
    )


# WEATHER FORECAST
@st.cache_data(ttl=1800)
def get_forecast(lat, lon):

    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": ",".join(FEATURES),
            "hourly": ",".join(FEATURES),
            "forecast_days": 3,
            "timezone": "auto"
        },
        timeout=(15, 60)
    )

    response.raise_for_status()

    return response.json()


# HISTORICAL WEATHER
@st.cache_data(ttl=86400)
def get_history(lat, lon):

    end = date.today() - timedelta(days=6)
    start = end - timedelta(days=365)

    response = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "hourly": ",".join(FEATURES),
            "timezone": "auto"
        },
        timeout=(15, 90)
    )

    response.raise_for_status()

    data = response.json().get("hourly", {})
    frame = pd.DataFrame(data)

    if frame.empty:
        raise ValueError("Historical weather data unavailable.")

    return frame

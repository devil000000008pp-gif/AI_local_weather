
import requests
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]

# AUTOMATIC RETRY SESSION
def create_session():

    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry)

    session = requests.Session()
    session.mount("https://", adapter)

    return session


session = create_session()


def clean(value):
    return str(value or "").strip().casefold()


# LOCATION SEARCH
@st.cache_data(ttl=1800)
def geocode(place, district, state):

    url = "https://geocoding-api.open-meteo.com/v1/search"

    response = session.get(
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

    if not results:
        raise ValueError(
            f"{place} was not found. Check the spelling."
        )

    place_matches = []

    for item in results:

        if (
            clean(item.get("name")) == clean(place)
            and clean(item.get("admin1")) == clean(state)
            and clean(item.get("country_code")) == "in"
        ):
            place_matches.append(item)

    if not place_matches:
        raise ValueError(
            f"Could not verify {place} in {state}, India."
        )

    # Prefer matching district when metadata is available
    district_matches = [
        item for item in place_matches
        if clean(item.get("admin2")) == clean(district)
    ]

    if len(district_matches) == 1:
        return district_matches[0]

    if len(place_matches) == 1:
        return place_matches[0]

    raise ValueError(
        "Multiple locations found. Please provide a more specific place name."
    )


# WEATHER FORECAST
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

    response = session.get(
        url,
        params=params,
        timeout=(15, 60)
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

    response = session.get(
        url,
        params=params,
        timeout=(15, 90)
    )

    response.raise_for_status()

    data = response.json().get("hourly", {})

    frame = pd.DataFrame(data)

    if frame.empty or not all(
        feature in frame.columns for feature in FEATURES
    ):
        raise ValueError(
            "Historical weather data unavailable."
        )

    return frame

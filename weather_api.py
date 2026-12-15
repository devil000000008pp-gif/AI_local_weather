
import requests
import streamlit as st

@st.cache_data(ttl=1800)
def geocode(place, district, state):

    url = "https://geocoding-api.open-meteo.com/v1/search"

    # Search using village and state
    response = requests.get(
        url,
        params={
            "name": f"{place}, {state}",
            "count": 100,
            "language": "en",
            "format": "json",
            "countryCode": "IN"
        },
        timeout=20
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    # Try a second search if needed
    if not results:
        response = requests.get(
            url,
            params={
                "name": place,
                "count": 100,
                "language": "en",
                "format": "json",
                "countryCode": "IN"
            },
            timeout=20
        )

        response.raise_for_status()
        results = response.json().get("results", [])

    def normalize(value):
        return str(value or "").strip().lower().replace(".", "")

    place_name = normalize(place)
    state_name = normalize(state)

    # Match exact place and state, not unreliable district metadata
    for item in results:

        result_place = normalize(item.get("name"))
        result_state = normalize(item.get("admin1"))
        country = normalize(item.get("country_code"))

        if (
            result_place == place_name
            and result_state == state_name
            and country == "in"
        ):
            return item

    raise ValueError(
        f"{place} could not be verified in {district}, "
        f"{state}, India. Try another spelling or PIN code."
    )


def get_forecast(lat, lon):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,relative_humidity_2m,"
            "precipitation,wind_speed_10m,surface_pressure"
        ),
        "hourly": (
            "temperature_2m,relative_humidity_2m,"
            "precipitation,wind_speed_10m,surface_pressure"
        ),
        "forecast_days": 3,
        "timezone": "auto"
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def get_history(lat, lon):

    from datetime import date, timedelta
    import pandas as pd

    end = date.today() - timedelta(days=6)
    start = end - timedelta(days=365)

    url = "https://archive-api.open-meteo.com/v1/archive"

    features = [
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "surface_pressure"
    ]

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(features),
        "timezone": "auto"
    }

    response = requests.get(
        url,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    data = response.json().get("hourly", {})
    return pd.DataFrame(data)

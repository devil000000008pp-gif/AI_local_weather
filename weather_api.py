
import requests
import pandas as pd

BASE_URL = "https://api.open-meteo.com/v1/forecast"

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"


def get_coordinates(city):

    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        },
        timeout=20
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError("City not found")

    location = results[0]

    return {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "city": location["name"],
        "country": location.get("country", "")
    }


def get_weather(latitude, longitude):

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation,"
            "wind_speed_10m,"
            "surface_pressure"
        ),
        "hourly": (
            "temperature_2m,"
            "precipitation,"
            "wind_speed_10m,"
            "relative_humidity_2m"
        ),
        "forecast_days": 3,
        "timezone": "auto"
    }

    response = requests.get(
        BASE_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def get_hourly_dataframe(weather_data):

    hourly = weather_data["hourly"]

    df = pd.DataFrame({
        "Time": hourly["time"],
        "Temperature": hourly["temperature_2m"],
        "Rainfall": hourly["precipitation"],
        "Wind Speed": hourly["wind_speed_10m"],
        "Humidity": hourly["relative_humidity_2m"]
    })

    return df


def get_current_weather(weather_data):

    return weather_data["current"]

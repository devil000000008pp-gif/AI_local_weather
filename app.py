
import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

st.set_page_config(
    page_title="AI Local Weather Prediction",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ AI-Based Local Weather Change Prediction")
st.caption("AI-powered local weather prediction and early warning system")

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]


@st.cache_data(ttl=1800)
def geocode(place):
    url = "https://geocoding-api.open-meteo.com/v1/search"

    response = requests.get(
        url,
        params={
            "name": place,
            "count": 1,
            "language": "en",
            "format": "json"
        },
        timeout=20
    )

    response.raise_for_status()
    results = response.json().get("results", [])

    if not results:
        raise ValueError("Location not found. Try another city.")

    return results[0]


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

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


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

    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()

    data = response.json().get("hourly", {})
    frame = pd.DataFrame(data)

    if frame.empty or not all(c in frame for c in FEATURES):
        raise ValueError("Historical weather data unavailable.")

    return frame


def train_models(history):

    df = history[FEATURES].apply(
        pd.to_numeric,
        errors="coerce"
    )

    X = df.iloc[:-1].copy()

    y = df[
        [
            "temperature_2m",
            "precipitation",
            "wind_speed_10m"
        ]
    ].shift(-1).iloc[:-1]

    data = pd.concat(
        [X, y.add_prefix("target_")],
        axis=1
    ).dropna()

    X = data[FEATURES]

    y = data[
        [
            "target_temperature_2m",
            "target_precipitation",
            "target_wind_speed_10m"
        ]
    ]

    if len(data) < 100:
        raise ValueError("Not enough historical weather data.")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        shuffle=False
    )

    model = RandomForestRegressor(
        n_estimators=120,
        random_state=42,
        min_samples_leaf=2,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    errors = {
        "Temperature MAE": mean_absolute_error(
            y_test.iloc[:, 0],
            predictions[:, 0]
        ),
        "Rainfall MAE": mean_absolute_error(
            y_test.iloc[:, 1],
            predictions[:, 1]
        ),
        "Wind Speed MAE": mean_absolute_error(
            y_test.iloc[:, 2],
            predictions[:, 2]
        )
    }

    model.fit(X, y)

    return model, errors, len(data)


# SIDEBAR
with st.sidebar:

    st.header("📍 Location Settings")

    place = st.text_input(
        "Enter City or Town",
        "Hubballi"
    )

    st.divider()

    st.subheader("⚠️ Alert Settings")

    rain_limit = st.number_input(
        "Heavy Rainfall (mm/hour)",
        min_value=1.0,
        value=10.0
    )

    wind_limit = st.number_input(
        "Strong Wind (km/h)",
        min_value=1.0,
        value=40.0
    )

    heat_limit = st.number_input(
        "High Temperature (°C)",
        min_value=20.0,
        value=38.0
    )

    st.caption("Demonstration warning thresholds.")


if st.button("🌤️ Get Local Weather", type="primary"):
    st.session_state["place"] = place


if "place" not in st.session_state:

    st.info("Enter a city and click Get Local Weather.")

    st.stop()


try:

    location = geocode(st.session_state["place"])

    lat = location["latitude"]
    lon = location["longitude"]

    st.subheader(
        f"📍 {location['name']}, "
        f"{location.get('admin1', '')}, "
        f"{location.get('country', '')}"
    )

    forecast = get_forecast(lat, lon)

    current = forecast.get("current", {})

    # CURRENT WEATHER
    st.header("🌡️ Current Weather")

    cols = st.columns(4)

    current_items = [
        ("Temperature", current.get("temperature_2m"), "°C"),
        ("Humidity", current.get("relative_humidity_2m"), "%"),
        ("Rainfall", current.get("precipitation"), "mm"),
        ("Wind Speed", current.get("wind_speed_10m"), "km/h")
    ]

    for col, (label, value, unit) in zip(cols, current_items):

        col.metric(
            label,
            f"{value if value is not None else '—'} {unit}"
        )

    # AI MODEL
    with st.spinner("Training AI model..."):

        history = get_history(lat, lon)

        model, errors, n_rows = train_models(history)

    current_row = pd.DataFrame([
        {feature: current.get(feature) for feature in FEATURES}
    ])

    if current_row.isna().any().any():

        st.warning("Current weather data is incomplete.")

        st.stop()

    prediction = model.predict(current_row)[0]

    pred_temp = float(prediction[0])
    pred_rain = float(prediction[1])
    pred_wind = float(prediction[2])

    # PREDICTION
    st.header("🤖 AI Weather Prediction")
    st.caption("Estimated weather approximately one hour ahead.")

    p1, p2, p3 = st.columns(3)

    p1.metric(
        "Predicted Temperature",
        f"{pred_temp:.1f} °C"
    )

    p2.metric(
        "Predicted Rainfall",
        f"{max(0, pred_rain):.1f} mm"
    )

    p3.metric(
        "Predicted Wind Speed",
        f"{max(0, pred_wind):.1f} km/h"
    )

    # EARLY WARNING
    st.header("🚨 Early Warning System")

    alerts = []

    if pred_rain >= rain_limit:
        alerts.append(
            f"Heavy rainfall predicted: {pred_rain:.1f} mm/hour"
        )

    if pred_wind >= wind_limit:
        alerts.append(
            f"Strong wind predicted: {pred_wind:.1f} km/h"
        )

    if pred_temp >= heat_limit:
        alerts.append(
            f"High temperature predicted: {pred_temp:.1f} °C"
        )

    if alerts:

        for alert in alerts:
            st.error("⚠️ " + alert)

    else:

        st.success("No demonstration alert threshold crossed.")

    # WEATHER FORECAST
    st.header("📈 24-Hour Weather Forecast")

    hourly = forecast["hourly"]

    hourly_df = pd.DataFrame({
        "Time": pd.to_datetime(hourly["time"]),
        "Temperature (°C)": hourly["temperature_2m"],
        "Rainfall (mm)": hourly["precipitation"],
        "Wind Speed (km/h)": hourly["wind_speed_10m"]
    }).head(24).set_index("Time")

    st.line_chart(hourly_df)

    st.dataframe(
        hourly_df,
        use_container_width=True
    )

    # MODEL EVALUATION
    st.header("🧪 AI Model Evaluation")

    st.caption(
        f"Model trained using {n_rows:,} historical hourly records."
    )

    m1, m2, m3 = st.columns(3)

    for col, (name, value) in zip(
        [m1, m2, m3],
        errors.items()
    ):

        col.metric(name, f"{value:.2f}")

    st.info(
        "MAE measures the average prediction error. "
        "Lower values indicate better predictions."
    )

    # DOWNLOAD
    st.download_button(
        "⬇️ Download Weather Report",
        hourly_df.reset_index().to_csv(
            index=False
        ).encode("utf-8"),
        file_name="local_weather_report.csv",
        mime="text/csv"
    )

    st.caption(
        "Weather data source: Open-Meteo. "
        "Educational prototype, not an official warning service."
    )

except requests.RequestException as e:

    st.error(f"Weather API connection error: {e}")

except Exception as e:

    st.error(f"Application error: {e}")

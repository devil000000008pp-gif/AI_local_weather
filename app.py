
import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

# PAGE CONFIGURATION
st.set_page_config(
    page_title="AI Local Weather Prediction",
    page_icon="🌦️",
    layout="wide"
)

# WEBSITE BACKGROUND DESIGN
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #e0f2fe, #f0fdf4, #dbeafe);
}
[data-testid="stSidebar"] {
    background-color: #dbeafe;
}
h1 {
    color: #123b5d !important;
    font-weight: 800 !important;
}
h2, h3 {
    color: #164e63 !important;
}
[data-testid="stMetric"] {
    background-color: rgba(255,255,255,0.85);
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #bfdbfe;
}
.stButton > button {
    background-color: #087e8b;
    color: white;
    border-radius: 10px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

st.title("🌦️ AI-Based Local Weather Change Prediction")
st.caption("AI-powered local weather prediction and early warning system")

# WEATHER FEATURES
FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]

# LOCATION SEARCH
def clean_name(value):
    return str(value or "").strip().casefold().replace(".", "")


@st.cache_data(ttl=1800)
def geocode(place, district, state):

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
        timeout=20
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError("Location not found in India. Check spelling.")

    district_aliases = {
        "tumakuru": ["tumakuru", "tumkur"],
        "tumkur": ["tumkur", "tumakuru"],
        "bengaluru": ["bengaluru", "bangalore"],
        "bangalore": ["bangalore", "bengaluru"]
    }

    district_key = clean_name(district)
    state_key = clean_name(state)
    place_key = clean_name(place)

    district_names = district_aliases.get(
        district_key, [district_key]
    )

    matching = []

    for item in results:

        place_name = clean_name(item.get("name"))

        district_values = [
            clean_name(item.get("admin2")),
            clean_name(item.get("admin3")),
            clean_name(item.get("admin1"))
        ]

        state_name = clean_name(item.get("admin1"))

        place_match = place_name == place_key

        district_match = any(
            name in district_values
            for name in district_names
        )

        state_match = state_name == state_key

        if place_match and district_match and state_match:
            matching.append(item)

    if not matching:
        raise ValueError(
            f"Could not find {place} in {district}, {state}, India. "
            "Check the spelling and district."
        )

    return matching[0]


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

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


# HISTORICAL WEATHER DATA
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

    if frame.empty or not all(c in frame.columns for c in FEATURES):
        raise ValueError("Historical weather data unavailable.")

    return frame


# RANDOM FOREST AI MODEL
def train_models(history):

    df = history[FEATURES].apply(
        pd.to_numeric, errors="coerce"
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
        X, y, test_size=0.2, shuffle=False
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
            y_test.iloc[:, 0], predictions[:, 0]
        ),
        "Rainfall MAE": mean_absolute_error(
            y_test.iloc[:, 1], predictions[:, 1]
        ),
        "Wind Speed MAE": mean_absolute_error(
            y_test.iloc[:, 2], predictions[:, 2]
        )
    }

    model.fit(X, y)

    return model, errors, len(data)


# SIDEBAR
with st.sidebar:

    st.header("📍 Location Settings")

    state = st.text_input("Enter State", "Karnataka")
    district = st.text_input("Enter District", "Tumakuru")
    place = st.text_input("Enter Town / Village", "Gubbi")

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

# GET WEATHER BUTTON
if st.button("🌤️ Get Local Weather", type="primary"):

    st.session_state["place"] = place
    st.session_state["district"] = district
    st.session_state["state"] = state

if "place" not in st.session_state:
    st.info("Enter state, district and town, then click Get Local Weather.")
    st.stop()

# MAIN APPLICATION
try:

    location = geocode(
        st.session_state["place"],
        st.session_state["district"],
        st.session_state["state"]
    )

    lat = location["latitude"]
    lon = location["longitude"]

    st.subheader(
        f"📍 {location['name']}, "
        f"{location.get('admin2', '')}, "
        f"{location.get('admin1', '')}, India"
    )

    st.success("Location successfully detected!")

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
    with st.spinner("🤖 Training Random Forest AI model..."):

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
    pred_rain = max(0, float(prediction[1]))
    pred_wind = max(0, float(prediction[2]))

    # AI WEATHER PREDICTION
    st.header("🤖 AI Weather Prediction")
    st.caption("Estimated weather approximately one hour ahead.")

    p1, p2, p3 = st.columns(3)

    p1.metric("Predicted Temperature", f"{pred_temp:.1f} °C")
    p2.metric("Predicted Rainfall", f"{pred_rain:.1f} mm")
    p3.metric("Predicted Wind Speed", f"{pred_wind:.1f} km/h")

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

    # 24-HOUR FORECAST
    st.header("📈 24-Hour Weather Forecast")

    hourly = forecast["hourly"]

    hourly_df = pd.DataFrame({
        "Time": pd.to_datetime(hourly["time"]),
        "Temperature (°C)": hourly["temperature_2m"],
        "Rainfall (mm)": hourly["precipitation"],
        "Wind Speed (km/h)": hourly["wind_speed_10m"]
    }).head(24).set_index("Time")

    st.line_chart(hourly_df)

    st.dataframe(hourly_df, use_container_width=True)

    # MODEL EVALUATION
    st.header("🧪 AI Model Evaluation")

    st.caption(
        f"Model trained using {n_rows:,} historical hourly records."
    )

    m1, m2, m3 = st.columns(3)

    for col, (name, value) in zip([m1, m2, m3], errors.items()):
        col.metric(name, f"{value:.2f}")

    st.info(
        "MAE measures the average prediction error. "
        "Lower values indicate better predictions."
    )

    # DOWNLOAD REPORT
    st.header("📥 Download Weather Report")

    st.download_button(
        "⬇️ Download Weather Report",
        hourly_df.reset_index().to_csv(index=False).encode("utf-8"),
        file_name="local_weather_report.csv",
        mime="text/csv"
    )

    st.divider()

    st.caption(
        "Weather data source: Open-Meteo. "
        "Educational prototype, not an official weather warning service."
    )

except requests.RequestException as e:
    st.error(f"Weather API connection error: {e}")

except Exception as e:
    st.error(f"Application error: {e}")

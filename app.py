
import streamlit as st
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from weather_api import (
    FEATURES,
    geocode,
    get_forecast,
    get_history
)

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="AI Local Weather Prediction",
    page_icon="🌦️",
    layout="wide"
)

# =====================================
# BLUE WEBSITE AND SECTION DESIGN
# =====================================

st.markdown("""
<style>

/* Main website background */
.stApp {
    background: linear-gradient(
        135deg,
        #eaf6ff,
        #d9edff,
        #edf8ff
    );
}

/* Main heading */
h1 {
    color: #073763 !important;
    font-weight: 900 !important;
}

h2, h3 {
    color: #064578 !important;
    font-weight: 800 !important;
}

/* Normal text */
p, label {
    color: #173d5b;
}

/* SIDEBAR */
[data-testid="stSidebar"] {
    background: #cce6ff !important;
}

/* BLUE SECTION CARDS */
.st-key-current_section {
    background: #c5e7ff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #72bdf0 !important;
    margin-bottom: 18px !important;
}

.st-key-prediction_section {
    background: #d4e5ff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #83aef0 !important;
    margin-bottom: 18px !important;
}

.st-key-warning_section {
    background: #b9dcff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #579ee8 !important;
    margin-bottom: 18px !important;
}

.st-key-forecast_section {
    background: #d8f0ff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #79c9e9 !important;
    margin-bottom: 18px !important;
}

.st-key-evaluation_section {
    background: #c8e0ff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #82aee8 !important;
    margin-bottom: 18px !important;
}

.st-key-download_section {
    background: #dcecff !important;
    padding: 22px !important;
    border-radius: 18px !important;
    border: 2px solid #91bce9 !important;
    margin-bottom: 18px !important;
}

/* METRIC CARDS - BLUE, NOT GREY */
[data-testid="stMetric"] {
    background: #ffffff !important;
    padding: 18px !important;
    border-radius: 14px !important;
    border: 2px solid #8ac8f0 !important;
    box-shadow: 0 3px 10px rgba(20, 90, 150, 0.10);
}

[data-testid="stMetricLabel"] p {
    color: #075985 !important;
    font-weight: 700 !important;
}

[data-testid="stMetricValue"] {
    color: #064b82 !important;
    font-weight: 900 !important;
}

/* BUTTON */
.stButton > button {
    background: #087eaf !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: bold !important;
    padding: 12px 22px !important;
}

.stButton > button:hover {
    background: #064b82 !important;
    color: white !important;
}

/* INPUT BOXES */
.stTextInput input,
.stNumberInput input {
    background: white !important;
    color: #073763 !important;
    border: 2px solid #8ac8f0 !important;
    border-radius: 9px !important;
}

/* TABLE */
[data-testid="stDataFrame"] {
    background: white !important;
    border-radius: 12px !important;
}

/* DOWNLOAD BUTTON */
.stDownloadButton button {
    background: #075985 !important;
    color: white !important;
    border-radius: 10px !important;
    font-weight: bold !important;
}

</style>
""", unsafe_allow_html=True)

# =====================================
# TITLE
# =====================================

st.title("🌦️ AI-Based Local Weather Change Prediction")

st.caption(
    "AI-powered local weather prediction and early warning system"
)

# =====================================
# RANDOM FOREST MODEL
# =====================================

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


# =====================================
# SIDEBAR SETTINGS
# =====================================

with st.sidebar:

    st.header("📍 Location Settings")

    state = st.text_input(
        "State",
        "Karnataka"
    )

    district = st.text_input(
        "District",
        "Tumakuru"
    )

    place = st.text_input(
        "Town / Village",
        "Gubbi"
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

# =====================================
# GET LOCAL WEATHER BUTTON
# =====================================

if st.button("🌤️ Get Local Weather", type="primary"):

    st.session_state["search_location"] = {
        "state": state,
        "district": district,
        "place": place
    }

if "search_location" not in st.session_state:

    st.info(
        "Enter your state, district and town in the sidebar, "
        "then click Get Local Weather."
    )

    st.stop()

# =====================================
# MAIN APPLICATION
# =====================================

try:

    selected = st.session_state["search_location"]

    with st.spinner("📍 Finding your location..."):

        location = geocode(
            selected["place"],
            selected["district"],
            selected["state"]
        )

    lat = location["latitude"]
    lon = location["longitude"]

    st.success(
        f"Location found: {location['name']}, "
        f"{location.get('admin2', selected['district'])}, "
        f"{location.get('admin1', selected['state'])}, India"
    )

    # =================================
    # GET WEATHER
    # =================================

    with st.spinner("🌤️ Loading local weather..."):

        forecast = get_forecast(lat, lon)

    current = forecast.get("current", {})

    # =================================
    # CURRENT WEATHER SECTION
    # =================================

    with st.container(key="current_section"):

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

    # =================================
    # AI MODEL TRAINING
    # =================================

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

    # =================================
    # AI PREDICTION SECTION
    # =================================

    with st.container(key="prediction_section"):

        st.header("🤖 AI Weather Prediction")

        st.caption(
            "Estimated weather approximately one hour ahead."
        )

        p1, p2, p3 = st.columns(3)

        p1.metric(
            "Predicted Temperature",
            f"{pred_temp:.1f} °C"
        )

        p2.metric(
            "Predicted Rainfall",
            f"{pred_rain:.1f} mm"
        )

        p3.metric(
            "Predicted Wind Speed",
            f"{pred_wind:.1f} km/h"
        )

    # =================================
    # EARLY WARNING SECTION
    # =================================

    with st.container(key="warning_section"):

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

            st.success(
                "No demonstration alert threshold crossed."
            )

    # =================================
    # WEATHER FORECAST SECTION
    # =================================

    with st.container(key="forecast_section"):

        st.header("📈 24-Hour Weather Forecast")

        hourly = forecast["hourly"]

        hourly_df = pd.DataFrame({
            "Time": pd.to_datetime(hourly["time"]),
            "Temperature (°C)": hourly["temperature_2m"],
            "Rainfall (mm)": hourly["precipitation"],
            "Wind Speed (km/h)": hourly["wind_speed_10m"]
        }).head(24).set_index("Time")

        st.line_chart(
            hourly_df,
            use_container_width=True
        )

        st.dataframe(
            hourly_df,
            use_container_width=True
        )

    # =================================
    # MODEL EVALUATION SECTION
    # =================================

    with st.container(key="evaluation_section"):

        st.header("🧪 AI Model Evaluation")

        st.caption(
            f"Model trained using {n_rows:,} historical hourly records."
        )

        m1, m2, m3 = st.columns(3)

        for col, (name, value) in zip(
            [m1, m2, m3],
            errors.items()
        ):

            col.metric(
                name,
                f"{value:.2f}"
            )

        st.info(
            "MAE measures the average prediction error. "
            "Lower values indicate better predictions."
        )

    # =================================
    # DOWNLOAD SECTION
    # =================================

    with st.container(key="download_section"):

        st.header("📥 Download Weather Report")

        st.download_button(
            "⬇️ Download Weather Report",
            hourly_df.reset_index().to_csv(
                index=False
            ).encode("utf-8"),
            file_name="local_weather_report.csv",
            mime="text/csv"
        )

    st.divider()

    st.caption(
        "Weather data source: Open-Meteo. "
        "Educational prototype, not an official warning service."
    )

except requests.RequestException as e:
    st.error(f"Weather API connection error: {e}")

except Exception as e:
    st.error(f"Application error: {e}")


import streamlit as st
import pandas as pd
import requests

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

# IMPORT YOUR SEPARATE PROJECT FILE
from weather_api import geocode, get_forecast, get_history


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Local Weather Prediction",
    page_icon="🌦️",
    layout="wide"
)


# ==========================================
# WEBSITE DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        135deg,
        #e0f2fe,
        #f0fdf4,
        #dbeafe
    );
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

.stButton > button:hover {
    background-color: #065b65;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# WEBSITE TITLE
# ==========================================

st.title("🌦️ AI-Based Local Weather Change Prediction")

st.caption(
    "AI-powered local weather prediction and early warning system"
)


# ==========================================
# WEATHER FEATURES
# ==========================================

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]


# ==========================================
# SIDEBAR LOCATION SETTINGS
# ==========================================

with st.sidebar:

    st.header("📍 Location Settings")

    state = st.text_input(
        "Enter State",
        value="Karnataka"
    )

    district = st.text_input(
        "Enter District",
        value="Tumakuru"
    )

    place = st.text_input(
        "Enter Town / Village",
        value="Gubbi"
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

    st.divider()

    st.caption("Weather data: Open-Meteo")


# ==========================================
# GET LOCAL WEATHER BUTTON
# ==========================================

if st.button(
    "🌤️ Get Local Weather",
    type="primary"
):

    st.session_state["place"] = place.strip()
    st.session_state["district"] = district.strip()
    st.session_state["state"] = state.strip()


if "place" not in st.session_state:

    st.info(
        "Enter your State, District and Town/Village "
        "and click Get Local Weather."
    )

    st.stop()


# ==========================================
# MAIN APPLICATION
# ==========================================

try:

    # --------------------------------------
    # LOCATION DETECTION
    # --------------------------------------

    with st.spinner("📍 Finding your location..."):

        location = geocode(
            st.session_state["place"],
            st.session_state["district"],
            st.session_state["state"]
        )

    lat = location["latitude"]
    lon = location["longitude"]

    st.subheader(
        f"📍 {location['name']}, "
        f"{location.get('admin2') or st.session_state['district']}, "
        f"{location.get('admin1') or st.session_state['state']}, India"
    )

    st.success("Location successfully detected!")


    # --------------------------------------
    # WEATHER FORECAST API
    # --------------------------------------

    with st.spinner("🌤️ Loading local weather..."):

        forecast = get_forecast(lat, lon)

    current = forecast.get("current", {})


    # --------------------------------------
    # CURRENT WEATHER
    # --------------------------------------

    st.header("🌡️ Current Weather")

    cols = st.columns(4)

    current_items = [

        (
            "Temperature",
            current.get("temperature_2m"),
            "°C"
        ),

        (
            "Humidity",
            current.get("relative_humidity_2m"),
            "%"
        ),

        (
            "Rainfall",
            current.get("precipitation"),
            "mm"
        ),

        (
            "Wind Speed",
            current.get("wind_speed_10m"),
            "km/h"
        )

    ]

    for col, (label, value, unit) in zip(
        cols,
        current_items
    ):

        col.metric(
            label,
            f"{value if value is not None else '—'} {unit}"
        )


    # --------------------------------------
    # HISTORICAL WEATHER DATA
    # --------------------------------------

    with st.spinner(
        "📊 Loading historical weather data..."
    ):

        history = get_history(lat, lon)


    # --------------------------------------
    # RANDOM FOREST AI MODEL
    # --------------------------------------

    with st.spinner(
        "🤖 Training Random Forest AI model..."
    ):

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
            [
                X,
                y.add_prefix("target_")
            ],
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
            raise ValueError(
                "Not enough historical weather data."
            )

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


    # --------------------------------------
    # CURRENT WEATHER INPUT
    # --------------------------------------

    current_row = pd.DataFrame([
        {
            feature: current.get(feature)
            for feature in FEATURES
        }
    ])

    if current_row.isna().any().any():

        st.warning(
            "Current weather information is incomplete."
        )

        st.stop()


    # --------------------------------------
    # AI WEATHER PREDICTION
    # --------------------------------------

    prediction = model.predict(current_row)[0]

    pred_temp = float(prediction[0])

    pred_rain = max(
        0,
        float(prediction[1])
    )

    pred_wind = max(
        0,
        float(prediction[2])
    )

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


    # --------------------------------------
    # EARLY WARNING SYSTEM
    # --------------------------------------

    st.header("🚨 Early Warning System")

    alerts = []

    if pred_rain >= rain_limit:

        alerts.append(
            f"Heavy rainfall predicted: "
            f"{pred_rain:.1f} mm/hour"
        )

    if pred_wind >= wind_limit:

        alerts.append(
            f"Strong wind predicted: "
            f"{pred_wind:.1f} km/h"
        )

    if pred_temp >= heat_limit:

        alerts.append(
            f"High temperature predicted: "
            f"{pred_temp:.1f} °C"
        )

    if alerts:

        for alert in alerts:

            st.error("⚠️ " + alert)

    else:

        st.success(
            "No demonstration alert threshold crossed."
        )


    # --------------------------------------
    # 24-HOUR WEATHER FORECAST
    # --------------------------------------

    st.header("📈 24-Hour Weather Forecast")

    hourly = forecast["hourly"]

    hourly_df = pd.DataFrame({

        "Time": pd.to_datetime(
            hourly["time"]
        ),

        "Temperature (°C)": hourly[
            "temperature_2m"
        ],

        "Rainfall (mm)": hourly[
            "precipitation"
        ],

        "Wind Speed (km/h)": hourly[
            "wind_speed_10m"
        ]

    }).head(24).set_index("Time")


    st.line_chart(hourly_df)

    st.dataframe(
        hourly_df,
        use_container_width=True
    )


    # --------------------------------------
    # AI MODEL EVALUATION
    # --------------------------------------

    st.header("🧪 AI Model Evaluation")

    st.caption(
        f"Model trained using {len(data):,} "
        "historical hourly records."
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


    # --------------------------------------
    # DOWNLOAD WEATHER REPORT
    # --------------------------------------

    st.header("📥 Download Weather Report")

    st.download_button(

        "⬇️ Download Weather Report",

        hourly_df.reset_index().to_csv(
            index=False
        ).encode("utf-8"),

        file_name="local_weather_report.csv",

        mime="text/csv"

    )


    # --------------------------------------
    # FOOTER
    # --------------------------------------

    st.divider()

    st.caption(
        "Weather data source: Open-Meteo. "
        "Educational prototype, not an official "
        "weather warning service."
    )


# ==========================================
# ERROR HANDLING
# ==========================================

except requests.RequestException as e:

    st.error(
        f"Weather API connection error: {e}"
    )

except ValueError as e:

    st.error(
        f"Location or data error: {e}"
    )

except Exception as e:

    st.error(
        f"Application error: {e}"
    )

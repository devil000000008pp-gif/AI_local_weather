
import streamlit as st
import pandas as pd
import requests
import re
from datetime import date, timedelta
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Local Weather Prediction",
    page_icon="🌦️",
    layout="wide"
)

# ==========================================
# 2. BLUE WEBSITE DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #e0f2fe, #eff6ff, #dbeafe);
}

[data-testid="stSidebar"] {
    background-color: #dbeafe;
}

h1, h2, h3 {
    color: #075985 !important;
    font-weight: 800 !important;
}

p, label {
    color: #164e63;
}

[data-testid="stMetric"] {
    background: linear-gradient(135deg, #bfdbfe, #dbeafe);
    border: 2px solid #60a5fa;
    border-radius: 15px;
    padding: 20px;
}

[data-testid="stMetricLabel"] {
    color: #075985 !important;
    font-weight: bold;
}

[data-testid="stMetricValue"] {
    color: #0c4a6e !important;
    font-weight: bold;
}

.stButton > button {
    background-color: #0369a1;
    color: white !important;
    border-radius: 12px;
    border: none;
    font-weight: bold;
    padding: 12px;
}

.stButton > button:hover {
    background-color: #075985;
    color: white !important;
}

[data-testid="stDataFrame"] {
    border: 2px solid #60a5fa;
    border-radius: 12px;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. TITLE
# ==========================================

st.title("🌦️ AI-Based Local Weather Change Prediction")

st.caption(
    "AI-powered worldwide weather prediction "
    "and early warning system"
)

# ==========================================
# 4. WEATHER FEATURES
# ==========================================

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]

TARGETS = [
    "temperature_2m",
    "precipitation",
    "wind_speed_10m"
]

# ==========================================
# 5. TEXT CLEANING
# ==========================================

def clean(value):
    return re.sub(
        r"[^a-z0-9]",
        "",
        str(value or "").lower()
    )


# ==========================================
# 6. WORLDWIDE LOCATION SEARCH
# ==========================================

@st.cache_data(ttl=1800)
def geocode(place, district="", state="", country=""):

    place = place.strip()
    district = district.strip()
    state = state.strip()
    country = country.strip()

    if not place:
        raise ValueError("Please enter a town or city name.")

    url = "https://geocoding-api.open-meteo.com/v1/search"

    response = requests.get(
        url,
        params={
            "name": place,
            "count": 100,
            "language": "en",
            "format": "json"
        },
        timeout=(15, 45)
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError(
            f"'{place}' was not found. "
            "Check the spelling or enter a nearby city."
        )

    # Country name aliases
    aliases = {
        "usa": "unitedstates",
        "us": "unitedstates",
        "uk": "unitedkingdom",
        "uae": "unitedarabemirates",
        "southkorea": "republicofkorea",
        "russia": "russianfederation"
    }

    country_key = clean(country)
    country_key = aliases.get(country_key, country_key)

    # Filter by country if provided
    if country_key:

        country_matches = [
            item for item in results
            if aliases.get(
                clean(item.get("country")),
                clean(item.get("country"))
            ) == country_key
            or clean(item.get("country_code")) == country_key
        ]

        if not country_matches:
            raise ValueError(
                f"No result for '{place}' was found in "
                f"'{country}'. Check the country name."
            )

        results = country_matches

    district_key = clean(district)
    state_key = clean(state)
    place_key = clean(place)

    # Rank matching locations
    def score(item):

        points = 0

        name = clean(item.get("name"))
        admin1 = clean(item.get("admin1"))
        admin2 = clean(item.get("admin2"))
        admin3 = clean(item.get("admin3"))

        if name == place_key:
            points += 100
        elif place_key in name or name in place_key:
            points += 40

        if state_key and state_key in [admin1, admin2, admin3]:
            points += 40

        if district_key and district_key in [admin1, admin2, admin3]:
            points += 30

        if country_key and clean(item.get("country")) == country_key:
            points += 60

        return points

    # Remove duplicate coordinates
    unique = {}

    for item in results:
        key = (
            item.get("latitude"),
            item.get("longitude")
        )
        unique[key] = item

    results = list(unique.values())

    results.sort(
        key=score,
        reverse=True
    )

    return results[0]


# ==========================================
# 7. WEATHER FORECAST API
# ==========================================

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
        timeout=(15, 60)
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# 8. HISTORICAL WEATHER API
# ==========================================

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
        timeout=(15, 90)
    )

    response.raise_for_status()

    data = response.json().get("hourly", {})

    frame = pd.DataFrame(data)

    if frame.empty:
        raise ValueError(
            "Historical weather data is unavailable."
        )

    for feature in FEATURES:
        if feature not in frame.columns:
            raise ValueError(
                f"Missing historical feature: {feature}"
            )

    return frame


# ==========================================
# 9. RANDOM FOREST AI MODEL
# ==========================================

def train_model(history):

    df = history[FEATURES].apply(
        pd.to_numeric,
        errors="coerce"
    )

    X = df[FEATURES].iloc[:-1].copy()

    y = df[TARGETS].shift(-1).iloc[:-1].copy()

    data = pd.concat(
        [
            X,
            y.add_prefix("target_")
        ],
        axis=1
    ).dropna()

    if len(data) < 100:
        raise ValueError(
            "Not enough historical weather records."
        )

    X = data[FEATURES]

    y = data[
        [
            "target_temperature_2m",
            "target_precipitation",
            "target_wind_speed_10m"
        ]
    ]

    split = int(len(data) * 0.8)

    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    model = RandomForestRegressor(
        n_estimators=100,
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

    # Train final model using all available records
    model.fit(X, y)

    return model, errors, len(data)


# ==========================================
# 10. SIDEBAR
# ==========================================

with st.sidebar:

    st.header("🌍 Location Settings")

    country = st.text_input(
        "Enter Country",
        "India"
    )

    state = st.text_input(
        "Enter State / Province",
        "Karnataka"
    )

    district = st.text_input(
        "Enter District (optional)",
        "Tumakuru"
    )

    place = st.text_input(
        "Enter City / Town / Village",
        "Gubbi"
    )

    st.caption(
        "For worldwide searches, enter the location "
        "and its country."
    )

    st.divider()

    st.subheader("⚠️ Early Warning Settings")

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

# ==========================================
# 11. LOCATION SEARCH BUTTON
# ==========================================

if st.button(
    "🌤️ Get Local Weather",
    type="primary"
):

    st.session_state["selected_location"] = {
        "place": place,
        "district": district,
        "state": state,
        "country": country
    }

    # Clear old results from the screen state
    st.session_state.pop("old_location", None)

if "selected_location" not in st.session_state:

    st.info(
        "🌍 Enter your country, state and city, "
        "then click Get Local Weather."
    )

    st.stop()

selected = st.session_state["selected_location"]

# ==========================================
# 12. MAIN APPLICATION
# ==========================================

try:

    with st.spinner("🌍 Searching worldwide location..."):

        location = geocode(
            selected["place"],
            selected["district"],
            selected["state"],
            selected["country"]
        )

    lat = location["latitude"]
    lon = location["longitude"]

    st.success(
        "📍 Location found successfully!"
    )

    st.subheader(
        f"📍 {location.get('name', '')}, "
        f"{location.get('admin2', '')}, "
        f"{location.get('admin1', '')}, "
        f"{location.get('country', '')}"
    )

    st.caption(
        f"Latitude: {lat:.4f} | Longitude: {lon:.4f}"
    )

    # ======================================
    # 13. GET CURRENT WEATHER
    # ======================================

    with st.spinner("🌦️ Loading current weather..."):

        forecast = get_forecast(lat, lon)

    current = forecast.get("current", {})

    if not current:
        raise ValueError(
            "Current weather information is unavailable."
        )

    # ======================================
    # 14. CURRENT WEATHER
    # ======================================

    st.header("🌡️ Current Weather")

    c1, c2, c3, c4 = st.columns(4)

    weather_items = [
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
        [c1, c2, c3, c4],
        weather_items
    ):

        col.metric(
            label,
            f"{value if value is not None else '—'} {unit}"
        )

    # ======================================
    # 15. AI WEATHER PREDICTION
    # ======================================

    st.header("🤖 AI Weather Prediction")

    st.caption(
        "Estimated weather approximately one hour ahead."
    )

    model_ready = False

    try:

        with st.spinner(
            "Training Random Forest AI model..."
        ):

            history = get_history(lat, lon)

            model, errors, n_rows = train_model(history)

        current_row = pd.DataFrame([
            {
                feature: current.get(feature)
                for feature in FEATURES
            }
        ])

        current_row = current_row.apply(
            pd.to_numeric,
            errors="coerce"
        )

        if current_row.isna().any().any():
            raise ValueError(
                "Current weather data is incomplete."
            )

        prediction = model.predict(current_row)[0]

        pred_temp = float(prediction[0])
        pred_rain = max(0, float(prediction[1]))
        pred_wind = max(0, float(prediction[2]))

        model_ready = True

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

    except Exception as e:

        st.warning(
            f"AI prediction temporarily unavailable: {e}"
        )

    # ======================================
    # 16. EARLY WARNING SYSTEM
    # ======================================

    st.header("🚨 Early Warning System")

    if model_ready:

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
                "✅ No demonstration warning threshold crossed."
            )

    else:

        st.info(
            "AI warning is unavailable until model training succeeds."
        )

    # ======================================
    # 17. 24-HOUR FORECAST
    # ======================================

    st.header("📈 24-Hour Weather Forecast")

    hourly = forecast.get("hourly", {})

    hourly_df = pd.DataFrame({
        "Time": pd.to_datetime(hourly["time"]),
        "Temperature (°C)": hourly["temperature_2m"],
        "Rainfall (mm)": hourly["precipitation"],
        "Wind Speed (km/h)": hourly["wind_speed_10m"]
    }).head(24)

    hourly_df = hourly_df.set_index("Time")

    st.subheader("🌡️ Weather Trends")

    st.line_chart(
        hourly_df[
            [
                "Temperature (°C)",
                "Rainfall (mm)",
                "Wind Speed (km/h)"
            ]
        ]
    )

    st.subheader("📋 Hourly Weather Details")

    st.dataframe(
        hourly_df,
        use_container_width=True
    )

    # ======================================
    # 18. AI MODEL EVALUATION
    # ======================================

    if model_ready:

        st.header("🧪 AI Model Evaluation")

        st.caption(
            f"Training records: {n_rows:,} hourly observations."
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
            "MAE (Mean Absolute Error) measures average "
            "prediction error. Lower values generally indicate "
            "better predictions."
        )

    # ======================================
    # 19. DOWNLOAD WEATHER REPORT
    # ======================================

    st.header("📥 Download Weather Report")

    csv_data = hourly_df.reset_index().to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇️ Download Weather Report",
        data=csv_data,
        file_name="worldwide_weather_report.csv",
        mime="text/csv"
    )

    # ======================================
    # 20. FOOTER
    # ======================================

    st.divider()

    st.caption(
        "🌍 AI-Based Local Weather Change Prediction "
        "and Early Warning System"
    )

    st.caption(
        "Weather data source: Open-Meteo. "
        "Educational prototype, not an official weather warning service."
    )

except requests.RequestException as e:

    st.error(
        f"Weather API connection error: {e}. "
        "Please check your internet connection or try again."
    )

except Exception as e:

    st.error(
        f"Location or application error: {e}"
    )

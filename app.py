
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

# =====================================================
# PAGE SETTINGS
# =====================================================
st.set_page_config(
    page_title="SkyWeather AI",
    page_icon="🌦️",
    layout="wide"
)

# =====================================================
# BLUE THEME CSS
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(135deg, #eaf6ff, #d9edff, #f5faff);
    font-family: 'Inter', sans-serif;
    color: #102a43;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #063b73, #0876bd);
}

[data-testid="stSidebar"] * {
    color: white !important;
}

h1, h2, h3, h4, p, label {
    color: #102a43 !important;
}

.main-title {
    font-size: 36px;
    font-weight: 800;
    color: #064780 !important;
}

.subtitle {
    color: #315b7d !important;
    font-size: 15px;
}

.metric-card {
    background: rgba(255,255,255,0.88);
    border: 1px solid #b8dcf5;
    border-radius: 18px;
    padding: 20px;
    box-shadow: 0 5px 18px rgba(15, 76, 129, 0.10);
    backdrop-filter: blur(12px);
    min-height: 125px;
}

.metric-label {
    color: #416581 !important;
    font-size: 14px;
    font-weight: 600;
}

.metric-value {
    color: #064780 !important;
    font-size: 29px;
    font-weight: 800;
    margin-top: 8px;
}

.weather-card {
    background: rgba(255,255,255,0.9);
    border: 1px solid #b8dcf5;
    border-radius: 18px;
    padding: 20px;
    box-shadow: 0 5px 18px rgba(15, 76, 129, 0.08);
}

.risk-success {
    background: #d9f5e8;
    border-left: 7px solid #138653;
    border-radius: 12px;
    padding: 17px;
    color: #075c35 !important;
    font-weight: 700;
    font-size: 16px;
}

.risk-warning {
    background: #fff0c2;
    border-left: 7px solid #d28b00;
    border-radius: 12px;
    padding: 17px;
    color: #754900 !important;
    font-weight: 700;
    font-size: 16px;
}

.risk-danger {
    background: #ffe0e0;
    border-left: 7px solid #c62828;
    border-radius: 12px;
    padding: 17px;
    color: #8b1111 !important;
    font-weight: 700;
    font-size: 16px;
}

.stButton > button {
    background: linear-gradient(90deg, #0757a6, #1385d4);
    color: white !important;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    padding: 9px 20px;
}

.stButton > button:hover {
    background: #063b73;
    color: white !important;
    border: none;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #c6e2f5;
    border-radius: 14px;
    padding: 15px;
}

[data-testid="stMetricLabel"] {
    color: #315b7d !important;
}

[data-testid="stMetricValue"] {
    color: #064780 !important;
}

div[data-baseweb="select"] > div {
    background-color: white;
    border-color: #9ac9ed;
}

hr {
    border-color: #b8dcf5;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# API SETTINGS
# =====================================================
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

FEATURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure"
]


# =====================================================
# SESSION STATE
# =====================================================
if "selected_city" not in st.session_state:
    st.session_state.selected_city = None


# =====================================================
# WEATHER FUNCTIONS
# =====================================================
@st.cache_data(ttl=1800)
def search_city(city):
    try:
        response = requests.get(
            GEO_URL,
            params={
                "name": city,
                "count": 10,
                "language": "en",
                "format": "json"
            },
            timeout=15
        )
        response.raise_for_status()
        return response.json().get("results", [])
    except Exception:
        return []


@st.cache_data(ttl=600)
def get_weather(lat, lon):
    try:
        response = requests.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": ",".join(FEATURES),
                "hourly": (
                    "temperature_2m,"
                    "precipitation_probability,"
                    "relative_humidity_2m"
                ),
                "daily": (
                    "weather_code,"
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "timezone": "auto",
                "forecast_days": 7
            },
            timeout=20
        )
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


@st.cache_data(ttl=3600)
def get_historical_weather(lat, lon, start_date, end_date):
    try:
        response = requests.get(
            ARCHIVE_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": start_date,
                "end_date": end_date,
                "daily": (
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_sum"
                ),
                "timezone": "auto"
            },
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


def get_weather_description(code):
    descriptions = {
        0: "Clear Sky ☀️",
        1: "Mainly Clear 🌤️",
        2: "Partly Cloudy ⛅",
        3: "Overcast ☁️",
        45: "Foggy 🌫️",
        48: "Foggy 🌫️",
        51: "Light Drizzle 🌦️",
        53: "Drizzle 🌦️",
        55: "Heavy Drizzle 🌧️",
        61: "Light Rain 🌧️",
        63: "Moderate Rain 🌧️",
        65: "Heavy Rain 🌧️",
        71: "Light Snow ❄️",
        73: "Snow ❄️",
        75: "Heavy Snow ❄️",
        80: "Rain Showers 🌦️",
        81: "Rain Showers 🌧️",
        82: "Heavy Rain Showers ⛈️",
        95: "Thunderstorm ⛈️",
        96: "Thunderstorm with Hail ⛈️",
        99: "Severe Thunderstorm ⛈️"
    }
    return descriptions.get(code, "Weather Information Unavailable")


def metric_card(label, value):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# SIDEBAR
# =====================================================
st.sidebar.markdown("## 🌦️ SkyWeather AI")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Historical Analysis",
        "AI Prediction",
        "Early Warning",
        "Other Cities"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption("AI-Based Local Weather Change Prediction")


# =====================================================
# HEADER
# =====================================================
st.markdown(
    '<div class="main-title">🌦️ SkyWeather AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">AI-Based Local Weather Change Prediction and Early Warning System</div>',
    unsafe_allow_html=True
)

st.markdown("---")


# =====================================================
# CITY SEARCH
# =====================================================
city_name = st.text_input(
    "🔍 Search City / Town",
    placeholder="Example: Bangalore, Tumakuru, Delhi, Mumbai"
)

if st.button("Search Location"):
    if city_name.strip():
        results = search_city(city_name.strip())

        if results:
            st.session_state.city_results = results
        else:
            st.session_state.city_results = []
            st.error("Location not found. Please try another city.")

if "city_results" in st.session_state and st.session_state.city_results:
    options = st.session_state.city_results

    labels = [
        f"{item['name']}, {item.get('admin1', '')}, {item.get('country', '')}"
        for item in options
    ]

    selected_label = st.selectbox(
        "Select your location",
        labels
    )

    selected_index = labels.index(selected_label)
    selected = options[selected_index]

    st.session_state.selected_city = {
        "name": selected["name"],
        "latitude": selected["latitude"],
        "longitude": selected["longitude"],
        "country": selected.get("country", ""),
        "admin": selected.get("admin1", "")
    }


# =====================================================
# DEFAULT LOCATION
# =====================================================
if not st.session_state.selected_city:
    st.session_state.selected_city = {
        "name": "Bangalore",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "country": "India",
        "admin": "Karnataka"
    }

city = st.session_state.selected_city
lat = city["latitude"]
lon = city["longitude"]

st.markdown(
    f"### 📍 {city['name']}, {city['admin']}, {city['country']}"
)

weather = get_weather(lat, lon)

if weather is None:
    st.error("Unable to load weather data. Please try again later.")
    st.stop()


# =====================================================
# CURRENT WEATHER DATA
# =====================================================
current = weather.get("current", {})
daily = weather.get("daily", {})
hourly = weather.get("hourly", {})

temperature = current.get("temperature_2m", 0)
humidity = current.get("relative_humidity_2m", 0)
rainfall = current.get("precipitation", 0)
wind = current.get("wind_speed_10m", 0)
pressure = current.get("surface_pressure", 0)


# =====================================================
# DASHBOARD
# =====================================================
if page == "Dashboard":

    st.subheader("🌤️ Current Weather Overview")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        metric_card("🌡️ Temperature", f"{temperature} °C")

    with col2:
        metric_card("💧 Humidity", f"{humidity} %")

    with col3:
        metric_card("🌧️ Rainfall", f"{rainfall} mm")

    with col4:
        metric_card("💨 Wind Speed", f"{wind} km/h")

    with col5:
        metric_card("🌍 Pressure", f"{pressure} hPa")

    st.markdown("---")

    st.subheader("📅 7-Day Weather Forecast")

    forecast_df = pd.DataFrame({
        "Date": daily.get("time", []),
        "Maximum Temperature": daily.get("temperature_2m_max", []),
        "Minimum Temperature": daily.get("temperature_2m_min", []),
        "Rain Probability": daily.get(
            "precipitation_probability_max", []
        ),
        "Weather Code": daily.get("weather_code", [])
    })

    if not forecast_df.empty:
        for _, row in forecast_df.iterrows():
            description = get_weather_description(
                int(row["Weather Code"])
            )

            st.markdown(f"""
            <div class="weather-card">
                <b style="color:#064780;">📅 {row['Date']}</b><br>
                <span style="color:#315b7d;">{description}</span><br>
                <b style="color:#064780;">
                🌡️ Max: {row['Maximum Temperature']} °C
                &nbsp;&nbsp; Min: {row['Minimum Temperature']} °C
                </b><br>
                <span style="color:#315b7d;">
                🌧️ Rain Probability: {row['Rain Probability']}%
                </span>
            </div>
            """, unsafe_allow_html=True)

            st.write("")

    st.markdown("---")

    st.subheader("📈 Hourly Temperature")

    hourly_df = pd.DataFrame({
        "Time": hourly.get("time", []),
        "Temperature": hourly.get("temperature_2m", [])
    })

    if not hourly_df.empty:
        hourly_df["Time"] = pd.to_datetime(hourly_df["Time"])

        fig = px.line(
            hourly_df.head(24),
            x="Time",
            y="Temperature",
            markers=True,
            title="Next 24 Hours Temperature"
        )

        fig.update_traces(
            line_color="#0876bd",
            marker_color="#064780",
            line_width=3
        )

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="rgba(255,255,255,0)",
            font_color="#102a43"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("🌧️ Rain Probability")

    rain_df = pd.DataFrame({
        "Time": hourly.get("time", []),
        "Rain Probability": hourly.get(
            "precipitation_probability", []
        )
    })

    if not rain_df.empty:
        rain_df["Time"] = pd.to_datetime(rain_df["Time"])

        fig = px.bar(
            rain_df.head(24),
            x="Time",
            y="Rain Probability",
            title="Rain Probability – Next 24 Hours"
        )

        fig.update_traces(marker_color="#1385d4")

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="rgba(255,255,255,0)",
            font_color="#102a43"
        )

        st.plotly_chart(fig, use_container_width=True)


# =====================================================
# HISTORICAL ANALYSIS
# =====================================================
elif page == "Historical Analysis":

    st.subheader("📊 Historical Weather Analysis")

    selected_year = st.selectbox(
        "Select Year",
        list(range(date.today().year - 1, 2019, -1))
    )

    start_date = f"{selected_year}-01-01"

    if selected_year == date.today().year:
        end_date = date.today().isoformat()
    else:
        end_date = f"{selected_year}-12-31"

    history = get_historical_weather(
        lat,
        lon,
        start_date,
        end_date
    )

    if history and "daily" in history:

        hist = history["daily"]

        hist_df = pd.DataFrame({
            "Date": hist.get("time", []),
            "Maximum Temperature": hist.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature": hist.get(
                "temperature_2m_min", []
            ),
            "Rainfall": hist.get("precipitation_sum", [])
        })

        if not hist_df.empty:

            hist_df["Date"] = pd.to_datetime(hist_df["Date"])

            st.dataframe(
                hist_df,
                use_container_width=True
            )

            fig = px.line(
                hist_df,
                x="Date",
                y=[
                    "Maximum Temperature",
                    "Minimum Temperature"
                ],
                title="Historical Temperature Analysis"
            )

            fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="rgba(255,255,255,0)",
                font_color="#102a43"
            )

            fig.update_traces(line_width=2)

            st.plotly_chart(fig, use_container_width=True)

            rain_fig = px.bar(
                hist_df,
                x="Date",
                y="Rainfall",
                title="Historical Rainfall Analysis"
            )

            rain_fig.update_traces(marker_color="#1385d4")

            rain_fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="rgba(255,255,255,0)",
                font_color="#102a43"
            )

            st.plotly_chart(
                rain_fig,
                use_container_width=True
            )

            csv = hist_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇️ Download Historical Data CSV",
                data=csv,
                file_name=f"{city['name']}_{selected_year}_weather.csv",
                mime="text/csv"
            )

        else:
            st.warning("No historical data available.")

    else:
        st.error("Unable to retrieve historical weather data.")


# =====================================================
# AI PREDICTION
# =====================================================
elif page == "AI Prediction":

    st.subheader("🤖 AI Weather Prediction")

    st.markdown("""
    <div class="weather-card">
        <h3 style="color:#064780;">AI-Based Weather Analysis</h3>
        <p style="color:#315b7d;">
        This section is designed to connect machine learning
        models for predicting local weather changes.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("### Current Weather Inputs")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Temperature", f"{temperature} °C")

    with c2:
        st.metric("Humidity", f"{humidity}%")

    with c3:
        st.metric("Wind Speed", f"{wind} km/h")

    st.info(
        "Machine learning model integration is required "
        "before this section can provide trained AI predictions."
    )

    st.write("### Planned Machine Learning Algorithms")

    st.markdown("""
    - Linear Regression
    - Decision Tree
    - Random Forest
    - Weather trend analysis
    - Early weather change prediction
    """)


# =====================================================
# EARLY WARNING
# =====================================================
elif page == "Early Warning":

    st.subheader("⚠️ Early Weather Warning System")

    st.write(
        "Weather risk assessment based on current weather conditions."
    )

    warnings = []

    if rainfall >= 20:
        warnings.append(
            ("danger", "🚨 Heavy Rainfall Alert",
             f"Current rainfall is {rainfall} mm. Heavy rainfall conditions detected.")
        )
    elif rainfall >= 5:
        warnings.append(
            ("warning", "⚠️ Rainfall Warning",
             f"Current rainfall is {rainfall} mm. Monitor local weather conditions.")
        )

    if wind >= 50:
        warnings.append(
            ("danger", "🚨 High Wind Alert",
             f"Wind speed is {wind} km/h. Strong winds detected.")
        )
    elif wind >= 30:
        warnings.append(
            ("warning", "⚠️ Wind Warning",
             f"Wind speed is {wind} km/h. Be cautious outdoors.")
        )

    if temperature >= 40:
        warnings.append(
            ("danger", "🚨 Extreme Heat Alert",
             f"Temperature is {temperature} °C. Extreme heat conditions detected.")
        )
    elif temperature >= 35:
        warnings.append(
            ("warning", "⚠️ High Temperature Warning",
             f"Temperature is {temperature} °C. Stay hydrated.")
        )

    if warnings:
        for level, title, message in warnings:
            css_class = (
                "risk-danger" if level == "danger"
                else "risk-warning"
            )

            st.markdown(
                f"""
                <div class="{css_class}">
                    <div style="font-size:20px;">{title}</div>
                    <div style="margin-top:7px;">{message}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write("")
    else:
        st.markdown("""
        <div class="risk-success">
            ✅ NO MAJOR WEATHER WARNING<br><br>
            Current weather conditions are below the configured
            warning thresholds. Continue to monitor official weather alerts.
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    st.subheader("📋 Warning Thresholds")

    threshold_df = pd.DataFrame({
        "Weather Parameter": [
            "Rainfall",
            "Wind Speed",
            "Temperature"
        ],
        "Warning Level": [
            "5 mm or above",
            "30 km/h or above",
            "35 °C or above"
        ],
        "Danger Level": [
            "20 mm or above",
            "50 km/h or above",
            "40 °C or above"
        ]
    })

    st.dataframe(
        threshold_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "These are illustrative application thresholds, not official "
        "government warning criteria. Follow local meteorological alerts."
    )


# =====================================================
# OTHER CITIES
# =====================================================
elif page == "Other Cities":

    st.subheader("🌍 Compare Weather in Other Cities")

    comparison_city = st.text_input(
        "Enter another city",
        placeholder="Example: Mumbai, Delhi, Chennai"
    )

    if st.button("Compare City Weather"):

        if comparison_city.strip():

            results = search_city(comparison_city.strip())

            if results:

                location = results[0]

                other_weather = get_weather(
                    location["latitude"],
                    location["longitude"]
                )

                if other_weather:

                    other = other_weather["current"]

                    st.markdown(
                        f"### 📍 {location['name']}, "
                        f"{location.get('country', '')}"
                    )

                    a, b, c, d = st.columns(4)

                    with a:
                        metric_card(
                            "🌡️ Temperature",
                            f"{other.get('temperature_2m', 0)} °C"
                        )

                    with b:
                        metric_card(
                            "💧 Humidity",
                            f"{other.get('relative_humidity_2m', 0)}%"
                        )

                    with c:
                        metric_card(
                            "🌧️ Rainfall",
                            f"{other.get('precipitation', 0)} mm"
                        )

                    with d:
                        metric_card(
                            "💨 Wind Speed",
                            f"{other.get('wind_speed_10m', 0)} km/h"
                        )

                else:
                    st.error("Unable to retrieve weather data.")

            else:
                st.error("City not found. Please try again.")


# =====================================================
# FOOTER
# =====================================================
st.markdown("---")

st.markdown("""
<div style="
    text-align:center;
    color:#315b7d;
    padding:15px;
    font-size:13px;
">
    🌦️ <b style="color:#064780;">SkyWeather AI</b><br>
    AI-Based Local Weather Change Prediction and Early Warning System<br>
    Developed for Academic Project
</div>
""", unsafe_allow_html=True)

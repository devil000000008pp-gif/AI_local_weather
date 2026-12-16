
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

# ==================================================
# PAGE SETTINGS
# ==================================================
st.set_page_config(
    page_title="AI Global Weather System",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# DESIGN
# ==================================================
st.markdown("""
<style>
.stApp {
    background: #F3F5FF;
}
[data-testid="stSidebar"] {
    background: #FFFFFF;
}
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
h1, h2, h3 {
    color: #17245C;
}
.metric-card {
    background: white;
    padding: 19px;
    border-radius: 17px;
    border: 1px solid #E9ECFA;
    box-shadow: 0 4px 16px rgba(50,60,120,0.06);
    min-height: 112px;
}
.metric-label {
    color: #7E86A1;
    font-size: 13px;
}
.metric-value {
    color: #19265E;
    font-size: 27px;
    font-weight: 800;
    margin-top: 8px;
}
.weather-card {
    background: white;
    padding: 18px;
    border-radius: 18px;
    border: 1px solid #E9ECFA;
    margin-bottom: 12px;
}
.hero {
    background: linear-gradient(120deg,#D8DBFF,#E9F4FF);
    border-radius: 22px;
    padding: 25px;
    color: #17245C;
}
.small-muted {
    color: #78819C;
    font-size: 13px;
}
div.stButton > button {
    background: #625DF5;
    color: white;
    border: none;
    border-radius: 11px;
    min-height: 42px;
}
div.stButton > button:hover {
    background: #4842D5;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# API SETTINGS
# ==================================================
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


# ==================================================
# API FUNCTIONS
# ==================================================
@st.cache_data(ttl=3600, show_spinner=False)
def search_worldwide_locations(city):

    response = requests.get(
        GEO_URL,
        params={
            "name": city,
            "count": 100,
            "language": "en",
            "format": "json"
        },
        timeout=25
    )

    response.raise_for_status()

    return response.json().get("results", [])


@st.cache_data(ttl=600, show_spinner=False)
def get_weather(latitude, longitude):

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "precipitation",
            "wind_speed_10m",
            "weather_code",
            "surface_pressure",
            "cloud_cover"
        ],
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "precipitation_probability",
            "wind_speed_10m"
        ],
        "daily": [
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
            "sunrise",
            "sunset",
            "uv_index_max"
        ],
        "timezone": "auto",
        "forecast_days": 7
    }

    response = requests.get(
        FORECAST_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=86400, show_spinner=False)
def get_yearly_data(latitude, longitude, year):

    today = date.today()

    start = f"{year}-01-01"

    if year == today.year:
        end = (today - timedelta(days=1)).isoformat()
    else:
        end = f"{year}-12-31"

    if end < start:
        return pd.DataFrame()

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start,
        "end_date": end,
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m"
        ],
        "timezone": "auto"
    }

    response = requests.get(
        ARCHIVE_URL,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    hourly = response.json()["hourly"]

    df = pd.DataFrame(hourly)
    df["time"] = pd.to_datetime(df["time"])

    return df


# ==================================================
# WEATHER DESCRIPTION
# ==================================================
def weather_description(code):

    if code == 0:
        return "☀️ Clear Sky"
    elif code in [1, 2]:
        return "🌤️ Partly Cloudy"
    elif code == 3:
        return "☁️ Cloudy"
    elif code in [45, 48]:
        return "🌫️ Fog"
    elif code in [51, 53, 55]:
        return "🌦️ Drizzle"
    elif code in [61, 63, 65, 80, 81, 82]:
        return "🌧️ Rain"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "❄️ Snow"
    elif code in [95, 96, 99]:
        return "⛈️ Thunderstorm"

    return "🌥️ Variable Weather"


def metric_card(label, value, icon):

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{icon} {label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def location_label(item):

    return ", ".join(
        str(item.get(k))
        for k in ["name", "admin1", "country"]
        if item.get(k)
    )


# ==================================================
# SIDEBAR
# ==================================================
with st.sidebar:

    st.markdown("# ⚡ SkyWeather AI")
    st.caption("Global Weather Monitoring")

    st.markdown("---")

    page = st.radio(
        "MAIN MENU",
        [
            "🏠 Dashboard",
            "📅 Yearly Analysis",
            "🤖 AI Prediction",
            "⚠️ Early Warning",
            "🌍 Other Cities"
        ]
    )

    st.markdown("---")
    st.caption("Worldwide location support")
    st.caption("Powered by Open-Meteo")


# ==================================================
# HEADER
# ==================================================
st.markdown("# 🌦️ AI Global Weather Dashboard")
st.markdown(
    '<p class="small-muted">Local weather monitoring, worldwide forecasting and climate analysis</p>',
    unsafe_allow_html=True
)

# ==================================================
# WORLDWIDE LOCATION SEARCH
# ==================================================
st.markdown("### 🌍 Search Any Location")

with st.form("world_search"):

    c1, c2, c3 = st.columns([2, 1, 1])

    city_input = c1.text_input(
        "City",
        placeholder="Enter any city in the world"
    )

    country_input = c2.text_input(
        "Country (optional)",
        placeholder="India, Japan, USA..."
    )

    state_input = c3.text_input(
        "State / Region (optional)",
        placeholder="Karnataka, Tokyo..."
    )

    search_button = st.form_submit_button(
        "🔍 Search Location",
        use_container_width=True
    )

if search_button:

    if not city_input.strip():
        st.warning("Please enter a city name.")
    else:
        try:
            with st.spinner("Searching worldwide locations..."):

                results = search_worldwide_locations(
                    city_input.strip()
                )

                if country_input.strip():
                    matches = [
                        x for x in results
                        if x.get("country", "").lower()
                        == country_input.strip().lower()
                    ]
                    if matches:
                        results = matches

                if state_input.strip():
                    matches = [
                        x for x in results
                        if x.get("admin1", "").lower()
                        == state_input.strip().lower()
                    ]
                    if matches:
                        results = matches

                st.session_state.location_results = results

        except Exception as e:
            st.error(f"Location search failed: {e}")


if "location_results" not in st.session_state:
    st.session_state.location_results = []

if st.session_state.location_results:

    choices = st.session_state.location_results

    selected_label = st.selectbox(
        "Select the correct location",
        options=[location_label(x) for x in choices]
    )

    selected_index = [
        location_label(x) for x in choices
    ].index(selected_label)

    if st.button("🌍 Load Selected Location"):

        st.session_state.selected_location = choices[selected_index]
        st.session_state.weather = None


# ==================================================
# LOAD WEATHER FOR SELECTED LOCATION
# ==================================================
if "selected_location" not in st.session_state:

    st.info("Search for any city worldwide to view its weather.")
    st.stop()

location = st.session_state.selected_location

try:

    if st.session_state.get("weather") is None:

        with st.spinner("Loading weather information..."):

            st.session_state.weather = get_weather(
                location["latitude"],
                location["longitude"]
            )

    weather = st.session_state.weather

except Exception as e:

    st.error(f"Weather service error: {e}")
    st.stop()


current = weather["current"]
hourly = weather["hourly"]
daily = weather["daily"]

place = location_label(location)

st.markdown(
    f"### 📍 {place}"
)

st.caption(
    f"Local time: {current['time']} | "
    f"Timezone: {weather.get('timezone', 'Local')}"
)


# ==================================================
# DASHBOARD PAGE
# ==================================================
if page == "🏠 Dashboard":

    left, right = st.columns([2, 1])

    with left:

        st.markdown(f"""
        <div class="hero">
            <h1 style="font-size:48px;margin:0;color:#17245C;">
                {current['temperature_2m']}°C
            </h1>
            <h3>{weather_description(current['weather_code'])}</h3>
            <p>Feels like {current['apparent_temperature']}°C</p>
            <p>{place}</p>
        </div>
        """, unsafe_allow_html=True)

    with right:

        st.markdown("""
        <div class="weather-card">
            <h3>🌅 Sun Information</h3>
        """, unsafe_allow_html=True)

        st.write("Sunrise:", daily["sunrise"][0].split("T")[1])
        st.write("Sunset:", daily["sunset"][0].split("T")[1])
        st.write("UV Index:", daily["uv_index_max"][0])

        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("## 📊 Today's Highlights")

    cards = [
        ("Temperature", f"{current['temperature_2m']} °C", "🌡️"),
        ("Feels Like", f"{current['apparent_temperature']} °C", "🌡️"),
        ("Humidity", f"{current['relative_humidity_2m']}%", "💧"),
        ("Rainfall", f"{current['precipitation']} mm", "🌧️"),
        ("Wind Speed", f"{current['wind_speed_10m']} km/h", "💨"),
        ("Cloud Cover", f"{current['cloud_cover']}%", "☁️"),
        ("Pressure", f"{current['surface_pressure']} hPa", "🔵"),
        ("UV Index", f"{daily['uv_index_max'][0]}", "☀️")
    ]

    for start in range(0, len(cards), 4):

        cols = st.columns(4)

        for col, item in zip(cols, cards[start:start+4]):

            with col:
                metric_card(item[0], item[1], item[2])

    # Seven-day forecast
    st.markdown("## 📅 7-Day Weather Forecast")

    cols = st.columns(7)

    for i, col in enumerate(cols):

        with col:

            day = pd.to_datetime(daily["time"][i])

            st.markdown(f"""
            <div class="weather-card" style="text-align:center;">
                <b>{day.strftime('%a')}</b>
                <h2>{daily['temperature_2m_max'][i]}°</h2>
                <p>{weather_description(daily['weather_code'][i])}</p>
                <p>Low: {daily['temperature_2m_min'][i]}°</p>
                <p>🌧️ {daily['precipitation_sum'][i]} mm</p>
            </div>
            """, unsafe_allow_html=True)

    # Hourly forecast
    st.markdown("## 📈 Hourly Temperature")

    hourly_df = pd.DataFrame({
        "Time": pd.to_datetime(hourly["time"]),
        "Temperature": hourly["temperature_2m"],
        "Humidity": hourly["relative_humidity_2m"],
        "Rainfall": hourly["precipitation"]
    })

    today = date.today()

    hourly_df = hourly_df[
        hourly_df["Time"].dt.date == today
    ]

    if not hourly_df.empty:

        fig = px.line(
            hourly_df,
            x="Time",
            y="Temperature",
            markers=True,
            title="Temperature Throughout Today"
        )

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            font_color="#17245C"
        )

        st.plotly_chart(fig, use_container_width=True)

    # Rain probability
    st.markdown("## 🌧️ Rain Probability")

    rain_df = pd.DataFrame({
        "Time": pd.to_datetime(hourly["time"]),
        "Probability": hourly["precipitation_probability"]
    })

    rain_df = rain_df[
        rain_df["Time"].dt.date == today
    ]

    if not rain_df.empty:
        st.area_chart(
            rain_df.set_index("Time")["Probability"]
        )


# ==================================================
# YEARLY ANALYSIS
# ==================================================
elif page == "📅 Yearly Analysis":

    st.header("📅 Historical Yearly Weather Analysis")

    year = st.selectbox(
        "Select Year",
        list(range(date.today().year, 1939, -1))
    )

    try:

        with st.spinner("Loading historical weather records..."):

            df = get_yearly_data(
                location["latitude"],
                location["longitude"],
                year
            )

        if df.empty:

            st.warning("No historical records available.")

        else:

            df["time"] = pd.to_datetime(df["time"])

            st.markdown(f"### {year} - {place}")

            a, b, c, d = st.columns(4)

            a.metric(
                "Average Temperature",
                f"{df['temperature_2m'].mean():.1f} °C"
            )

            b.metric(
                "Highest Temperature",
                f"{df['temperature_2m'].max():.1f} °C"
            )

            c.metric(
                "Total Rainfall",
                f"{df['precipitation'].sum():.1f} mm"
            )

            d.metric(
                "Average Humidity",
                f"{df['relative_humidity_2m'].mean():.1f}%"
            )

            df["Month"] = df["time"].dt.month

            monthly = df.groupby("Month").agg({
                "temperature_2m": "mean",
                "precipitation": "sum",
                "relative_humidity_2m": "mean",
                "wind_speed_10m": "mean"
            })

            monthly.index = [
                pd.Timestamp(2000, int(m), 1).strftime("%B")
                for m in monthly.index
            ]

            st.markdown("### 🌡️ Monthly Average Temperature")

            st.line_chart(monthly["temperature_2m"])

            st.markdown("### 🌧️ Monthly Rainfall")

            st.bar_chart(monthly["precipitation"])

            st.markdown("### 💧 Monthly Humidity")

            st.line_chart(monthly["relative_humidity_2m"])

            st.markdown("### 💨 Monthly Wind Speed")

            st.bar_chart(monthly["wind_speed_10m"])

            st.download_button(
                "⬇️ Download Historical Data",
                df.to_csv(index=False),
                file_name=f"weather_{year}.csv",
                mime="text/csv"
            )

    except Exception as e:

        st.error(f"Historical data could not load: {e}")


# ==================================================
# AI PREDICTION
# ==================================================
elif page == "🤖 AI Prediction":

    st.header("🤖 AI-Based Weather Prediction")

    st.info(
        "Connect your trained Random Forest, Decision Tree "
        "or other machine-learning model here."
    )

    a, b, c = st.columns(3)

    a.metric("Current Temperature", f"{current['temperature_2m']} °C")
    b.metric("Current Humidity", f"{current['relative_humidity_2m']}%")
    c.metric("Wind Speed", f"{current['wind_speed_10m']} km/h")

    st.markdown("### Machine Learning Models")

    st.write("1. Linear Regression")
    st.write("2. Decision Tree")
    st.write("3. Random Forest")

    st.warning(
        "These model names are not evidence that predictions "
        "are running. Connect the trained model files to display "
        "real ML predictions."
    )


# ==================================================
# EARLY WARNING
# ==================================================
elif page == "⚠️ Early Warning":

    st.header("⚠️ Weather Early Warning System")

    st.write(f"Location: {place}")

    rain = current["precipitation"]
    wind = current["wind_speed_10m"]
    temp = current["temperature_2m"]

    st.markdown("### Weather Risk Monitoring")

    if rain >= 10:
        st.error("🌧️ High rainfall threshold reached.")
    elif rain >= 2.5:
        st.warning("🌦️ Rainfall detected.")
    else:
        st.success("No high rainfall threshold reached.")

    if wind >= 50:
        st.error("💨 High wind speed threshold reached.")
    elif wind >= 30:
        st.warning("💨 Strong wind conditions.")
    else:
        st.success("Wind speed is below the configured warning threshold.")

    if temp >= 40:
        st.error("🔥 High temperature threshold reached.")
    elif temp >= 35:
        st.warning("🌡️ High temperature conditions.")
    else:
        st.success("Temperature is below the configured warning threshold.")

    st.caption(
        "These are example project thresholds, not official government "
        "weather alerts. Configure them using validated local criteria."
    )


# ==================================================
# OTHER WORLD CITIES
# ==================================================
elif page == "🌍 Other Cities":

    st.header("🌍 Weather Around the World")

    city_names = [
        "London",
        "Tokyo",
        "Dubai",
        "New York",
        "Paris",
        "Sydney",
        "Singapore",
        "Toronto"
    ]

    for start in range(0, len(city_names), 2):

        cols = st.columns(2)

        for col, city_name in zip(
            cols,
            city_names[start:start+2]
        ):

            with col:

                try:

                    results = search_worldwide_locations(city_name)

                    if not results:
                        continue

                    # Choose a well-known city result
                    city = results[0]

                    data = get_weather(
                        city["latitude"],
                        city["longitude"]
                    )

                    values = data["current"]

                    st.markdown(f"""
                    <div class="weather-card">
                        <h3>📍 {city['name']}, {city.get('country','')}</h3>
                        <h1>{values['temperature_2m']}°C</h1>
                        <p>{weather_description(values['weather_code'])}</p>
                        <p>💧 Humidity: {values['relative_humidity_2m']}%</p>
                        <p>💨 Wind: {values['wind_speed_10m']} km/h</p>
                    </div>
                    """, unsafe_allow_html=True)

                except Exception:
                    st.warning(f"Could not load {city_name}.")


# ==================================================
# FOOTER
# ==================================================
st.markdown("---")
st.caption(
    "AI-Based Local Weather Change Prediction and Early Warning System | "
    "Weather data provided by Open-Meteo"
)

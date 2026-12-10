
def generate_alerts(
    temperature,
    rainfall,
    wind_speed
):
    alerts = []

    # Temperature warning
    if temperature >= 40:
        alerts.append({
            "type": "Extreme Heat",
            "level": "HIGH",
            "message": "Extreme temperature detected. Stay hydrated."
        })

    elif temperature >= 35:
        alerts.append({
            "type": "High Temperature",
            "level": "MODERATE",
            "message": "High temperature expected. Avoid prolonged sun exposure."
        })

    # Rainfall warning
    if rainfall >= 20:
        alerts.append({
            "type": "Heavy Rainfall",
            "level": "HIGH",
            "message": "Heavy rainfall expected. Be alert for waterlogging."
        })

    elif rainfall >= 10:
        alerts.append({
            "type": "Moderate Rainfall",
            "level": "MODERATE",
            "message": "Rainfall expected. Carry an umbrella."
        })

    # Wind warning
    if wind_speed >= 60:
        alerts.append({
            "type": "Strong Wind",
            "level": "HIGH",
            "message": "Very strong winds expected. Stay away from unsafe structures."
        })

    elif wind_speed >= 40:
        alerts.append({
            "type": "Wind Warning",
            "level": "MODERATE",
            "message": "Strong winds expected. Take precautions."
        })

    if not alerts:
        alerts.append({
            "type": "Normal Weather",
            "level": "LOW",
            "message": "No warning thresholds crossed."
        })

    return alerts


def get_risk_level(alerts):

    if any(a["level"] == "HIGH" for a in alerts):
        return "HIGH"

    if any(a["level"] == "MODERATE" for a in alerts):
        return "MODERATE"

    return "LOW"

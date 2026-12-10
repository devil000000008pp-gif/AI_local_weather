
import pandas as pd
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score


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


def prepare_data(weather_data):

    df = weather_data[FEATURES].copy()

    for column in FEATURES:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    X = df.iloc[:-1].copy()

    y = df[TARGETS].shift(-1).iloc[:-1].copy()

    dataset = pd.concat(
        [X, y.add_prefix("target_")],
        axis=1
    ).dropna()

    X = dataset[FEATURES]

    y = dataset[
        ["target_" + col for col in TARGETS]
    ]

    return X, y


def train_model(weather_data):

    X, y = prepare_data(weather_data)

    if len(X) < 100:
        raise ValueError(
            "Not enough historical data to train model."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        shuffle=False
    )

    model = RandomForestRegressor(
        n_estimators=120,
        max_depth=12,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    evaluation = {
        "MAE": mean_absolute_error(
            y_test, predictions
        ),
        "R2 Score": r2_score(
            y_test, predictions,
            multioutput="uniform_average"
        )
    }

    model.fit(X, y)

    return model, evaluation


def predict_weather(model, current_weather):

    input_data = pd.DataFrame(
        [current_weather]
    )[FEATURES]

    if input_data.isna().any().any():
        raise ValueError(
            "Weather input contains missing values."
        )

    prediction = model.predict(input_data)[0]

    return {
        "temperature": round(float(prediction[0]), 2),
        "rainfall": round(max(0, float(prediction[1])), 2),
        "wind_speed": round(max(0, float(prediction[2])), 2)
    }


@st.cache_data(ttl=1800)
def geocode(place, district, state):

    place_key = clean(place)
    district_key = clean(district)
    state_key = clean(state)

    # Accept common district spellings
    tumkur_names = ["tumkur", "tumakuru"]

    # SPECIAL VERIFIED LOCATION: GUBBI
    if (
        place_key == "gubbi"
        and district_key in tumkur_names
        and "karnataka" in state_key
    ):

        return {
            "name": "Gubbi",
            "admin1": "Karnataka",
            "admin2": "Tumakuru",
            "country": "India",
            "country_code": "IN",
            "latitude": 13.3109779,
            "longitude": 76.9391284
        }

    # NORMAL LOCATION SEARCH FOR OTHER PLACES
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
        timeout=(15, 60)
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    matches = []

    for item in results:

        if clean(item.get("name")) != place_key:
            continue

        if clean(item.get("country_code")) != "in":
            continue

        if clean(item.get("admin1")) != state_key:
            continue

        matches.append(item)

    district_matches = [
        item for item in matches
        if clean(item.get("admin2")) == district_key
        or clean(item.get("admin3")) == district_key
    ]

    if len(district_matches) == 1:
        return district_matches[0]

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        raise ValueError(
            "Multiple locations found. Enter a more specific location."
        )

    raise ValueError(
        f"{place} not found in {district}, {state}, India."
    )

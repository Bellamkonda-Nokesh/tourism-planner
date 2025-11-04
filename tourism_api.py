import pandas as pd
from fastapi import FastAPI, Request
from sentence_transformers import SentenceTransformer, util
import numpy as np

app = FastAPI()
model = SentenceTransformer("all-MiniLM-L6-v2")

def load_data():
    places = pd.read_csv("data/places_bangalore.csv")
    reviews = pd.read_csv("data/reviews_bangalore.csv")
    return places, reviews

def get_sentiment(place_id, reviews):
    place_reviews = reviews[reviews["place_id"] == place_id]
    if len(place_reviews) == 0:
        return "No reviews"
    mean_rating = place_reviews["rating"].mean()
    if mean_rating >= 4.5:
        return "🌟 Excellent"
    elif mean_rating >= 3.5:
        return "😊 Good"
    elif mean_rating >= 2.5:
        return "😐 Average"
    else:
        return "😞 Poor"

def recommend_places(prefs, places: pd.DataFrame, reviews: pd.DataFrame):
    # Filter by budget and open hours.
    filtered = places[places["price"] <= prefs["budget"]].copy()
    interests = prefs["interests"].lower()
    user_vec = model.encode(interests)
    # Compute semantic similarity with place themes.
    filtered["score"] = filtered["themes"].apply(
        lambda themes: float(util.cos_sim(model.encode(themes.lower()), user_vec)[0][0]) if pd.notnull(themes) else 0
    )
    # Keep only places with decent match
    filtered = filtered[filtered["score"] > 0.22]  # threshold gives good matches only
    # If nothing found, fallback to top-rated places.
    if filtered.empty:
        filtered = places.sort_values("rating", ascending=False)
    else:
        filtered = filtered.sort_values("score", ascending=False)
    n_days = prefs["duration_days"]
    per_day = max(1, len(filtered) // n_days)
    itinerary = {}
    for i in range(n_days):
        day_places = filtered.iloc[i * per_day : (i + 1) * per_day].copy()
        day_places["sentiment"] = day_places["place_id"].apply(lambda pid: get_sentiment(pid, reviews))
        itinerary[f"Day {i+1}"] = day_places.fillna("").to_dict(orient="records")
    return itinerary

@app.post("/plan")
async def plan_trip(request: Request):
    body = await request.json()
    prefs = body["preferences"]
    places, reviews = load_data()
    itinerary = recommend_places(prefs, places, reviews)
    return {"itinerary": itinerary}
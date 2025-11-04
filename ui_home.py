import streamlit as st
import requests
from streamlit_folium import folium_static
import folium

# CSS for better cards/colors
st.markdown("""
    <style>
        .stApp { background-color: #151a21; }
        .place-card {
            background: linear-gradient(120deg, #141c29 80%, #222 100%);
            border-radius: 16px;
            box-shadow: 0 4px 24px rgba(31,38,135,0.35);
            margin-bottom: 24px;
            min-height: 110px;
            padding: 1.2rem 1.1rem 1rem 1.1rem;
            border: 1.2px solid #23324d;
        }
        .place-title { color: #29b6f6; font-weight:700; font-size:1.23em; }
        .sentiment { font-size:1.07em; font-weight:600; color:#ffd600; }
        .themes { color: #65dda2; font-size:1em;}
        .location { color:#c7a4ff; }
        .details { color: #fff; font-size:0.96em;}
        .small-link { color:#ffb300; font-size:0.96em;}
        .day-header { color: #29b6f6; font-weight:700; font-size: 1.4em; margin-top:1.1em; margin-bottom:0.4em;}
        @media (max-width:900px){
            .place-card { min-width:90vw; }
        }
    </style>
    """, unsafe_allow_html=True)

st.markdown("<h1 style='color:#00e1ff;'>🌟 AI Bangalore Tourism Planner</h1>", unsafe_allow_html=True)

with st.form("user_form"):
    interests = st.text_input("Your interests (e.g. art, nature, temples, food):", "")
    duration = st.slider("How many days?", 1, 7, 3)
    budget = st.number_input("Budget per place (INR):", 0, 5000, 1000)
    submit_btn = st.form_submit_button("Generate Plan")

def place_card(place):
    # Card layout **without image section**
    return f"""
    <div class="place-card">
        <div>
            <a class="place-title" href="{place.get('google_maps_link','#')}" target="_blank">{place['name']}</a><br>
            <span class="sentiment">{place.get('sentiment','')}</span>
            <span class="themes">Themes: {place.get('themes','')}</span><br>
            <span class="location">Location: {place.get('location','')}</span><br>
            <span class="details">
              <b>Rating:</b> {place.get('rating','-')}
              <b>🕒 Open:</b> {place.get('opening_hours','-')}
              <b>💰 Entry Fee:</b> ₹{place.get('price','-')}
            </span>
            <br>
            <a class="small-link" href="{place.get('website','#')}" target="_blank">Official Website</a>
        </div>
    </div>
    """

if submit_btn:
    prefs = {"interests": interests, "duration_days": int(duration), "budget": float(budget)}
    response = requests.post("http://localhost:8000/plan", json={"preferences": prefs})
    if response.status_code == 200:
        iti = response.json()["itinerary"]
        st.success("Here's your personalized, visualized plan!")
        map_coords = []
        m = folium.Map(location=[12.9716,77.5946], zoom_start=12)
        for day, places in iti.items():
            st.markdown(f'<div class="day-header">Day {day.split()[-1]}</div>', unsafe_allow_html=True)
            num_cols = min(len(places), 4)
            cols = st.columns(num_cols)
            for idx, place in enumerate(places):
                with cols[idx % num_cols]:
                    st.markdown(place_card(place), unsafe_allow_html=True)
                    # Map
                    lat, lon = place.get("latitude"), place.get("longitude")
                    try:
                        lat, lon = float(lat), float(lon)
                        map_coords.append((lat, lon))
                        folium.Marker([lat,lon],popup=place['name']).add_to(m)
                    except Exception: pass
            st.markdown("")  # space after day

        if map_coords:
            folium.PolyLine(map_coords, color="purple", weight=2.6).add_to(m)
            st.markdown("<h4 style='color:#81d4fa;'>🗺️ Your Itinerary Route Map</h4>", unsafe_allow_html=True)
            folium_static(m)
    else:
        st.error("Backend error. Is FastAPI running?")
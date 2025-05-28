# app/main.py
import os
from flask import Flask, render_template, jsonify, request
from apscheduler.schedulers.background import BackgroundScheduler
import folium # For map generation
import json

# Add project root to Python path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import (
    FLASK_SECRET_KEY, EARTHQUAKE_DATA_FILE, MIN_MAGNITUDE_DISPLAY,
    INFRASTRUCTURE_CONFIG_PATH
)
from app.data_fetcher import (
    update_earthquake_data_job, load_earthquake_data,
    fetch_earthquake_data, process_earthquakes, save_earthquake_data
)
from ai_analysis.tsunami_risk_assessor import get_tsunami_risk
from qc_optimizer.quantum_priority_scheduler import get_prioritized_sites_for_event

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY

# --- Background Scheduler for Data Fetching ---
scheduler = BackgroundScheduler(daemon=True)
scheduler.add_job(update_earthquake_data_job, 'interval', minutes=15) # Fetch every 15 mins
scheduler.start()

# --- Initial Data Load ---
if not os.path.exists(EARTHQUAKE_DATA_FILE):
    print("Initial data file not found. Fetching...")
    initial_raw_data = fetch_earthquake_data()
    if initial_raw_data:
        initial_processed_data = process_earthquakes(initial_raw_data)
        save_earthquake_data(initial_processed_data)
    else:
        print("Failed to fetch initial data. The app might show empty data.")


@app.route('/')
def index():
    earthquakes = load_earthquake_data()
    # Filter by magnitude client-side or provide filter options
    # For now, pass all loaded data that meets MIN_MAGNITUDE_DISPLAY (done in process_earthquakes)

    # Create a base map
    # Try to center on a region with recent activity or a default
    map_center = [20, 0] # Default global center
    if earthquakes:
        # Center on the latest significant earthquake, if available
        latest_event = earthquakes[0] # Assuming sorted by time
        map_center = [latest_event.get('latitude', 20), latest_event.get('longitude', 0)]

    folium_map = folium.Map(location=map_center, zoom_start=2, tiles="CartoDB positron")

    # Add earthquake markers to the map
    for eq in earthquakes:
        if eq.get('latitude') is not None and eq.get('longitude') is not None:
            popup_html = f"""
                <strong>{eq.get('place', 'N/A')}</strong><br>
                Magnitude: {eq.get('magnitude', 'N/A')}<br>
                Depth: {eq.get('depth_km', 'N/A')} km<br>
                Time: {eq.get('time_utc', 'N/A')}<br>
                <a href="/event/{eq.get('id', '')}" target="_blank">Details & Risk Analysis</a>
            """
            folium.CircleMarker(
                location=[eq['latitude'], eq['longitude']],
                radius=max(1, eq.get('magnitude', 1) * 1.5), # Scale radius by magnitude
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"M{eq.get('magnitude', '')}: {eq.get('place', '')}",
                color='red' if eq.get('magnitude', 0) >= 6.0 else 'orange',
                fill=True,
                fill_color='red' if eq.get('magnitude', 0) >= 6.0 else 'orange',
                fill_opacity=0.6,
                stroke=False
            ).add_to(folium_map)
            
    map_html = folium_map._repr_html_()

    return render_template('index.html', earthquakes=earthquakes, map_html=map_html, min_magnitude=MIN_MAGNITUDE_DISPLAY)


@app.route('/event/<event_id>')
def event_details(event_id):
    all_events = load_earthquake_data()
    event = next((eq for eq in all_events if eq.get('id') == event_id), None)

    if not event:
        return "Event not found", 404

    # Perform AI Tsunami Risk Assessment
    event_with_ai_risk = get_tsunami_risk(event.copy()) # Use a copy

    qc_prioritization_results = None
    infrastructure_map_html = None
    
    # Trigger QC prioritization if risk is high (and other conditions, e.g. proximity to coast)
    # This logic needs to be more refined based on the 'likely_offshore_for_tsunami' flag
    # and potentially checking if the event is near the configured infrastructure region.
    risk_assessment = event_with_ai_risk.get('tsunami_risk_assessment', '').lower()
    is_high_risk_for_qc = "high risk" in risk_assessment or "moderate risk" in risk_assessment # Example condition

    if is_high_risk_for_qc and event_with_ai_risk.get('likely_offshore_for_tsunami', False):
        print(f"High/Moderate tsunami risk identified for event {event_id}. Running QC prioritization...")
        qc_prioritization_results = get_prioritized_sites_for_event(event_with_ai_risk)
        
        # Create a map for infrastructure prioritization
        infra_config = {}
        if os.path.exists(INFRASTRUCTURE_CONFIG_PATH):
            with open(INFRASTRUCTURE_CONFIG_PATH, 'r') as f:
                infra_config = json.load(f)
        
        # Center map on the infrastructure region or the event
        map_center_qc = [
            event_with_ai_risk.get('latitude', infra_config.get("center_lat", 34.05)),
            event_with_ai_risk.get('longitude', infra_config.get("center_lon", -118.24))
        ]
        qc_map = folium.Map(location=map_center_qc, zoom_start=9, tiles="CartoDB dark_matter")

        # Add earthquake marker
        folium.Marker(
            [event_with_ai_risk['latitude'], event_with_ai_risk['longitude']],
            popup=f"Epicenter: {event_with_ai_risk.get('place')}",
            tooltip="Earthquake Epicenter",
            icon=folium.Icon(color='red', icon='bolt', prefix='fa')
        ).add_to(qc_map)

        # Add markers for all configured infrastructure (for context)
        all_infra = infra_config.get("infrastructure", [])
        for site in all_infra:
            folium.CircleMarker(
                location=[site['lat'], site['lon']],
                radius=5,
                popup=f"{site['name']} ({site['type']})",
                tooltip=site['name'],
                color='gray', fill=True, fill_color='gray', fill_opacity=0.7
            ).add_to(qc_map)

        # Highlight prioritized sites from QC
        if qc_prioritization_results and qc_prioritization_results.get("prioritized_sites"):
            for site in qc_prioritization_results["prioritized_sites"]:
                 folium.CircleMarker(
                    location=[site['latitude'], site['longitude']],
                    radius=8,
                    popup=f"PRIORITIZED: {site['name']} ({site['type']})",
                    tooltip=f"PRIORITIZED: {site['name']}",
                    color='cyan', fill=True, fill_color='cyan', fill_opacity=0.9,
                    icon=folium.Icon(color='blue', icon='star') # Icon not directly supported by CircleMarker, needs regular Marker for custom icon
                ).add_to(qc_map)
                # Add a regular marker for icon if needed
                folium.Marker(
                    [site['latitude'], site['longitude']],
                    tooltip=f"PRIORITIZED: {site['name']}",
                    icon=folium.Icon(color='blue', icon='ambulance', prefix='fa') # Example icon
                ).add_to(qc_map)


        infrastructure_map_html = qc_map._repr_html_()

    return render_template('event_details.html', 
                           event=event_with_ai_risk, 
                           qc_results=qc_prioritization_results,
                           infrastructure_map_html=infrastructure_map_html)

# --- API Endpoints (Optional) ---
@app.route('/api/earthquakes', methods=['GET'])
def get_earthquakes_api():
    limit = request.args.get('limit', default=20, type=int)
    min_mag = request.args.get('min_mag', default=MIN_MAGNITUDE_DISPLAY, type=float)
    
    events = load_earthquake_data()
    filtered_events = [e for e in events if e.get('magnitude', 0) >= min_mag]
    return jsonify(filtered_events[:limit])

@app.route('/api/event/<event_id>/tsunami_risk', methods=['GET'])
def get_event_tsunami_risk_api(event_id):
    all_events = load_earthquake_data()
    event = next((eq for eq in all_events if eq.get('id') == event_id), None)
    if not event:
        return jsonify({"error": "Event not found"}), 404
    
    event_with_ai_risk = get_tsunami_risk(event.copy())
    return jsonify(event_with_ai_risk)


if __name__ == '__main__':
    # Ensure data dir exists for initial load if app/data_fetcher.py made it.
    if not os.path.exists(os.path.join(os.path.dirname(__file__), '..', 'data')):
         os.makedirs(os.path.join(os.path.dirname(__file__), '..', 'data'))
    app.run(debug=True, use_reloader=False) # use_reloader=False because of APScheduler
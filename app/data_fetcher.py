# app/data_fetcher.py
import requests
import json
import os
import pandas as pd
from datetime import datetime

# Add project root to Python path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import EARTHQUAKE_DATA_FILE, DEFAULT_USGS_API_URL, MIN_MAGNITUDE_DISPLAY

def fetch_earthquake_data(api_url=DEFAULT_USGS_API_URL):
    """Fetches earthquake data from the specified USGS API URL."""
    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()  # Raises an HTTPError for bad responses (4XX or 5XX)
        data = response.json()
        print(f"Successfully fetched data from {api_url}. Found {len(data.get('features', []))} events.")
        return data
    except requests.exceptions.RequestException as e:
        print(f"Error fetching earthquake data: {e}")
        return None

def process_earthquakes(raw_data):
    """Processes raw GeoJSON data into a more usable list of dictionaries."""
    processed_events = []
    if not raw_data or 'features' not in raw_data:
        return processed_events

    for feature in raw_data['features']:
        props = feature.get('properties', {})
        geom = feature.get('geometry', {})
        
        # Filter by minimum magnitude if needed (though API often allows this)
        if props.get('mag') is None or props.get('mag') < MIN_MAGNITUDE_DISPLAY:
            continue

        event_time = pd.to_datetime(props.get('time'), unit='ms') if props.get('time') else None
        
        processed_events.append({
            'id': feature.get('id'),
            'magnitude': props.get('mag'),
            'place': props.get('place'),
            'time_utc': event_time.strftime('%Y-%m-%dT%H:%M:%SZ') if event_time else None,
            'updated_utc': pd.to_datetime(props.get('updated'), unit='ms').strftime('%Y-%m-%dT%H:%M:%SZ') if props.get('updated') else None,
            'latitude': geom.get('coordinates', [None,None,None])[1],
            'longitude': geom.get('coordinates', [None,None,None])[0],
            'depth_km': geom.get('coordinates', [None,None,None])[2],
            'tsunami_alert': props.get('tsunami'), # 0 or 1 from USGS, indicates if a tsunami information product was issued
            'significance': props.get('sig'),
            'type': props.get('type'), # e.g., 'earthquake'
            'url': props.get('url') # Link to USGS event page
        })
    # Sort by time, most recent first
    processed_events.sort(key=lambda x: x['time_utc'] or '', reverse=True)
    return processed_events


def save_earthquake_data(data, filepath=EARTHQUAKE_DATA_FILE):
    """Saves processed earthquake data to a JSON file."""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)
        print(f"Earthquake data saved to {filepath}")
    except IOError as e:
        print(f"Error saving earthquake data: {e}")

def load_earthquake_data(filepath=EARTHQUAKE_DATA_FILE):
    """Loads earthquake data from a JSON file."""
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        return data
    except (IOError, json.JSONDecodeError) as e:
        print(f"Error loading earthquake data: {e}")
        return []

def update_earthquake_data_job():
    """Job function to be scheduled for periodic updates."""
    print(f"[{datetime.now()}] Running scheduled job: Updating earthquake data...")
    raw_data = fetch_earthquake_data()
    if raw_data:
        processed_data = process_earthquakes(raw_data)
        # Optional: Merge with existing data or just overwrite
        # For simplicity, this overwrites with the latest fetch (e.g., 'all_hour' or 'significant_day')
        save_earthquake_data(processed_data)
    else:
        print("Scheduled job: No new data fetched or error occurred.")

if __name__ == "__main__":
    # For manual fetching or initial population
    print("Fetching initial earthquake data...")
    initial_data = fetch_earthquake_data(api_url=DEFAULT_USGS_API_URL) # Can specify a broader range for initial fill
    if initial_data:
        processed = process_earthquakes(initial_data)
        save_earthquake_data(processed)
    else:
        print("Could not fetch initial data.")
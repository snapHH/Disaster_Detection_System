# ai_analysis/earthquake_analyzer.py
import numpy as np

# Add project root to Python path
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import TSUNAMI_RISK_MAG_THRESHOLD_LOW, TSUNAMI_RISK_MAG_THRESHOLD_HIGH, TSUNAMI_RISK_MAX_DEPTH_KM

def is_offshore(latitude, longitude, threshold_distance_km=100):
    """
    Simplified check if an earthquake is offshore.
    This is very basic. A real check would use GIS data (coastlines).
    For now, assumes common landmass coordinate ranges are known or uses a proxy.
    Let's make it even simpler: if it's in a major ocean basin by name from 'place' string.
    Or, for a prototype, we can make it a simple lat/lon box for a known ocean area.
    This function will be a placeholder for a more robust GIS check.
    """
    # Highly simplified placeholder: if place description contains "Ocean" or "Sea"
    # This is not robust for actual use.
    # A better way: check against a land polygon shapefile.
    # Or, use a reverse geocoder API to see if it's on land or water (can be slow/rate-limited).
    # For now, we'll pass this responsibility to the tsunami risk model or assume an attribute.
    return True # Placeholder: Assume we need to check all for tsunami risk


def analyze_event_characteristics(event_data):
    """
    Analyzes basic event data and adds some derived features.
    'event_data' is a dictionary for a single earthquake.
    """
    # Example: Check if it's shallow and potentially tsunamigenic based on depth
    event_data['is_shallow'] = event_data.get('depth_km', 1000) < TSUNAMI_RISK_MAX_DEPTH_KM
    
    # Example: Determine if the magnitude is significant
    mag = event_data.get('magnitude', 0)
    if mag >= TSUNAMI_RISK_MAG_THRESHOLD_HIGH:
        event_data['magnitude_category'] = 'High'
    elif mag >= TSUNAMI_RISK_MAG_THRESHOLD_LOW:
        event_data['magnitude_category'] = 'Medium'
    else:
        event_data['magnitude_category'] = 'Low'

    # Placeholder for offshore check - this ideally needs GIS
    # For now, we'll let tsunami_risk_assessor handle this if it can,
    # or assume it's done elsewhere (e.g. by checking 'place' string for oceanic terms).
    # Let's add a crude check based on 'place' for demo.
    place_info = event_data.get('place', '').lower()
    ocean_keywords = ['ocean', 'sea', 'ridge', 'trench', 'rise', 'off the coast', 'region'] # 'region' is tricky but often used for oceanic seismic regions
    
    is_potentially_offshore = any(keyword in place_info for keyword in ocean_keywords)
    
    # More specific check (very rough for demo only):
    # e.g. if "km E of land_location" vs "Pacific Ocean"
    if not is_potentially_offshore and "km" in place_info and ("of " in place_info):
         # Could be near coast but not explicitly oceanic in 'place'
         # A robust solution requires a GIS point-in-polygon test against land masses.
         # For this demo, we'll assume if not clearly oceanic by keyword, it might be on/near land.
         event_data['likely_offshore_for_tsunami'] = False # Default to False unless strongly indicated
    else:
        event_data['likely_offshore_for_tsunami'] = is_potentially_offshore


    # More advanced: Fault mechanism, directivity (would require more data/analysis)
    # For this prototype, these basic derived features are sufficient.
    return event_data

if __name__ == '__main__':
    sample_event = {
        'id': 'test001', 'magnitude': 7.2, 'place': 'Southern Mid-Atlantic Ridge', 
        'time_utc': '2025-05-28T00:00:00Z', 'latitude': -20.5, 'longitude': -15.2, 
        'depth_km': 10.0, 'tsunami_alert': 1
    }
    analyzed_event = analyze_event_characteristics(sample_event.copy())
    print("Analyzed Sample Event:")
    for key, value in analyzed_event.items():
        print(f"  {key}: {value}")

    sample_event_land = {
        'id': 'test002', 'magnitude': 6.5, 'place': '10km N of Example City, CA', 
        'time_utc': '2025-05-28T01:00:00Z', 'latitude': 34.05, 'longitude': -118.24, 
        'depth_km': 15.0, 'tsunami_alert': 0
    }
    analyzed_event_land = analyze_event_characteristics(sample_event_land.copy())
    print("\nAnalyzed Sample Land Event:")
    for key, value in analyzed_event_land.items():
        print(f"  {key}: {value}")
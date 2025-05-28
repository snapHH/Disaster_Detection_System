# ai_analysis/tsunami_risk_assessor.py
import numpy as np
import joblib # For loading scikit-learn models
import os

# Add project root to Python path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import TSUNAMI_MODEL_PATH, TSUNAMI_RISK_MAG_THRESHOLD_LOW, TSUNAMI_RISK_MAX_DEPTH_KM
from ai_analysis.earthquake_analyzer import analyze_event_characteristics # Use the analyzer

# --- Model Loading (Example for a Scikit-learn model) ---
# This section would load a pre-trained model.
# For the prototype, we can start with a rule-based approach or a very simple model.
# If TSUNAMI_MODEL_PATH exists, try to load it. Otherwise, use rules.

model = None
if os.path.exists(TSUNAMI_MODEL_PATH):
    try:
        model = joblib.load(TSUNAMI_MODEL_PATH)
        print(f"Tsunami risk model loaded from {TSUNAMI_MODEL_PATH}")
    except Exception as e:
        print(f"Error loading tsunami model: {e}. Falling back to rule-based assessment.")
else:
    print(f"Tsunami model file not found at {TSUNAMI_MODEL_PATH}. Using rule-based assessment.")


def assess_tsunami_risk_rules(event_features):
    """
    Rule-based tsunami risk assessment.
    event_features should be the output of analyze_event_characteristics.
    """
    magnitude = event_features.get('magnitude', 0)
    depth = event_features.get('depth_km', 1000)
    is_shallow = event_features.get('is_shallow', False) # from analyzer
    likely_offshore = event_features.get('likely_offshore_for_tsunami', False) # from analyzer
    
    # Basic rules:
    # Tsunamis are generally caused by large, shallow, offshore earthquakes.
    if not likely_offshore:
        return "No Risk (Land Event or Not Clearly Offshore)"
    
    if not is_shallow: # depth > TSUNAMI_RISK_MAX_DEPTH_KM
        return "Low Risk (Deep Event)"

    if magnitude >= 7.5: # Using a slightly higher threshold for "High" in rules
        return "High Risk"
    elif magnitude >= TSUNAMI_RISK_MAG_THRESHOLD_LOW: # e.g. 6.5
        return "Moderate Risk"
    else:
        return "Low Risk (Magnitude Below Threshold)"

def assess_tsunami_risk_ml(event_features, trained_model):
    """
    ML-based tsunami risk assessment (if a model is loaded).
    This is a placeholder and needs to be adapted to your specific model's input features.
    """
    # Example: Assume your model takes magnitude, depth, and an offshore_flag (0 or 1)
    # You would need to prepare these features exactly as the model expects.
    try:
        # Prepare features for the model - THIS IS HIGHLY DEPENDENT ON YOUR TRAINED MODEL
        # For example:
        feature_vector = np.array([[
            event_features.get('magnitude', 0),
            event_features.get('depth_km', 100),
            1 if event_features.get('likely_offshore_for_tsunami', False) else 0
            # ... add other features your model was trained on
        ]])
        
        prediction = trained_model.predict(feature_vector) # Or predict_proba
        # Map prediction (e.g., 0, 1, 2) to risk labels
        risk_map = {0: "Low Risk", 1: "Moderate Risk", 2: "High Risk"} # Example mapping
        return risk_map.get(prediction[0], "Unknown Risk (ML)")
    except Exception as e:
        print(f"Error during ML prediction: {e}")
        return "Error in ML Assessment"


def get_tsunami_risk(single_event_data):
    """
    Main function to get tsunami risk for a single processed earthquake event.
    """
    # First, analyze basic characteristics
    analyzed_event = analyze_event_characteristics(single_event_data.copy()) # Use a copy

    if model: # If an ML model is loaded
        print("Using ML model for tsunami risk assessment.")
        risk_level = assess_tsunami_risk_ml(analyzed_event, model)
    else: # Fallback to rules
        print("Using rule-based system for tsunami risk assessment.")
        risk_level = assess_tsunami_risk_rules(analyzed_event)
    
    analyzed_event['tsunami_risk_assessment'] = risk_level
    return analyzed_event # Return the event data augmented with risk assessment and characteristics


# --- Placeholder for Training an ML Model (would be in a notebook or separate script) ---
# To create tsunami_risk_model.joblib, you would:
# 1. Gather historical data of earthquakes and whether they caused tsunamis (e.g., from NOAA, NGDC).
# 2. Extract features (magnitude, depth, location relative to coastlines - this is key and needs GIS).
# 3. Train a classifier (e.g., Logistic Regression, SVM, Random Forest).
# Example:
# from sklearn.model_selection import train_test_split
# from sklearn.ensemble import RandomForestClassifier
# from sklearn.metrics import classification_report
#
# # Assume X contains features like [magnitude, depth, is_offshore_numeric]
# # Assume y contains labels [0 for no tsunami, 1 for local tsunami, 2 for ocean-wide tsunami]
# # X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
# # clf = RandomForestClassifier(n_estimators=100, random_state=42)
# # clf.fit(X_train, y_train)
# # print(classification_report(y_test, clf.predict(X_test)))
# # joblib.dump(clf, TSUNAMI_MODEL_PATH)
# print(f"To use an ML model, train one and save it to: {TSUNAMI_MODEL_PATH}")


if __name__ == '__main__':
    # Example usage
    sample_event_oceanic = {
        'id': 'test001', 'magnitude': 7.8, 'place': 'South of Kermadec Islands', 
        'time_utc': '2025-05-28T00:00:00Z', 'latitude': -30.5, 'longitude': -178.2, 
        'depth_km': 20.0, 'tsunami_alert': 1 # USGS flag
    }
    
    event_with_risk = get_tsunami_risk(sample_event_oceanic)
    print("\n--- Event with Tsunami Risk Assessment (Oceanic) ---")
    for key, value in event_with_risk.items():
        print(f"  {key}: {value}")
    print(f"  Calculated Tsunami Risk: {event_with_risk.get('tsunami_risk_assessment')}")

    sample_event_land = {
        'id': 'test002', 'magnitude': 6.7, 'place': 'Central California', 
        'time_utc': '2025-05-28T01:00:00Z', 'latitude': 35.7, 'longitude': -120.3, 
        'depth_km': 8.0, 'tsunami_alert': 0
    }
    event_with_risk_land = get_tsunami_risk(sample_event_land)
    print("\n--- Event with Tsunami Risk Assessment (Land) ---")
    for key, value in event_with_risk_land.items():
        print(f"  {key}: {value}")
    print(f"  Calculated Tsunami Risk: {event_with_risk_land.get('tsunami_risk_assessment')}")

    sample_event_deep_oceanic = {
        'id': 'test003', 'magnitude': 7.0, 'place': 'Fiji Islands Region', 
        'time_utc': '2025-05-28T02:00:00Z', 'latitude': -17.5, 'longitude': 178.0, 
        'depth_km': 580.0, 'tsunami_alert': 0
    }
    event_with_risk_deep = get_tsunami_risk(sample_event_deep_oceanic)
    print("\n--- Event with Tsunami Risk Assessment (Deep Oceanic) ---")
    for key, value in event_with_risk_deep.items():
        print(f"  {key}: {value}")
    print(f"  Calculated Tsunami Risk: {event_with_risk_deep.get('tsunami_risk_assessment')}")
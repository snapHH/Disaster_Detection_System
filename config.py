# config.py
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Data Paths
DATA_DIR = os.path.join(BASE_DIR, 'data')
EARTHQUAKE_DATA_FILE = os.path.join(DATA_DIR, 'earthquakes.json')
INFRASTRUCTURE_CONFIG_PATH = os.path.join(BASE_DIR, 'qc_optimizer', 'infrastructure_config.json')
TSUNAMI_MODEL_PATH = os.path.join(BASE_DIR, 'ai_analysis', 'models', 'tsunami_risk_model.joblib')

# USGS API Configuration
USGS_API_URL_HOUR = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson"
USGS_API_URL_DAY_SIGNIFICANT = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_day.geojson"
USGS_API_URL_MONTH_SIGNIFICANT = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_month.geojson"
DEFAULT_USGS_API_URL = USGS_API_URL_DAY_SIGNIFICANT # Or choose a default like all_hour for more frequent updates
MIN_MAGNITUDE_DISPLAY = 2.5 # Minimum magnitude to display/process by default

# Tsunami Risk Parameters (Simplified - expand in ai_analysis module)
TSUNAMI_RISK_MAG_THRESHOLD_LOW = 6.5
TSUNAMI_RISK_MAG_THRESHOLD_HIGH = 7.5
TSUNAMI_RISK_MAX_DEPTH_KM = 70 # Earthquakes deeper than this are less likely to cause tsunamis

# Flask App Configuration
FLASK_SECRET_KEY = "your_very_secret_flask_key_change_me" # IMPORTANT: Change this!

# Ensure data directory exists
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)
if not os.path.exists(os.path.join(BASE_DIR, 'ai_analysis', 'models')):
    os.makedirs(os.path.join(BASE_DIR, 'ai_analysis', 'models'))
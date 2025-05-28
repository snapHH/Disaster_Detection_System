# tests/test_ai_analysis.py
import unittest
import sys
import os

# Add project root to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ai_analysis.earthquake_analyzer import analyze_event_characteristics
from ai_analysis.tsunami_risk_assessor import get_tsunami_risk, assess_tsunami_risk_rules
from config import TSUNAMI_RISK_MAG_THRESHOLD_LOW, TSUNAMI_RISK_MAX_DEPTH_KM

class TestAIAnalysis(unittest.TestCase):

    def test_analyze_event_characteristics(self):
        sample_event = {
            'id': 'test001', 'magnitude': 7.2, 'place': 'Southern Mid-Atlantic Ridge',
            'time_utc': '2025-05-28T00:00:00Z', 'latitude': -20.5, 'longitude': -15.2,
            'depth_km': 10.0, 'tsunami_alert': 1
        }
        analyzed = analyze_event_characteristics(sample_event.copy())
        self.assertTrue(analyzed['is_shallow'])
        self.assertEqual(analyzed['magnitude_category'], 'Medium') # Based on current config thresholds
        self.assertTrue(analyzed['likely_offshore_for_tsunami'])

        sample_event_deep = {
            'id': 'test002', 'magnitude': 7.0, 'place': 'Fiji Islands Region',
            'depth_km': TSUNAMI_RISK_MAX_DEPTH_KM + 100
        }
        analyzed_deep = analyze_event_characteristics(sample_event_deep.copy())
        self.assertFalse(analyzed_deep['is_shallow'])

    def test_assess_tsunami_risk_rules(self):
        # High risk event
        high_risk_event_features = {
            'magnitude': 7.8, 'depth_km': 20.0, 'is_shallow': True,
            'likely_offshore_for_tsunami': True, 'magnitude_category': 'High'
        }
        risk = assess_tsunami_risk_rules(high_risk_event_features)
        self.assertEqual(risk, "High Risk")

        # Land event
        land_event_features = {
            'magnitude': 7.0, 'depth_km': 15.0, 'is_shallow': True,
            'likely_offshore_for_tsunami': False, 'magnitude_category': 'Medium'
        }
        risk_land = assess_tsunami_risk_rules(land_event_features)
        self.assertEqual(risk_land, "No Risk (Land Event or Not Clearly Offshore)")

        # Deep event
        deep_event_features = {
            'magnitude': 7.0, 'depth_km': TSUNAMI_RISK_MAX_DEPTH_KM + 50, 'is_shallow': False,
            'likely_offshore_for_tsunami': True, 'magnitude_category': 'Medium'
        }
        risk_deep = assess_tsunami_risk_rules(deep_event_features)
        self.assertEqual(risk_deep, "Low Risk (Deep Event)")
        
        # Low magnitude offshore shallow
        low_mag_event_features = {
            'magnitude': TSUNAMI_RISK_MAG_THRESHOLD_LOW - 0.1, 'depth_km': 20.0, 'is_shallow': True,
            'likely_offshore_for_tsunami': True, 'magnitude_category': 'Low'
        }
        risk_low_mag = assess_tsunami_risk_rules(low_mag_event_features)
        self.assertEqual(risk_low_mag, "Low Risk (Magnitude Below Threshold)")


    def test_get_tsunami_risk_integration(self):
        # This tests the get_tsunami_risk which calls analyze_event_characteristics and then the rule-based assessor
        # (assuming no ML model is loaded for testing simplicity here)
        sample_event_oceanic_high_risk = {
            'id': 'test_hr001', 'magnitude': 8.0, 'place': 'Major Ocean Trench',
            'depth_km': 15.0
        }
        event_with_assessment = get_tsunami_risk(sample_event_oceanic_high_risk.copy())
        self.assertEqual(event_with_assessment['tsunami_risk_assessment'], "High Risk")

        sample_event_land_low_risk = {
            'id': 'test_lr001', 'magnitude': 6.0, 'place': '100km N of LandCity',
            'depth_km': 10.0
        }
        event_with_assessment_land = get_tsunami_risk(sample_event_land_low_risk.copy())
        self.assertEqual(event_with_assessment_land['tsunami_risk_assessment'], "No Risk (Land Event or Not Clearly Offshore)")


if __name__ == '__main__':
    unittest.main()
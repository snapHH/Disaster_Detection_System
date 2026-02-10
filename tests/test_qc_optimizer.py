# tests/test_qc_optimizer.py
import unittest
import json
import sys
import os

# Add project root to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from qc_optimizer.quantum_priority_scheduler import (
    load_infrastructure_config,
    create_prioritization_qubo,
    get_prioritized_sites_for_event # This also calls solve_qubo_qaoa
)
from config import INFRASTRUCTURE_CONFIG_PATH


def _has_valid_infrastructure_config(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return False
    try:
        with open(path, 'r') as f:
            return bool(json.load(f).get("infrastructure"))
    except (json.JSONDecodeError, OSError, AttributeError):
        return False

class TestQCOptimizer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Create a temporary dummy infrastructure config for testing if needed
        cls.test_infra_path = "test_infra_config.json"
        cls.dummy_infra_data = {
            "region_name": "Test Coastal Area",
            "infrastructure": [
                {"id": "H001", "type": "Hospital", "name": "Test Hospital A", "lat": 1.0, "lon": 1.0, "vulnerability": 0.9, "priority_score": 0.95},
                {"id": "S001", "type": "Shelter", "name": "Test Shelter B", "lat": 1.1, "lon": 1.1, "vulnerability": 0.5, "priority_score": 0.8},
                {"id": "P001", "type": "Power", "name": "Test Power C", "lat": 1.2, "lon": 1.2, "vulnerability": 0.8, "priority_score": 0.7},
                {"id": "H002", "type": "Hospital", "name": "Test Hospital D", "lat": 1.3, "lon": 1.3, "vulnerability": 0.3, "priority_score": 0.6}
            ],
            "aid_prioritization_params": {
                "max_sites_to_prioritize": 2,
                "weight_vulnerability": 0.5,
                "weight_priority_score": 0.5
            }
        }
        with open(cls.test_infra_path, 'w') as f:
            json.dump(cls.dummy_infra_data, f)
        
        # Override original config path for tests
        cls.original_infra_config_path = INFRASTRUCTURE_CONFIG_PATH
        # How to mock config path for the module under test?
        # One way: monkeypatching, or make load_infrastructure_config accept a path
        # For now, the module qc_optimizer.quantum_priority_scheduler directly uses INFRASTRUCTURE_CONFIG_PATH
        # To properly test this, you might need to refactor load_infrastructure_config
        # or use a mocking library like unittest.mock.patch.
        # For simplicity, we'll assume INFRASTRUCTURE_CONFIG_PATH can be temporarily pointed for tests,
        # or we test create_prioritization_qubo by passing data directly.

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.test_infra_path):
            os.remove(cls.test_infra_path)

    def test_load_infrastructure_config(self):
        # This test would ideally use a mocked path or a test-specific config file
        # For now, it will try to load the main config
        config = load_infrastructure_config() # Uses INFRASTRUCTURE_CONFIG_PATH
        self.assertIsNotNone(config)
        self.assertIn("infrastructure", config)
        self.assertIn("aid_prioritization_params", config)

    def test_create_prioritization_qubo(self):
        infra_list = self.dummy_infra_data["infrastructure"]
        params = self.dummy_infra_data["aid_prioritization_params"]
        
        qp = create_prioritization_qubo(infra_list, params)
        self.assertIsNotNone(qp)
        self.assertEqual(len(qp.variables), len(infra_list))
        # Check constraint: sum(x_i) == k
        self.assertEqual(len(qp.linear_constraints), 1)
        constraint = qp.linear_constraints[0]
        self.assertEqual(constraint.rhs, params["max_sites_to_prioritize"])
        for i in range(len(infra_list)):
            self.assertEqual(constraint.linear.to_dict().get(i), 1)

    def test_create_prioritization_qubo_k0(self):
        infra_list = self.dummy_infra_data["infrastructure"]
        params_k0 = {"max_sites_to_prioritize": 0, "weight_vulnerability": 0.5, "weight_priority_score": 0.5}
        qp_k0 = create_prioritization_qubo(infra_list, params_k0)
        self.assertIsNotNone(qp_k0)
        self.assertEqual(len(qp_k0.linear_constraints), 0) # No constraint added if k=0

    def test_create_prioritization_qubo_empty_infra(self):
        qp = create_prioritization_qubo([], self.dummy_infra_data["aid_prioritization_params"])
        self.assertIsNone(qp)


    # The following test runs QAOA, which can be slow.
    # Consider marking as slow or running selectively.
    # It also depends on the dummy_infra_data and INFRASTRUCTURE_CONFIG_PATH management.
    # For a robust test, mock `load_infrastructure_config` within `get_prioritized_sites_for_event`.
    @unittest.skipUnless(_has_valid_infrastructure_config(INFRASTRUCTURE_CONFIG_PATH),
                         "Skipping test_get_prioritized_sites_for_event: Requires valid main infrastructure config or proper mocking.")
    def test_get_prioritized_sites_for_event(self):
        # This will use the main INFRASTRUCTURE_CONFIG_PATH unless mocked.
        # Let's assume it loads the actual config, so results will vary.
        # The purpose here is more of an integration test for the call flow.
        mock_event_data = {'magnitude': 8.0, 'latitude': 1.0, 'longitude': 1.0} # Coordinates don't matter for this version
        
        result = get_prioritized_sites_for_event(mock_event_data)
        self.assertIsNotNone(result)
        self.assertIn("prioritized_sites", result)
        self.assertIn("solution_details", result)
        
        # Load the actual config to check against max_sites_to_prioritize
        actual_config = load_infrastructure_config()
        if actual_config.get("infrastructure") and actual_config.get("aid_prioritization_params").get("max_sites_to_prioritize",0) > 0:
            if "error" not in result: # Only check length if no error occurred
                 max_sites = actual_config["aid_prioritization_params"]["max_sites_to_prioritize"]
                 self.assertLessEqual(len(result["prioritized_sites"]), max_sites)
        elif actual_config.get("aid_prioritization_params").get("max_sites_to_prioritize",0) <= 0 :
             if "error" not in result:
                self.assertEqual(len(result["prioritized_sites"]),0)


if __name__ == '__main__':
    unittest.main()
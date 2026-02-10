# qc_optimizer/quantum_priority_scheduler.py
import json
import numpy as np
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.algorithms import MinimumEigenOptimizer

# Qiskit APIs differ significantly across versions. Keep imports optional so the
# module still works (with a classical fallback) when quantum dependencies are
# unavailable or partially installed.
QISKIT_RUNTIME_AVAILABLE = True
QISKIT_IMPORT_ERROR = None

try:
    from qiskit_aer import Aer
except Exception:  # pragma: no cover - version-dependent import path
    try:
        from qiskit import Aer
    except Exception as exc:  # pragma: no cover - handled via fallback path
        Aer = None
        QISKIT_RUNTIME_AVAILABLE = False
        QISKIT_IMPORT_ERROR = exc

try:
    from qiskit.algorithms.minimum_eigensolvers import QAOA
    from qiskit.algorithms.optimizers import COBYLA
except Exception:  # pragma: no cover - newer package split
    try:
        from qiskit_algorithms.minimum_eigensolvers import QAOA
        from qiskit_algorithms.optimizers import COBYLA
    except Exception as exc:  # pragma: no cover - handled via fallback path
        QAOA = None
        COBYLA = None
        QISKIT_RUNTIME_AVAILABLE = False
        QISKIT_IMPORT_ERROR = exc

try:
    from qiskit.utils import QuantumInstance  # For Qiskit < 0.46
except Exception:  # pragma: no cover - API removed in newer versions
    QuantumInstance = None
# For Qiskit >= 0.46, Sampler and Estimator primitives are preferred.
# from qiskit.primitives import Sampler
# from qiskit_algorithms import SamplingVQE # Example, or use QAOA with Sampler

# Add project root to Python path
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import INFRASTRUCTURE_CONFIG_PATH

def load_infrastructure_config():
    if not os.path.exists(INFRASTRUCTURE_CONFIG_PATH):
        print(f"Error: Infrastructure config not found at {INFRASTRUCTURE_CONFIG_PATH}")
        # Return a default empty structure or raise an error
        return {"infrastructure": [], "aid_prioritization_params": {}}
    with open(INFRASTRUCTURE_CONFIG_PATH, 'r') as f:
        return json.load(f)

def create_prioritization_qubo(infra_list, params):
    """
    Create a QUBO for prioritizing critical infrastructure.
    Objective: Select 'max_sites_to_prioritize' sites that maximize a combined score
               (e.g., based on vulnerability and inherent priority_score).
    This is a variation of the knapsack problem or a selection problem.
    """
    num_infra = len(infra_list)
    if num_infra == 0:
        return None

    # Objective: Maximize sum( (weight_vulnerability * vulnerability_i + weight_priority_score * priority_score_i) * x_i )
    # Where x_i = 1 if site i is chosen, 0 otherwise.
    # This is equivalent to minimizing -sum(...)
    
    # Extract weights for the objective function
    w_vuln = params.get('weight_vulnerability', 0.5)
    w_prio = params.get('weight_priority_score', 0.5)
    
    # Calculate the 'value' or 'score' for each site for maximization
    values = []
    for site in infra_list:
        # Ensure vulnerability and priority_score are present, default if not
        vulnerability = site.get('vulnerability', 0.0) # Assume 0-1 scale, higher is more vulnerable
        priority_score = site.get('priority_score', 0.0) # Assume 0-1 scale, higher is more critical
        
        # We want to prioritize sites that are highly vulnerable AND highly critical.
        # The objective function for maximization would be:
        # score = w_vuln * vulnerability + w_prio * priority_score
        # For minimization in QUBO, we use -score.
        values.append(-(w_vuln * vulnerability + w_prio * priority_score))

    qp = QuadraticProgram(name="InfrastructurePrioritization")
    for i in range(num_infra):
        qp.binary_var(name=f'x_{i}')

    # Linear part of the objective function (minimizing -sum(value_i * x_i))
    linear_objective = {i: values[i] for i in range(num_infra)}
    qp.minimize(linear=linear_objective) # No quadratic terms in this simplified formulation

    # Constraint: sum(x_i) == k (select exactly k sites)
    k = params.get('max_sites_to_prioritize', 1)
    # Ensure k is not greater than the number of available infrastructure sites
    k = min(k, num_infra)

    if k > 0 : # Add constraint only if k is positive
         qp.linear_constraint(linear={i: 1 for i in range(num_infra)},
                             sense='==', rhs=k, name='num_sites_constraint')
    else: # If k is 0 or negative, no sites should be selected.
        # This case should ideally be handled before QUBO creation.
        # Or, the QUBO will likely result in all x_i = 0 if values are negative (minimization objective).
        print("Warning: max_sites_to_prioritize is <= 0. No sites will be prioritized by QUBO constraint.")
        # For robustness, you might just return an empty selection if k <= 0.

    return qp


def solve_qubo_qaoa(qp):
    """Solves the Quadratic Program using QAOA when compatible dependencies are available."""
    if qp is None or len(qp.variables) == 0:
        print("Empty or invalid QUBO problem. Cannot solve.")
        return None

    if not QISKIT_RUNTIME_AVAILABLE or Aer is None or QAOA is None or COBYLA is None:
        print(f"QAOA dependencies unavailable. Falling back to classical method. ({QISKIT_IMPORT_ERROR})")
        return None

    try:
        backend = Aer.get_backend('aer_simulator_statevector')

        # Support legacy and newer Qiskit APIs.
        if QuantumInstance is not None:
            quantum_instance = QuantumInstance(backend, shots=1024, seed_simulator=42, seed_transpiler=42)
            qaoa_mes = QAOA(quantum_instance=quantum_instance, optimizer=COBYLA(), reps=2)
        else:
            # Newer Qiskit versions use Sampler primitives.
            from qiskit.primitives import Sampler
            qaoa_mes = QAOA(sampler=Sampler(), optimizer=COBYLA(), reps=2)

        optimizer = MinimumEigenOptimizer(qaoa_mes)
        result = optimizer.solve(qp)
        if result.status.name != 'SUCCESS':
            print(f"QAOA optimization status: {result.status.name}. May not be optimal.")
        return result
    except Exception as e:
        print(f"Error during QAOA solution: {e}")
        return None

def get_prioritized_sites_for_event(earthquake_event_data):
    """
    Main function to get prioritized infrastructure sites.
    This function is called if an earthquake event poses a high tsunami risk
    to a configured coastal region.
    
    For this prototype, it will assume the 'earthquake_event_data' is relevant
    to the *single* region defined in `infrastructure_config.json`.
    A real system would need to match event location to relevant regional configs.
    """
    config = load_infrastructure_config()
    infra_list = config.get('infrastructure', [])
    params = config.get('aid_prioritization_params', {})

    if not infra_list:
        return {"error": "No critical infrastructure configured for the region."}
    
    # Check if max_sites_to_prioritize is valid
    if params.get('max_sites_to_prioritize', 0) <= 0:
        return {"prioritized_sites": [], "details": "No sites to prioritize (max_sites_to_prioritize is 0 or less)."}


    # In a real scenario, you might filter infra_list based on proximity to earthquake_event_data['latitude'], ['longitude']
    # or based on the estimated impact zone of a tsunami.
    # For now, we use all configured infrastructure in the sample region.

    print("Creating QUBO for infrastructure prioritization...")
    qp = create_prioritization_qubo(infra_list, params)
    if qp is None:
        return {"error": "Failed to create QUBO problem."}
    
    print(qp.prettyprint()) # For debugging

    print("Solving with QAOA (simulated)...")
    solution = solve_qubo_qaoa(qp)

    if solution and hasattr(solution, 'x') and solution.status.name == 'SUCCESS':
        selected_indices = [i for i, val in enumerate(solution.x) if val > 0.9] # Check for ~1
        
        prioritized_sites_details = []
        for idx in selected_indices:
            site = infra_list[idx]
            prioritized_sites_details.append({
                "id": site.get('id'),
                "name": site.get('name'),
                "type": site.get('type'),
                "latitude": site.get('lat'),
                "longitude": site.get('lon'),
                "original_priority_score": site.get('priority_score'),
                "vulnerability": site.get('vulnerability')
            })
        
        # Sort by some criteria if needed, e.g. original priority or a combined score
        # For now, the order from QAOA (if meaningful) or original list order for selected items.

        return {
            "prioritized_sites": prioritized_sites_details,
            "solution_details": str(solution.samples) if hasattr(solution, 'samples') else str(solution)
        }
    else:
        # Fallback: Simple classical greedy approach if quantum solution fails or not optimal
        print("QAOA solution failed or not optimal. Using classical greedy fallback for prioritization.")
        # Calculate scores as in QUBO objective (but for maximization)
        w_vuln = params.get('weight_vulnerability', 0.5)
        w_prio = params.get('weight_priority_score', 0.5)
        
        scored_infra = []
        for i, site in enumerate(infra_list):
            vulnerability = site.get('vulnerability', 0.0)
            priority_score = site.get('priority_score', 0.0)
            combined_score = w_vuln * vulnerability + w_prio * priority_score
            scored_infra.append({'index': i, 'score': combined_score, 'site_data': site})
        
        # Sort by score (higher is better for prioritization)
        scored_infra.sort(key=lambda s: s['score'], reverse=True)
        
        k = params.get('max_sites_to_prioritize', 1)
        k = min(k, len(scored_infra)) # Ensure k is not out of bounds

        classical_selection = []
        if k > 0:
            selected_classical_infra = [s['site_data'] for s in scored_infra[:k]]
            for site in selected_classical_infra:
                 classical_selection.append({
                    "id": site.get('id'),
                    "name": site.get('name'),
                    "type": site.get('type'),
                    "latitude": site.get('lat'),
                    "longitude": site.get('lon'),
                    "original_priority_score": site.get('priority_score'),
                    "vulnerability": site.get('vulnerability')
                })

        return {
            "prioritized_sites": classical_selection,
            "solution_details": "Classical greedy fallback used."
        }


if __name__ == '__main__':
    print("Testing Quantum Priority Scheduler...")
    # Mock an earthquake event that would trigger this
    mock_high_risk_event = {'magnitude': 8.0, 'latitude': 34.0, 'longitude': -119.0} # e.g., offshore Southern California
    
    results = get_prioritized_sites_for_event(mock_high_risk_event)

    if "error" in results:
        print(f"Error: {results['error']}")
    else:
        print("\n--- Prioritized Infrastructure Sites ---")
        if results.get("prioritized_sites"):
            for site in results["prioritized_sites"]:
                print(f"  ID: {site['id']}, Name: {site['name']}, Type: {site['type']}, Lat: {site['latitude']}, Lon: {site['longitude']}")
        else:
            print("  No sites were prioritized by the scheduler.")
        print(f"\nSolution Details: {results.get('solution_details', 'N/A')}")

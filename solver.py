import json
import numpy as np
import copy
import os

def run_auction(expat_tax_multiplier=1.0, subsidy_amount=0, write_to_disk=True):
    try:
        with open("population.json", "r") as f: 
            data = json.load(f)
    except FileNotFoundError:
        return None

    # --- 🤖 AGENT FEEDBACK LOOP ---
    agent_impact_bonus = 0
    ledger_file = "visa_ledger.json"
    settlement_count = 0
    
    if os.path.exists(ledger_file):
        try:
            with open(ledger_file, "r") as f:
                ledger = json.load(f)
                settlement_count = len(ledger)
                agent_impact_bonus = settlement_count * 4.5 
        except:
            agent_impact_bonus = 0

    tenants = copy.deepcopy(data["tenants"])
    units = copy.deepcopy(data["units"])
    zones = list(set(u["zone"] for u in units))
    prices = {z: 1.0 for z in zones}
    
    # CS109: Market Volatility (Uniform Random Variable)
    volatility = np.random.uniform(0.99, 1.01)
    
    for iteration in range(150):
        demand, supply, priced_out = {z: 0 for z in zones}, {z: 0 for z in zones}, 0
        for u in units: supply[u["zone"]] += 1

        for t in tenants:
            budget = (t["monthly_budget"] + (subsidy_amount if t["type"] == "Local" else 0) + agent_impact_bonus) * volatility
            if t["type"] == "Expat": budget *= expat_tax_multiplier
            
            best_util, chosen_zone = -1, None
            for z in zones:
                base_price = next((u["market_price"] for u in units if u["zone"] == z), 1000)
                rent_pressure = 1.0 + (settlement_count * 0.0015)
                current_p = base_price * prices[z] * rent_pressure
                
                if current_p <= budget:
                    # Epsilon (Gaussian Random Variable) for human irrationality
                    # epsilon ~ N(0, 0.05^2)
                    epsilon = np.random.normal(0, 0.05) 
                    util = ((budget - current_p) / budget) + epsilon
                    
                    if util > best_util: best_util, chosen_zone = util, z
            
            if chosen_zone: 
                demand[chosen_zone] += 1
            else: priced_out += 1

        for z in zones:
            prices[z] += 0.05 * ((demand[z] - supply[z]) / supply[z])
            prices[z] = max(0.85, prices[z])

    priced_out = max(0, priced_out + np.random.randint(-3, 4))

    results = {
        "prices": prices, 
        "units": units, 
        "priced_out": priced_out,
        "subsidy": subsidy_amount,
        "agent_impact_bonus": agent_impact_bonus
    }

    if write_to_disk:
        with open("results.json", "w") as f:
            json.dump(results, f)

    return results

# Monte Carlo wrapper
def run_monte_carlo(expat_tax=1.0, subsidy=0, iterations=30):
    """Runs the stochastic Walrasian auction N times to find the Expected Value and Variance."""
    displacement_results = []
    for _ in range(iterations):
        res = run_auction(expat_tax_multiplier=expat_tax, subsidy_amount=subsidy, write_to_disk=False)
        displacement_results.append(res['priced_out'])
    
    return {
        "expected_value": np.mean(displacement_results),
        "variance": np.var(displacement_results),
        "distribution": displacement_results
    }
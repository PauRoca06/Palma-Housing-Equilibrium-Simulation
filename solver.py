import json
import numpy as np
import copy
import os

def run_auction(expat_tax_multiplier=1.0, subsidy_amount=0):
    try:
        with open("population.json", "r") as f: 
            data = json.load(f)
    except FileNotFoundError:
        return None

    # --- 🤖 AGENT FEEDBACK LOOP & ENTROPY ---
    agent_impact_bonus = 0
    ledger_file = "visa_ledger.json"
    settlement_count = 0
    
    if os.path.exists(ledger_file):
        try:
            with open(ledger_file, "r") as f:
                ledger = json.load(f)
                settlement_count = len(ledger)
                # Gradual impact: 1 batch doesn't solve everything instantly
                agent_impact_bonus = settlement_count * 4.5 
        except:
            agent_impact_bonus = 0

    tenants = copy.deepcopy(data["tenants"])
    units = copy.deepcopy(data["units"])
    zones = list(set(u["zone"] for u in units))
    prices = {z: 1.0 for z in zones}
    
    # Market Heartbeat: Small random fluctuations to make the line 'alive'
    volatility = np.random.uniform(0.99, 1.01)
    
    for iteration in range(150):
        demand, supply, priced_out = {z: 0 for z in zones}, {z: 0 for z in zones}, 0
        for u in units: supply[u["zone"]] += 1

        for t in tenants:
            # Policy + Agent Bonus * Volatility
            budget = (t["monthly_budget"] + (subsidy_amount if t["type"] == "Local" else 0) + agent_impact_bonus) * volatility
            if t["type"] == "Expat": budget *= expat_tax_multiplier
            
            best_util, chosen_zone = -1, None
            for z in zones:
                base_price = next((u["market_price"] for u in units if u["zone"] == z), 1000)
                
                # --- 📈 LANDLORD REACTION ---
                # Landlords sense the liquidity and raise base prices slightly (0.15% per batch)
                rent_pressure = 1.0 + (settlement_count * 0.0015)
                current_p = base_price * prices[z] * rent_pressure
                
                if current_p <= budget:
                    util = (budget - current_p) / budget
                    if util > best_util: best_util, chosen_zone = util, z
            
            if chosen_zone: 
                demand[chosen_zone] += 1
            else: priced_out += 1

        for z in zones:
            prices[z] += 0.05 * ((demand[z] - supply[z]) / supply[z])
            prices[z] = max(0.85, prices[z])

    # Add minor random churn (+/- 3 families) for visual realism
    priced_out = max(0, priced_out + np.random.randint(-3, 4))

    results = {
        "prices": prices, 
        "units": units, 
        "priced_out": priced_out,
        "subsidy": subsidy_amount,
        "agent_impact_bonus": agent_impact_bonus
    }

    with open("results.json", "w") as f:
        json.dump(results, f)

    return results
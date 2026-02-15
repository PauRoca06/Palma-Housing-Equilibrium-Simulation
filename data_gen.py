import numpy as np
import json

def generate_palma_data(num_tenants=1000, num_units=1100):
    neighborhoods = {
        "Son Vida": {"lat": 39.598, "lon": 2.601, "price_m2": 24.50}, 
        "Old Town": {"lat": 39.571, "lon": 2.648, "price_m2": 21.80},
        "Portixol": {"lat": 39.558, "lon": 2.685, "price_m2": 20.17},
        "Llevant": {"lat": 39.575, "lon": 2.685, "price_m2": 17.04},
        "Suburbs": {"lat": 39.615, "lon": 2.645, "price_m2": 15.20}
    }

    tenants = []
    for i in range(num_tenants):
        is_expat = np.random.rand() < 0.35 
        income = np.random.lognormal(mean=11.2 if is_expat else 10.15, sigma=0.5 if is_expat else 0.35)
        tenants.append({
            "id": f"tenant_{i}", "type": "Expat" if is_expat else "Local",
            "income": round(income, 2), "monthly_budget": round((income / 12) * 0.45, 2)
        })

    units = []
    for i in range(num_units):
        zone = np.random.choice(list(neighborhoods.keys()), p=[0.1, 0.2, 0.2, 0.3, 0.2])
        n = neighborhoods[zone]
        
        while True:
            # INCREASED JITTER: spreads dots so color changes are visible
            lat = n["lat"] + np.random.normal(0, 0.005) 
            lon = n["lon"] + np.random.normal(0, 0.005)
            if not (lat < 39.563 and lon < 2.665): break 

        units.append({
            "id": f"unit_{i}", "zone": zone, "lat": lat, "lon": lon,
            "market_price": round(max(35, np.random.normal(90, 20)) * n["price_m2"], 2)
        })

    with open("population.json", "w") as f:
        json.dump({"tenants": tenants, "units": units}, f, indent=2)
    print("✅ 2026 Socio-Economic Data Generated.")

if __name__ == "__main__":
    generate_palma_data()
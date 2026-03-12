import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import os
import json
import matplotlib.pyplot as plt
from solver import run_auction, run_monte_carlo

# --- ⚙️ CONFIG & INITIALIZATION ---
st.set_page_config(page_title="Stochastic Market Simulator", layout="wide")

if 'active_tax' not in st.session_state: st.session_state['active_tax'] = 0
if 'active_subsidy' not in st.session_state: st.session_state['active_subsidy'] = 0

if 'baseline_data' not in st.session_state:
    with st.spinner("Initializing Stochastic Baseline (N=30 runs)..."):
        st.session_state['baseline_data'] = run_auction(1.0, 0)
        # Pre-compute baseline Monte Carlo for comparison (Updated to N=30)
        st.session_state['mc_baseline'] = run_monte_carlo(1.0, 0, iterations=30)

ledger = []
total_aid = 0
if os.path.exists("visa_ledger.json"):
    with open("visa_ledger.json", "r") as f:
        try:
            ledger = json.load(f)
            total_aid = sum(float(x['Amount'].replace('€','')) for x in ledger)
        except: pass

# --- 🎨 MAIN UI HEADER ---
st.title("🎲 Stochastic Housing Equilibrium Simulator")
st.markdown("### CS109 Monte Carlo Policy Analysis via Autonomous Agents")

# --- 🛠️ SIDEBAR ---
st.sidebar.header("🏛️ Policy Controls")
selected_tax = st.sidebar.slider("Expat Luxury Tax (%)", 0, 100, 0)
selected_subsidy = st.sidebar.slider("Visa Monthly Voucher (€)", 0, 500, 0)

if st.sidebar.button("▶️ Run Stochastic Simulation"):
    st.session_state['active_tax'] = selected_tax
    st.session_state['active_subsidy'] = selected_subsidy
    st.session_state['policy_data'] = run_auction(1-(selected_tax/100), selected_subsidy)
    
    # Run new Monte Carlo distribution for the UI (Updated to N=30)
    with st.spinner("Running Monte Carlo simulations to find E[D]..."):
        st.session_state['mc_policy'] = run_monte_carlo(1-(selected_tax/100), selected_subsidy, iterations=30)
    st.toast("Expected Value Updated!", icon="📈")

if len(ledger) > 0 and 'policy_data' not in st.session_state:
    st.session_state['policy_data'] = run_auction(1-(st.session_state['active_tax']/100), st.session_state['active_subsidy'])
    st.session_state['mc_policy'] = run_monte_carlo(1-(st.session_state['active_tax']/100), st.session_state['active_subsidy'], iterations=30)

if 'policy_data' not in st.session_state:
    st.session_state['policy_data'] = st.session_state['baseline_data']

if 'mc_policy' not in st.session_state:
    st.session_state['mc_policy'] = st.session_state['mc_baseline']

# --- TABS FOR UI ---
tab1, tab2 = st.tabs(["🗺️ Geospatial Twin", "📊 Probability & Monte Carlo"])

with tab1:
    p_data = st.session_state['policy_data']
    p_data['subsidy'] = st.session_state['active_subsidy']
    current_displaced = p_data['priced_out']

    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("📉 Current Displaced Sample", current_displaced, help="A single sample from the distribution.")
    with m2: 
        st.metric("💳 Autonomous Aid Distributed", f"€{total_aid:,.0f}", delta=len(ledger))
    with m3: 
        st.metric("Expected Value E[D]", f"{st.session_state['mc_policy']['expected_value']:.1f}", help="The mathematical expectation of displacement.")

    def get_map(sim_data):
        df = pd.DataFrame(sim_data["units"])
        prices = sim_data["prices"]
        sim_subsidy = sim_data.get('subsidy', 0)
        df['market_rent'] = df.apply(lambda x: round(x['market_price'] * prices[x['zone']]), axis=1)
        df['effective_rent'] = df['market_rent'] - sim_subsidy
        CRISIS_THRESHOLD = 950 
        df['is_affordable'] = df['effective_rent'] <= CRISIS_THRESHOLD
        df['is_saved'] = (sim_subsidy > 0) & (df['effective_rent'] <= CRISIS_THRESHOLD) & (df['market_rent'] > CRISIS_THRESHOLD)

        def color_logic(row):
            if row['is_saved']: return [0, 255, 255, 255]
            if row['is_affordable']: return [0, 255, 120, 160]
            return [255, 0, 60, 160]

        df['color'] = df.apply(color_logic, axis=1)
        layers = [
            pdk.Layer("ScatterplotLayer", df[~df['is_saved']], get_position="[lon, lat]", get_color="color", get_radius=85, opacity=0.4)
        ]
        saved_df = df[df['is_saved']]
        if not saved_df.empty:
            layers.append(pdk.Layer("ScatterplotLayer", saved_df, get_position="[lon, lat]", get_color="color", get_radius=140, stroked=True, get_line_color=[255, 255, 255], get_line_width=20))
        return pdk.Deck(layers=layers, initial_view_state=pdk.ViewState(latitude=39.58, longitude=2.66, zoom=11), map_style="light")

    st.pydeck_chart(get_map(p_data))

with tab2:
    st.markdown("### 🎲 Monte Carlo Analysis of Market Interventions")
    st.markdown(r"Because human utility incorporates a Gaussian random variable $\epsilon \sim \mathcal{N}(0, \sigma^2)$, the exact number of displaced families is a Random Variable $D$. We run $N=30$ simulations to approximate $E[D]$ and $Var(D)$.")
    
    c1, c2 = st.columns(2)
    with c1:
        st.info(f"**Baseline (No Policy):**\n\n$E[D] = {st.session_state['mc_baseline']['expected_value']:.1f}$\n\n$Var(D) = {st.session_state['mc_baseline']['variance']:.1f}$")
    with c2:
        st.success(f"**With Active Agents:**\n\n$E[D|Policy] = {st.session_state['mc_policy']['expected_value']:.1f}$\n\n$Var(D|Policy) = {st.session_state['mc_policy']['variance']:.1f}$")

    # MATPLOTLIB OVERLAPPING HISTOGRAM (High-Res Academic Format)
    fig, ax = plt.subplots(figsize=(8, 4), dpi=300) 
    
    ax.hist(st.session_state['mc_baseline']['distribution'], bins=12, alpha=0.6, color='#e74c3c', edgecolor='black', label='Baseline (No Policy)')
    ax.hist(st.session_state['mc_policy']['distribution'], bins=12, alpha=0.7, color='#00d2d3', edgecolor='black', label='Agent Policy (Active)')
    
    ax.set_title("Probability Distribution of Market Displacement ($N=30$ runs)", fontsize=14, fontweight='bold', pad=15)
    ax.set_xlabel("Number of Displaced Families ($D$)", fontsize=12)
    ax.set_ylabel("Frequency", fontsize=12)
    ax.legend(fontsize=11)
    
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    
    st.pyplot(fig)

st.sidebar.divider()
if st.sidebar.button("🗑️ Reset All Data"):
    for f in ["visa_ledger.json", "results.json", "agent_thoughts.json", "visa_address.txt"]:
        if os.path.exists(f): os.remove(f)
    st.session_state.clear()
    st.rerun()
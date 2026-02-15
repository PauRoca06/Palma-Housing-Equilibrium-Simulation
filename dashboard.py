import streamlit as st
import pandas as pd
import pydeck as pdk
import os
import json
from solver import run_auction

# --- ⚙️ CONFIG & INITIALIZATION ---
st.set_page_config(page_title="Palma 2026 Simulator", layout="wide")

# --- 🧹 RESET LOGIC ---
if not os.path.exists("visa_ledger.json"):
    keys_to_reset = ['policy_data', 'efficacy_history', 'impact_history']
    for key in keys_to_reset:
        if key in st.session_state:
            del st.session_state[key]
    # Reset active params on full reset
    if 'active_tax' in st.session_state: del st.session_state['active_tax']
    if 'active_subsidy' in st.session_state: del st.session_state['active_subsidy']

# --- 🔄 Initialize Active Session State (THE FIX) ---
if 'active_tax' not in st.session_state:
    st.session_state['active_tax'] = 0
if 'active_subsidy' not in st.session_state:
    st.session_state['active_subsidy'] = 0

# --- 🔄 Initialize Baseline ---
if 'baseline_data' not in st.session_state:
    with st.spinner("Initializing Market Baseline..."):
        st.session_state['baseline_data'] = run_auction(1.0, 0)

# --- 🧪 DATA PREP ---
ledger = []
total_aid = 0
if os.path.exists("visa_ledger.json"):
    with open("visa_ledger.json", "r") as f:
        try:
            ledger = json.load(f)
            total_aid = sum(float(x['Amount'].replace('€','')) for x in ledger)
        except: pass

# --- 🎨 MAIN UI HEADER ---
st.title("🏙️ Palma Housing Equilibrium Simulator")
st.markdown("### Autonomous Multi-Agent Governance System")

# --- 🛠️ SIDEBAR ---
st.sidebar.header("🏛️ Policy Controls")

# [CHANGED] Sliders now write to temporary 'selected' variables
selected_tax = st.sidebar.slider("Expat Luxury Tax (%)", 0, 100, 0, help="Reduces purchasing power of foreign buyers.")
selected_subsidy = st.sidebar.slider("Visa Monthly Voucher (€)", 0, 500, 0, help="Direct aid sent to local residents via Visa agents.")

# [CHANGED] Button now commits the selected values to the active state
if st.sidebar.button("▶️ Run Policy Simulation"):
    st.session_state['active_tax'] = selected_tax
    st.session_state['active_subsidy'] = selected_subsidy
    st.session_state['policy_data'] = run_auction(1-(st.session_state['active_tax']/100), st.session_state['active_subsidy'])
    st.toast("Agents Authorized! Stabilizing market...", icon="🤖")

# AUTO-UPDATE TRIGGER (Uses ACTIVE values only)
if len(ledger) > 0:
    st.session_state['policy_data'] = run_auction(1-(st.session_state['active_tax']/100), st.session_state['active_subsidy'])

# Ensure policy_data exists if not yet run
if 'policy_data' not in st.session_state:
    st.session_state['policy_data'] = run_auction(1-(st.session_state['active_tax']/100), st.session_state['active_subsidy'])

st.sidebar.divider()
st.sidebar.subheader("🤖 Agent Live Feed")

# Sidebar Chat Logic
if os.path.exists("agent_thoughts.json"):
    with open("agent_thoughts.json", "r") as f:
        try:
            thoughts = json.load(f)
            for t in thoughts[:6]: 
                icon = "💬"
                if "CRITICAL" in t['thought']: icon = "🚨"
                elif "Settlement" in t['thought'] or "Auth" in t['thought']: icon = "💳"
                elif "Market stable" in t['thought']: icon = "✅"
                
                with st.sidebar.chat_message("assistant" if t['agent'] == "Regulator" else "user", avatar=icon):
                    st.markdown(f"**{t['agent']}**")
                    st.caption(f"{t['thought']}")
        except: pass
else:
    st.sidebar.info("Agents initializing...")

# --- 📊 HERO METRICS ---
p_data = st.session_state.get('policy_data', st.session_state['baseline_data'])
# [CRITICAL] Ensure subsidy is injected into data for map logic
p_data['subsidy'] = st.session_state['active_subsidy']

current_displaced = p_data['priced_out']

# Status Banner
if current_displaced > 300:
    st.error(f"🚨 **SYSTEM STATUS: CRITICAL** — High Displacement Detected ({current_displaced} families). Agents Active.")
elif current_displaced > 0:
    st.warning(f"⚠️ **SYSTEM STATUS: STABILIZING** — Agents injecting liquidity. Displacement dropping...")
else:
    st.success("✅ **SYSTEM STATUS: OPTIMAL** — Market Equilibrium Achieved.")

m1, m2, m3 = st.columns(3)
with m1:
    st.metric("📉 Displaced Families", 
              current_displaced, 
              delta=current_displaced - st.session_state['baseline_data']['priced_out'],
              delta_color="inverse",
              help="Number of local households currently priced out.")

with m2: 
    st.metric("💳 Autonomous Aid Distributed", 
              f"€{total_aid:,.0f}",
              delta=len(ledger),
              help="Total value of Visa vouchers settled by agents.")

with m3: 
    saved = st.session_state['baseline_data']['priced_out'] - current_displaced
    st.metric("🏠 Households Re-Housed", 
              max(0, saved),
              help="Families who can now afford rent due to agent intervention.")

# --- 🗺️ MAP VISUALIZATION (Fixed Logic) ---
def get_map(sim_data):
    df = pd.DataFrame(sim_data["units"])
    prices = sim_data["prices"]
    # Get the subsidy from the simulation data directly
    sim_subsidy = sim_data.get('subsidy', 0)
    
    # 1. Calculate Realities
    df['market_rent'] = df.apply(lambda x: round(x['market_price'] * prices[x['zone']]), axis=1)
    df['effective_rent'] = df['market_rent'] - sim_subsidy
    
    # Threshold for visual clarity
    CRISIS_THRESHOLD = 950 
    
    # 2. Determine Base Status
    df['is_affordable'] = df['effective_rent'] <= CRISIS_THRESHOLD
    
    # 3. Determine "Saved" Status (The Hero Layer)
    # Logic: If the subsidy > 0 AND the unit is now affordable, mark it as SAVED.
    df['is_saved'] = (sim_subsidy > 0) & (df['effective_rent'] <= CRISIS_THRESHOLD) & (df['market_rent'] > CRISIS_THRESHOLD)

    # 4. Color Logic (Priority: Cyan > Green > Red)
    def color_logic(row):
        if row['is_saved']: return [0, 255, 255, 255] # NEON CYAN (Saved)
        if row['is_affordable']: return [0, 255, 120, 160] # GREEN (Always affordable)
        return [255, 0, 60, 160] # RED (Still too expensive)

    df['color'] = df.apply(color_logic, axis=1)
    
    # 5. Layering: Put Cyan dots ON TOP with a larger radius
    layers = []
    
    # Background Layer (Red/Green)
    layers.append(pdk.Layer(
        "ScatterplotLayer", 
        df[~df['is_saved']], 
        get_position="[lon, lat]", 
        get_color="color", 
        get_radius=85,
        opacity=0.4
    ))
    
    # Hero Layer (Cyan)
    saved_df = df[df['is_saved']]
    if not saved_df.empty:
        layers.append(pdk.Layer(
            "ScatterplotLayer", 
            saved_df, 
            get_position="[lon, lat]", 
            get_color="color", 
            get_radius=140, # Bigger to pop out
            stroked=True, 
            get_line_color=[255, 255, 255], 
            get_line_width=20
        ))

    return pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=39.58, longitude=2.66, zoom=11),
        map_style="light",
        tooltip={"text": "Zone: {zone}\nMarket Rent: €{market_rent}\nYou Pay: €{effective_rent}"}
    )

st.pydeck_chart(get_map(p_data))

# --- 📉 EFFICACY & LEDGER ---
st.divider()
c1, c2 = st.columns([2, 1])

with c1:
    st.subheader("📉 Market Stabilization Trend")
    if 'efficacy_history' not in st.session_state:
        st.session_state['efficacy_history'] = pd.DataFrame({"Batches": [0], "Displacement": [st.session_state['baseline_data']['priced_out']]})
    
    if len(ledger) > 0:
        new_pt = pd.DataFrame({"Batches": [len(ledger)], "Displacement": [current_displaced]})
        st.session_state['efficacy_history'] = pd.concat([st.session_state['efficacy_history'], new_pt]).drop_duplicates(subset=['Batches'])
    
    st.line_chart(st.session_state['efficacy_history'], x="Batches", y="Displacement", color="#00FF78")
    st.caption("Real-time reduction in displacement as agents execute settlement batches.")

with c2:
    st.subheader("💳 Live Visa Ledger")
    if st.button("🔄 Refresh Data"): st.rerun()
    if ledger: 
        simple_ledger = pd.DataFrame(ledger)[["Transaction ID", "Amount", "Status"]]
        st.dataframe(simple_ledger, hide_index=True, use_container_width=True)
    else:
        st.info("Waiting for first transaction...")

if st.sidebar.button("🗑️ Reset All Data"):
    for f in ["visa_ledger.json", "results.json", "agent_thoughts.json", "visa_address.txt"]:
        if os.path.exists(f): os.remove(f)
    st.session_state.clear()
    st.rerun()
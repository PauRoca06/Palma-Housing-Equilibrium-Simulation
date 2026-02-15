import json
import os
import time
from datetime import datetime
from uagents import Agent, Context, Model

class VoucherPayment(Model):
    resident_id: str
    amount: float

regulator = Agent(
    name="palma_regulator", 
    seed="regulator_seed_fixed_2026_v2", 
    port=8001, 
    endpoint=["http://127.0.0.1:8001/submit"]
)

# HELPER: Get the absolute path to the project folder
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
HANDSHAKE_FILE = os.path.join(PROJECT_DIR, "visa_address.txt")
RESULTS_FILE = os.path.join(PROJECT_DIR, "results.json")
THOUGHTS_FILE = os.path.join(PROJECT_DIR, "agent_thoughts.json")

def log_thought(thought):
    try:
        thoughts = []
        if os.path.exists(THOUGHTS_FILE):
            with open(THOUGHTS_FILE, "r") as f: thoughts = json.load(f)
        thoughts.insert(0, {"timestamp": datetime.now().strftime("%H:%M:%S"), "agent": "Regulator", "thought": thought})
        with open(THOUGHTS_FILE, "w") as f: json.dump(thoughts[:15], f, indent=2)
    except: pass

@regulator.on_interval(period=5.0)
async def check_market(ctx: Context):
    # 1. FIND THE VISA AGENT (Absolute Path)
    if not os.path.exists(HANDSHAKE_FILE):
        print(f"⚠️ Waiting for file at: {HANDSHAKE_FILE}")
        log_thought("Searching for Visa Agent signal...")
        return
    
    with open(HANDSHAKE_FILE, "r") as f:
        visa_address = f.read().strip()

    # 2. CHECK MARKET DATA
    if os.path.exists(RESULTS_FILE):
        with open(RESULTS_FILE, "r") as f:
            try:
                data = json.load(f)
                priced_out = data.get("priced_out", 0)
            except: priced_out = 0
            
        if priced_out > 300:
            log_thought(f"🚨 ALERT: {priced_out} families displaced. Authorizing funds to {visa_address[-6:]}...")
            try:
                await ctx.send(visa_address, VoucherPayment(resident_id="BATCH_LOCAL", amount=300.0))
            except Exception as e:
                print(f"Send Error: {e}")
                log_thought(f"Connection Error: {str(e)}")
        else:
            log_thought(f"Market Stable ({priced_out} displaced). Monitoring.")

if __name__ == "__main__":
    regulator.run()
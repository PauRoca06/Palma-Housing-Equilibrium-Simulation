import json
import os
import sys
from datetime import datetime
from uagents import Agent, Context, Model

class VoucherPayment(Model):
    resident_id: str
    amount: float

# Fixed seed for consistent address
visa_agent = Agent(
    name="visa_settlement", 
    seed="visa_seed_fixed_2026_v2", 
    port=8000, 
    endpoint=["http://127.0.0.1:8000/submit"]
)

# Helper for absolute paths
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
HANDSHAKE_FILE = os.path.join(PROJECT_DIR, "visa_address.txt")
LEDGER_FILE = os.path.join(PROJECT_DIR, "visa_ledger.json")
THOUGHTS_FILE = os.path.join(PROJECT_DIR, "agent_thoughts.json")

def log_thought(thought):
    try:
        thoughts = []
        if os.path.exists(THOUGHTS_FILE):
            with open(THOUGHTS_FILE, "r") as f: thoughts = json.load(f)
        thoughts.insert(0, {"timestamp": datetime.now().strftime("%H:%M:%S"), "agent": "Visa Agent", "thought": thought})
        with open(THOUGHTS_FILE, "w") as f: json.dump(thoughts[:15], f, indent=2)
    except: pass

@visa_agent.on_event("startup")
async def startup(ctx: Context):
    # Initial Write
    with open(HANDSHAKE_FILE, "w") as f:
        f.write(ctx.agent.address)
    
    print(f"\n✅ VISA ONLINE.")
    print(f"📍 Handshake saved to: {HANDSHAKE_FILE}")
    print(f"🔑 Address: {ctx.agent.address}\n")
    log_thought("System Online. Handshake broadcast.")

# --- ♻️ NEW: SELF-HEALING CONNECTION ---
@visa_agent.on_interval(period=3.0)
async def maintain_handshake(ctx: Context):
    # If the dashboard reset button deleted the file, recreate it instantly!
    if not os.path.exists(HANDSHAKE_FILE):
        with open(HANDSHAKE_FILE, "w") as f:
            f.write(ctx.agent.address)
        ctx.logger.info("♻️ Connection restored (Handshake file recreated).")

@visa_agent.on_message(model=VoucherPayment)
async def handle_payment(ctx: Context, sender: str, msg: VoucherPayment):
    timestamp = datetime.now().strftime("%H:%M:%S")
    txn_id = f"VISA-{timestamp.replace(':','')}-{ctx.agent.address[-4:]}"
    
    log_thought(f"⚡ Voucher Received. Settling Batch {txn_id}...")

    new_record = {
        "Transaction ID": txn_id, 
        "Agent ID": f"Regulator_Auth", 
        "Status": "SETTLED (Confirmed)", 
        "Amount": f"€{msg.amount}"
    }
    
    history = []
    if os.path.exists(LEDGER_FILE):
        with open(LEDGER_FILE, "r") as f:
            try: history = json.load(f)
            except: history = []
    
    history.insert(0, new_record)
    with open(LEDGER_FILE, "w") as f: json.dump(history, f, indent=2)

if __name__ == "__main__":
    visa_agent.run()
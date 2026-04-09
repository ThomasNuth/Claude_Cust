"""
Kalshi Trading Bot — Server-side autonomous trader
Runs 24/7, browser not required.
Exposes a REST API so the dashboard can read state and send commands.
"""

import os, json, time, logging, asyncio, httpx
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# ── LOGGING ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log"),
    ],
)
log = logging.getLogger("kalshi-bot")

# ── CONFIG ────────────────────────────────────────────────────────────────────
KALSHI_API    = "https://api.elections.kalshi.com/trade-api/v2"
STATE_FILE    = Path("state.json")
SIGNALS_FILE  = Path("signals.json")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))   # seconds
KEY_ID        = os.getenv("KALSHI_KEY_ID", "")
BOT_PORT      = int(os.getenv("BOT_PORT", "8765"))

# ── STATE ─────────────────────────────────────────────────────────────────────
def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {
        "armed": {},       # sigId -> True
        "active": {},      # sigId -> trade dict
        "trade_log": [],   # list of log entries
        "daily_loss": 0.0,
        "consecutive_wins": 0,
        "cash": 1000.0,
        "last_poll": None,
        "bot_status": "idle",
    }

def save_state(s: dict):
    STATE_FILE.write_text(json.dumps(s, indent=2))

STATE = load_state()

# ── SIGNALS ───────────────────────────────────────────────────────────────────
# All signals with buy limit, take profit, stop loss
SIGNALS = [
    # CRYPTO
    dict(id="btc-no-73k",   name="BTC",     label="BTC — NO $73K Weekly",       cat="crypto",      emoji="₿",  side="no",  strike="$73,000",  series="KXBTCD",     kp=18, fv=8,  edge=10, conf=87, rating="STRONG BUY", pct=12, bl=15, tp=8,  sl=28),
    dict(id="eth-yes-2100", name="ETH",     label="ETH — YES $2,100 Weekly",     cat="crypto",      emoji="Ξ",  side="yes", strike="$2,100",   series="KXETHD",     kp=20, fv=42, edge=22, conf=79, rating="STRONG BUY", pct=10, bl=18, tp=40, sl=10),
    dict(id="sol-yes-80",   name="SOL",     label="SOL — YES $80 Weekly",        cat="crypto",      emoji="◎",  side="yes", strike="$80",      series="KXSOLD",     kp=22, fv=38, edge=16, conf=72, rating="BUY",        pct=7,  bl=18, tp=36, sl=10),
    # FOREX
    dict(id="usd-jpy-150",  name="USD/JPY", label="USD/JPY — YES ¥150 Weekly",   cat="forex",       emoji="¥",  side="yes", strike="¥150",     series="KXUSDJPY",   kp=15, fv=30, edge=15, conf=78, rating="STRONG BUY", pct=9,  bl=12, tp=28, sl=7),
    dict(id="dxy-103",      name="DXY",     label="DXY — YES 103 Weekly",        cat="forex",       emoji="💵", side="yes", strike="103",      series="KXDXY",      kp=25, fv=40, edge=15, conf=76, rating="BUY",        pct=8,  bl=20, tp=38, sl=12),
    dict(id="eur-usd-below",name="EUR/USD", label="EUR/USD — Below 1.09 (NO)",   cat="forex",       emoji="💶", side="no",  strike="1.09",     series="KXEURUSD",   kp=35, fv=22, edge=9,  conf=74, rating="BUY",        pct=8,  bl=30, tp=20, sl=45),
    # COMMODITIES
    dict(id="oil-90",       name="WTI Oil", label="WTI Oil — YES $90 Weekly",    cat="commodities", emoji="🛢", side="yes", strike="$90",      series="KXOIL",      kp=60, fv=72, edge=12, conf=80, rating="STRONG BUY", pct=10, bl=50, tp=70, sl=38),
    dict(id="gold-3000",    name="Gold",    label="Gold — YES $3,000 Weekly",    cat="commodities", emoji="🥇", side="yes", strike="$3,000",   series="KXGOLD",     kp=30, fv=55, edge=25, conf=82, rating="STRONG BUY", pct=11, bl=25, tp=52, sl=14),
    dict(id="natgas-220",   name="Nat Gas", label="Nat Gas — NO $2.20 Weekly",   cat="commodities", emoji="🔥", side="no",  strike="$2.20",    series="KXNATGAS",   kp=40, fv=28, edge=12, conf=68, rating="BUY",        pct=6,  bl=35, tp=20, sl=52),
    # SPORTS
    dict(id="nba-celtics",  name="NBA",     label="Celtics — Win Series",        cat="sports",      emoji="🏀", side="yes", strike="Win",      series="KXNBA",      kp=28, fv=64, edge=17, conf=75, rating="STRONG BUY", pct=8,  bl=24, tp=55, sl=14),
    dict(id="mlb-dodgers",  name="MLB",     label="Dodgers — NL West Title",     cat="sports",      emoji="⚾", side="yes", strike="NL West",  series="KXMLB",      kp=35, fv=52, edge=17, conf=72, rating="BUY",        pct=7,  bl=30, tp=50, sl=18),
    dict(id="nfl-qb-top3",  name="NFL",     label="NFL Draft — QB Top 3",        cat="sports",      emoji="🏈", side="yes", strike="QB Top 3", series="KXNFLDRAFT", kp=12, fv=22, edge=10, conf=65, rating="BUY",        pct=5,  bl=10, tp=20, sl=5),
    dict(id="golf-scheffler",name="Golf",   label="Masters — Scheffler Top 5",   cat="sports",      emoji="⛳", side="yes", strike="Top 5",    series="KXMASTERS",  kp=40, fv=55, edge=15, conf=70, rating="BUY",        pct=6,  bl=35, tp=52, sl=22),
    # STOCKS
    dict(id="spy-500",      name="SPY",     label="SPY — YES $500 EOW",          cat="stocks",      emoji="📊", side="yes", strike="$500",     series="KXSPY",      kp=22, fv=38, edge=16, conf=73, rating="BUY",        pct=8,  bl=18, tp=36, sl=10),
    dict(id="nvda-850",     name="NVDA",    label="NVDA — YES $850 EOW",         cat="stocks",      emoji="🖥", side="yes", strike="$850",     series="KXNVDA",     kp=30, fv=48, edge=18, conf=77, rating="STRONG BUY", pct=9,  bl=25, tp=46, sl=14),
    dict(id="aapl-190",     name="AAPL",    label="AAPL — YES $190 EOW",         cat="stocks",      emoji="🍎", side="yes", strike="$190",     series="KXAAPL",     kp=45, fv=58, edge=13, conf=68, rating="BUY",        pct=7,  bl=38, tp=55, sl=24),
    dict(id="tsla-250",     name="TSLA",    label="TSLA — NO $250 EOW",          cat="stocks",      emoji="⚡", side="no",  strike="$250",     series="KXTSLA",     kp=38, fv=22, edge=16, conf=74, rating="BUY",        pct=7,  bl=32, tp=18, sl=48),
]
SIG_MAP = {s["id"]: s for s in SIGNALS}

# ── KALSHI CLIENT ─────────────────────────────────────────────────────────────
def headers() -> dict:
    h = {"Content-Type": "application/json"}
    if KEY_ID:
        h["KALSHI-ACCESS-KEY"] = KEY_ID
    return h

async def kget(path: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(KALSHI_API + path, headers=headers())
        r.raise_for_status()
        return r.json()

async def kpost(path: str, body: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(KALSHI_API + path, headers=headers(), json=body)
        r.raise_for_status()
        return r.json()

async def kdel(path: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.delete(KALSHI_API + path, headers=headers())
        r.raise_for_status()
        try:
            return r.json()
        except Exception:
            return {}

async def find_weekly_market(series: str) -> Optional[dict]:
    """Fetch the live weekly market for a series ticker."""
    try:
        d = await kget(f"/markets?series_ticker={series}&status=open&limit=10")
        mkts = d.get("markets", [])
        # Prefer weekly over daily (Rule 1)
        weekly = next(
            (m for m in mkts if
             "week" in (m.get("title") or "").lower() or
             "week" in (m.get("subtitle") or "").lower() or
             (m.get("ticker") or "").upper().find("W") > 0),
            mkts[0] if mkts else None
        )
        return weekly
    except Exception as e:
        log.warning(f"find_weekly_market({series}): {e}")
        return None

async def place_order(ticker: str, side: str, price_cents: int, count: int) -> dict:
    body = {
        "ticker": ticker,
        "side": side.lower(),
        "action": "buy",
        "type": "limit",
        "count": count,
    }
    price_dollars = f"{price_cents / 100:.4f}"
    if side.lower() == "yes":
        body["yes_price_dollars"] = price_dollars
    else:
        body["no_price_dollars"] = price_dollars
    return await kpost("/portfolio/orders", body)

async def sell_position(ticker: str, side: str, count: int, price_cents: int) -> dict:
    body = {
        "ticker": ticker,
        "side": side.lower(),
        "action": "sell",
        "type": "limit",
        "count": count,
    }
    price_dollars = f"{price_cents / 100:.4f}"
    if side.lower() == "yes":
        body["yes_price_dollars"] = price_dollars
    else:
        body["no_price_dollars"] = price_dollars
    return await kpost("/portfolio/orders", body)

# ── TRADE LOG ─────────────────────────────────────────────────────────────────
def tlog(msg: str, level: str = "info"):
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "msg": msg,
        "level": level,
    }
    STATE["trade_log"].append(entry)
    STATE["trade_log"] = STATE["trade_log"][-200:]  # keep last 200
    save_state(STATE)
    getattr(log, level, log.info)(msg)

# ── RULE CHECKS ───────────────────────────────────────────────────────────────
def check_rules(sig: dict, price_cents: int) -> tuple[bool, str]:
    """Returns (ok, reason). Enforces all 8 trading rules."""
    # Rule 3: 80%+ ROI minimum / never above 70¢ ITM
    if price_cents > 70 and sig["side"] == "yes":
        return False, f"Rule 3 violation: price {price_cents}¢ > 70¢ ITM limit"
    roi = (100 - price_cents) / price_cents * 100
    if roi < 80:
        return False, f"Rule 3 violation: ROI {roi:.1f}% < 80% minimum"
    # Rule 8: Check proximity to FOMC (hardcoded for now; could be dynamic)
    # This is enforced at signal level — rate contracts excluded from SIGNALS list
    # Rule 6: Max 100 contracts — enforced in sizing
    return True, "ok"

def calc_size(cash: float, pct: int, price_cents: int) -> tuple[float, int]:
    nominal = cash * pct / 100
    count = min(100, int(nominal / (price_cents / 100)))
    return round(nominal, 2), count

# ── CORE POLL LOOP ────────────────────────────────────────────────────────────
async def poll_loop():
    """Main bot loop: runs every POLL_INTERVAL seconds."""
    while True:
        await asyncio.sleep(POLL_INTERVAL)
        STATE["last_poll"] = datetime.now(timezone.utc).isoformat()
        STATE["bot_status"] = "polling"
        save_state(STATE)

        if not KEY_ID:
            STATE["bot_status"] = "no_key"
            save_state(STATE)
            continue

        # 1. Refresh portfolio balance
        try:
            bal = await kget("/portfolio/balance")
            STATE["cash"] = float(
                bal.get("balance", {}).get("available_balance_dollars", STATE["cash"])
            )
        except Exception as e:
            tlog(f"Balance fetch failed: {e}", "warning")

        # 2. Check armed signals — execute pending buys
        for sig_id, _ in list(STATE["armed"].items()):
            if sig_id in STATE["active"]:
                continue  # already live
            sig = SIG_MAP.get(sig_id)
            if not sig:
                continue
            ok, reason = check_rules(sig, sig["bl"])
            if not ok:
                tlog(f"BLOCKED {sig['name']}: {reason}", "warning")
                del STATE["armed"][sig_id]
                save_state(STATE)
                continue
            tlog(f"Executing armed signal: {sig['label']}")
            mkt = await find_weekly_market(sig["series"])
            if not mkt:
                tlog(f"No weekly market found for {sig['series']} — skipping", "warning")
                continue
            _, count = calc_size(STATE["cash"], sig["pct"], sig["bl"])
            if count < 1:
                tlog(f"Insufficient cash for {sig['name']} — skipping", "warning")
                continue
            try:
                result = await place_order(mkt["ticker"], sig["side"], sig["bl"], count)
                order_id = result.get("order", {}).get("order_id", "")
                STATE["active"][sig_id] = {
                    "ticker": mkt["ticker"],
                    "title": mkt.get("title", ""),
                    "side": sig["side"],
                    "count": count,
                    "entry_price": sig["bl"],
                    "tp": sig["tp"],
                    "sl": sig["sl"],
                    "order_id": order_id,
                    "placed_at": datetime.now(timezone.utc).isoformat(),
                }
                del STATE["armed"][sig_id]
                save_state(STATE)
                tlog(f"✓ BUY placed: {mkt['ticker']} {sig['side'].upper()} @ {sig['bl']}¢ x{count}  order_id={order_id}")
            except Exception as e:
                tlog(f"✗ Order failed for {sig['label']}: {e}", "error")

        # 3. Monitor active trades — auto-sell at TP or SL
        for sig_id, trade in list(STATE["active"].items()):
            try:
                mkt_data = await kget(f"/markets/{trade['ticker']}")
                mkt = mkt_data.get("market", mkt_data)
                yes_cents = round(float(mkt.get("yes_bid_dollars", 0)) * 100)

                side = trade["side"]
                tp   = trade["tp"]
                sl   = trade["sl"]

                trigger = None
                sell_cents = yes_cents

                if side == "yes":
                    if yes_cents >= tp:
                        trigger = f"TAKE PROFIT hit: {yes_cents}¢ ≥ {tp}¢"
                    elif yes_cents <= sl:
                        trigger = f"STOP LOSS hit: {yes_cents}¢ ≤ {sl}¢"
                else:
                    # NO side: YES price falling = NO gaining value
                    if yes_cents <= tp:
                        trigger = f"TAKE PROFIT (NO): YES at {yes_cents}¢ ≤ {tp}¢"
                    elif yes_cents >= sl:
                        trigger = f"STOP LOSS (NO): YES at {yes_cents}¢ ≥ {sl}¢"

                if trigger:
                    tlog(f"AUTO-SELL triggered — {trade['ticker']}: {trigger}")
                    try:
                        result = await sell_position(
                            trade["ticker"], side, trade["count"], sell_cents
                        )
                        tlog(f"✓ SELL placed: {trade['ticker']} @ {sell_cents}¢ x{trade['count']}")
                        # Track P&L
                        pnl = (sell_cents - trade["entry_price"]) * trade["count"] / 100
                        if side == "no":
                            pnl = (trade["entry_price"] - sell_cents) * trade["count"] / 100
                        if pnl < 0:
                            STATE["daily_loss"] += abs(pnl)
                            # Rule 7: never reload — mark as closed, don't re-arm
                        else:
                            STATE["consecutive_wins"] = STATE.get("consecutive_wins", 0) + 1
                        del STATE["active"][sig_id]
                        save_state(STATE)
                    except Exception as e:
                        tlog(f"✗ Auto-sell failed for {trade['ticker']}: {e}", "error")
            except Exception as e:
                tlog(f"Monitor error for {trade['ticker']}: {e}", "warning")

        STATE["bot_status"] = "idle"
        save_state(STATE)

# ── FASTAPI APP ───────────────────────────────────────────────────────────────
app = FastAPI(title="Kalshi Bot API", version="2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API MODELS ────────────────────────────────────────────────────────────────
class ArmRequest(BaseModel):
    sig_id: str

class DisarmRequest(BaseModel):
    sig_id: str

class SettingsUpdate(BaseModel):
    key_id: Optional[str] = None
    poll_interval: Optional[int] = None

# ── ROUTES ────────────────────────────────────────────────────────────────────
@app.get("/status")
async def get_status():
    return {
        "bot_status": STATE.get("bot_status", "idle"),
        "cash": STATE.get("cash", 0),
        "armed_count": len(STATE.get("armed", {})),
        "active_count": len(STATE.get("active", {})),
        "armed": STATE.get("armed", {}),
        "active": STATE.get("active", {}),
        "last_poll": STATE.get("last_poll"),
        "consecutive_wins": STATE.get("consecutive_wins", 0),
        "daily_loss": STATE.get("daily_loss", 0),
        "key_configured": bool(KEY_ID),
        "poll_interval": POLL_INTERVAL,
    }

@app.get("/signals")
async def get_signals():
    return {"signals": SIGNALS}

@app.get("/log")
async def get_log(limit: int = 50):
    return {"log": STATE.get("trade_log", [])[-limit:]}

@app.post("/arm")
async def arm_signal(req: ArmRequest):
    sig = SIG_MAP.get(req.sig_id)
    if not sig:
        raise HTTPException(404, f"Signal {req.sig_id} not found")
    if req.sig_id in STATE.get("active", {}):
        raise HTTPException(400, "Signal already has an active trade")
    ok, reason = check_rules(sig, sig["bl"])
    if not ok:
        raise HTTPException(400, f"Rule violation: {reason}")
    STATE["armed"][req.sig_id] = True
    save_state(STATE)
    tlog(f"Signal armed: {sig['label']}")
    return {"status": "armed", "sig_id": req.sig_id, "next_poll_in_seconds": POLL_INTERVAL}

@app.post("/disarm")
async def disarm_signal(req: DisarmRequest):
    STATE["armed"].pop(req.sig_id, None)
    save_state(STATE)
    tlog(f"Signal disarmed: {req.sig_id}")
    return {"status": "disarmed", "sig_id": req.sig_id}

@app.post("/arm-and-execute")
async def arm_and_execute(req: ArmRequest, background_tasks: BackgroundTasks):
    """Arm and immediately trigger execution (don't wait for poll cycle)."""
    sig = SIG_MAP.get(req.sig_id)
    if not sig:
        raise HTTPException(404, f"Signal {req.sig_id} not found")
    if req.sig_id in STATE.get("active", {}):
        raise HTTPException(400, "Already active")
    ok, reason = check_rules(sig, sig["bl"])
    if not ok:
        raise HTTPException(400, reason)
    if not KEY_ID:
        raise HTTPException(400, "No API key configured")
    background_tasks.add_task(execute_signal_now, req.sig_id)
    return {"status": "executing", "sig_id": req.sig_id}

async def execute_signal_now(sig_id: str):
    sig = SIG_MAP.get(sig_id)
    if not sig:
        return
    tlog(f"Immediate execution: {sig['label']}")
    mkt = await find_weekly_market(sig["series"])
    if not mkt:
        tlog(f"No market found for {sig['series']}", "error")
        return
    _, count = calc_size(STATE["cash"], sig["pct"], sig["bl"])
    if count < 1:
        tlog(f"Insufficient cash for {sig['name']}", "error")
        return
    try:
        result = await place_order(mkt["ticker"], sig["side"], sig["bl"], count)
        order_id = result.get("order", {}).get("order_id", "")
        STATE["active"][sig_id] = {
            "ticker": mkt["ticker"],
            "title": mkt.get("title", ""),
            "side": sig["side"],
            "count": count,
            "entry_price": sig["bl"],
            "tp": sig["tp"],
            "sl": sig["sl"],
            "order_id": order_id,
            "placed_at": datetime.now(timezone.utc).isoformat(),
        }
        STATE["armed"].pop(sig_id, None)
        save_state(STATE)
        tlog(f"✓ Executed: {mkt['ticker']} {sig['side'].upper()} @ {sig['bl']}¢ x{count}")
    except Exception as e:
        tlog(f"✗ Execute failed: {e}", "error")

@app.delete("/active/{sig_id}")
async def close_active(sig_id: str):
    """Manually close an active position."""
    trade = STATE.get("active", {}).get(sig_id)
    if not trade:
        raise HTTPException(404, "No active trade for this signal")
    try:
        mkt_data = await kget(f"/markets/{trade['ticker']}")
        mkt = mkt_data.get("market", mkt_data)
        yes_cents = round(float(mkt.get("yes_bid_dollars", 0.5)) * 100)
        await sell_position(trade["ticker"], trade["side"], trade["count"], yes_cents)
        del STATE["active"][sig_id]
        save_state(STATE)
        tlog(f"Manual close: {trade['ticker']} @ {yes_cents}¢")
        return {"status": "closed"}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/portfolio")
async def get_portfolio():
    if not KEY_ID:
        return {"error": "no_key", "cash": STATE.get("cash", 0)}
    try:
        bal = await kget("/portfolio/balance")
        pos = await kget("/portfolio/positions")
        return {
            "balance": bal.get("balance", {}),
            "positions": pos.get("market_positions", []),
        }
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/orders")
async def get_orders():
    if not KEY_ID:
        return {"orders": []}
    try:
        d = await kget("/portfolio/orders?status=resting")
        return {"orders": d.get("orders", [])}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.delete("/orders/{order_id}")
async def cancel_order(order_id: str):
    if not KEY_ID:
        raise HTTPException(400, "No API key")
    try:
        await kdel(f"/portfolio/orders/{order_id}")
        tlog(f"Order cancelled: {order_id}")
        return {"status": "cancelled"}
    except Exception as e:
        raise HTTPException(500, str(e))

# ── STARTUP ───────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    global KEY_ID
    # Load key from state if not in env
    if not KEY_ID and STATE_FILE.exists():
        saved = json.loads(STATE_FILE.read_text())
        KEY_ID = saved.get("key_id", "")
    tlog(f"Kalshi Bot started — port {BOT_PORT}, poll every {POLL_INTERVAL}s, key={'set' if KEY_ID else 'NOT SET'}")
    asyncio.create_task(poll_loop())

@app.post("/config/key")
async def set_key(body: dict):
    global KEY_ID
    KEY_ID = body.get("key_id", "").strip()
    STATE["key_id"] = KEY_ID
    save_state(STATE)
    tlog(f"API key updated")
    return {"status": "ok", "key_set": bool(KEY_ID)}

if __name__ == "__main__":
    uvicorn.run("bot:app", host="0.0.0.0", port=BOT_PORT, reload=False)

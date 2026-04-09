# Kalshi Trading Bot + Dashboard

A 24/7 autonomous trading system for Kalshi prediction markets.
The bot runs server-side — orders execute and auto-sell fires **even when your browser is closed**.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Dashboard (index.html)                                  │
│  Opens in any browser — read-only when bot is running   │
│  Arms signals → bot handles everything else             │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP (REST API)
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Bot (bot.py) — runs 24/7 on your server                │
│  • Finds weekly Kalshi tickers automatically            │
│  • Places limit orders at pre-set buy prices            │
│  • Polls every 60s — auto-sells at TP or SL             │
│  • Enforces all 8 trading rules                         │
│  • Logs every action to bot.log + REST API              │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTPS (Kalshi REST API)
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Kalshi Exchange — api.elections.kalshi.com             │
└─────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Option A — Local (Mac / Linux / Windows WSL)

```bash
cd kalshi-bot/bot
pip install -r requirements.txt

# Set your Kalshi API key (from kalshi.com/profile/api-keys)
export KALSHI_KEY_ID="your-key-id-here"

# Start the bot
python bot.py
# Bot running at http://localhost:8765

# Open dashboard
open dashboard/index.html
# Enter http://localhost:8765 as the Bot URL
```

### Option B — Docker (local or any cloud)

```bash
cd kalshi-bot

# Create .env file
echo "KALSHI_KEY_ID=your-key-id-here" > .env

# Start
docker-compose up -d

# View logs
docker-compose logs -f

# Bot running at http://localhost:8765
```

### Option C — Cloud VM (runs 24/7, recommended)

**Cheapest options:** Hetzner CX11 (~$4/mo) · DigitalOcean Basic (~$6/mo) · Linode Nanode (~$5/mo)

```bash
# 1. SSH into your server
ssh ubuntu@your-server-ip

# 2. Install Python
sudo apt update && sudo apt install python3-pip -y

# 3. Upload bot files
scp -r kalshi-bot/bot/ ubuntu@your-server-ip:/opt/kalshi-bot/

# 4. Install deps
cd /opt/kalshi-bot
pip3 install -r requirements.txt

# 5. Edit the systemd service file
nano kalshi-bot.service
# Replace YOUR_KEY_ID_HERE with your actual key

# 6. Install as system service
sudo cp kalshi-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable kalshi-bot
sudo systemctl start kalshi-bot

# 7. Check status
sudo systemctl status kalshi-bot
sudo journalctl -u kalshi-bot -f

# Bot running at http://your-server-ip:8765
```

**Open firewall port 8765:**
```bash
sudo ufw allow 8765
```

**Optional — secure with nginx reverse proxy + HTTPS:**
```bash
sudo apt install nginx certbot python3-certbot-nginx -y
# Configure nginx to proxy port 8765 to your domain
# Then use https://yourbot.yourdomain.com in the dashboard
```

---

## Bot API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/status` | GET | Bot health, cash, active trades, last poll |
| `/signals` | GET | All 17 signals with targets |
| `/log` | GET | Trade log (last 100 entries) |
| `/arm` | POST | Queue a signal (executes next poll) |
| `/disarm` | POST | Remove signal from queue |
| `/arm-and-execute` | POST | Queue + execute immediately (background) |
| `/active/{sig_id}` | DELETE | Manually close a position |
| `/portfolio` | GET | Live Kalshi balance + positions |
| `/orders` | GET | Open resting orders |
| `/orders/{id}` | DELETE | Cancel an order |
| `/config/key` | POST | Update Kalshi API key |

---

## How Auto-Trading Works

1. **You arm a signal** from the dashboard → sent to bot via POST /arm-and-execute
2. **Bot finds the ticker** — calls Kalshi's public API to find the live weekly market
3. **Bot places limit order** at the pre-set buy limit price (e.g. 15¢)
4. **Order waits** in Kalshi's order book until filled (limit, not market)
5. **Bot polls every 60s** — checks the current YES price on that ticker
6. **Auto-sell fires** when:
   - YES price ≥ Take Profit target → sell for profit
   - YES price ≤ Stop Loss target → sell to cut loss
7. **All of this runs 24/7** on the server — your browser can be completely closed

---

## Signal Summary

| Signal | Side | Buy Limit | Take Profit | Stop Loss | Confidence |
|--------|------|-----------|-------------|-----------|------------|
| BTC NO $73K | NO | 15¢ | 8¢ | 28¢ | 87% STRONG BUY |
| ETH YES $2,100 | YES | 18¢ | 40¢ | 10¢ | 79% STRONG BUY |
| USD/JPY YES ¥150 | YES | 12¢ | 28¢ | 7¢ | 78% STRONG BUY |
| Gold YES $3,000 | YES | 25¢ | 52¢ | 14¢ | 82% STRONG BUY |
| WTI Oil YES $90 | YES | 50¢ | 70¢ | 38¢ | 80% STRONG BUY |
| NBA Celtics | YES | 24¢ | 55¢ | 14¢ | 75% STRONG BUY |
| NVDA YES $850 | YES | 25¢ | 46¢ | 14¢ | 77% STRONG BUY |
| ... | ... | ... | ... | ... | ... |

---

## Your 8 Trading Rules (bot enforces these)

1. Weekly contracts ONLY — daily contracts are blocked
2. Trap low, sell the reprice — limit orders only, never market
3. **80%+ ROI minimum** — never buy above 70¢ (blocked by bot)
4. YES = Long, NO = Short
5. Ping-Pong: highs → NO, lows → YES
6. Max 100 contracts per order (hard cap in bot)
7. **NEVER reload a losing trade** — bot marks closed positions, never re-arms
8. Check FOMC/CPI/geopolitics — rate contracts excluded from signal list

---

## Files

```
kalshi-bot/
├── bot/
│   ├── bot.py           ← Main trading bot (FastAPI server)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── state.json       ← Created at runtime (persists armed/active state)
├── dashboard/
│   └── index.html       ← Browser dashboard (talks to bot via API)
├── deploy/
│   └── kalshi-bot.service ← systemd service file
├── docker-compose.yml
└── README.md
```

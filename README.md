# LocalServe AI Bot — Hybrid Architecture

> **Node.js** handles webhook concurrency only.  
> **Python** handles all AI, logic, and business rules.

---

## Structure

```
localserve-hybrid/
├── webhook-gateway/      ← Node.js (1 file, ~80 lines)
│   ├── src/index.js      # Receive → verify → forward to Python
│   ├── package.json
│   └── .env.example
│
├── bot-engine/           ← Python (all the real work)
│   ├── main.py           # FastAPI server, /process endpoint
│   ├── src/
│   │   ├── config.py
│   │   ├── agents/
│   │   │   ├── orchestrator.py   # Routes messages
│   │   │   ├── nlp.py            # Claude Haiku intent extraction
│   │   │   ├── search.py         # Google Places search
│   │   │   └── formatter.py      # WhatsApp message formatting
│   │   └── utils/
│   │       ├── session.py        # Redis conversation memory
│   │       └── whatsapp.py       # Meta API sender
│   └── requirements.txt
│
├── start-dev.sh          ← Starts both services with one command
└── ARCHITECTURE.html     ← Visual architecture diagram
```

---

## Quick Start

### 1. Set up environment files

```bash
# Gateway
cp webhook-gateway/.env.example webhook-gateway/.env

# Bot engine
cp bot-engine/.env.example bot-engine/.env
# Fill in: WHATSAPP_TOKEN, WHATSAPP_PHONE_NUMBER_ID,
#          ANTHROPIC_API_KEY, GOOGLE_PLACES_API_KEY,
#          REDIS_URL, MONGODB_URI
```

### 2. Start both services

```bash
bash start-dev.sh
```

Or manually in two terminals:

```bash
# Terminal 1 — Python bot engine
cd bot-engine
pip install -r requirements.txt
python main.py          # starts on :8000

# Terminal 2 — Node.js gateway
cd webhook-gateway
npm install
npm run dev             # starts on :3000
```

### 3. Expose via ngrok

```bash
# Terminal 3
npx ngrok http 3000
# Copy the https URL
```

### 4. Register with Meta

1. developers.facebook.com → Your App → WhatsApp → Configuration
2. Callback URL: `https://your-ngrok-url/webhook`
3. Verify Token: `localserve_webhook_secret_2024`
4. Subscribe to: `messages`

---

## How they communicate

```
Meta WhatsApp
     │  POST /webhook
     ▼
Node.js :3000          ← public internet
  • Responds 200 in <5ms
  • Verifies signature
  • Rate limits
     │  POST /process
     ▼
Python :8000           ← internal only
  • NLP (Claude Haiku)
  • Search (Google Places)
  • Session (Redis)
  • Sends WhatsApp reply directly
```

---

## Deploy on Railway (2 services)

1. Push to GitHub (one repo, two folders)
2. Railway → New Project → Deploy from GitHub
3. **Service 1**: root = `webhook-gateway/`, start = `npm start`
4. **Service 2**: root = `bot-engine/`, start = `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Set `BOT_ENGINE_URL` in gateway to Railway internal URL of the Python service
6. Add all other env vars in Railway dashboard

---

## Monthly Cost at MVP Scale

| Service | Cost |
|---------|------|
| Railway (2 services) | ₹0 free tier |
| MongoDB Atlas M0 | ₹0 |
| Upstash Redis | ₹0 |
| Google Places API | ₹0 ($200 credit) |
| Claude Haiku | ~₹400 |
| WhatsApp Cloud API | ₹0 (1K free/mo) |
| **Total** | **~₹400/month** |

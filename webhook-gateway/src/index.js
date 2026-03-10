// webhook-gateway/src/index.js
// ─────────────────────────────────────────────────────────
//  LocalServe — Webhook Gateway (Node.js)
//  SOLE RESPONSIBILITY: receive Meta webhooks fast,
//  verify them, and forward to the Python bot engine.
//  ~80 lines. Do not add business logic here.
// ─────────────────────────────────────────────────────────

require('dotenv').config();
const express    = require('express');
const crypto     = require('crypto');
const axios      = require('axios');
const rateLimit  = require('express-rate-limit');

const app = express();
app.use(express.json());

const {
  WHATSAPP_VERIFY_TOKEN,
  WHATSAPP_APP_SECRET,
  BOT_ENGINE_URL = 'http://localhost:8000',
  PORT           = 3000,
} = process.env;

// ── Rate limit: 20 msgs/min per IP ──────────────────────
app.use('/webhook', rateLimit({
  windowMs: 60_000, max: 20,
  standardHeaders: true, legacyHeaders: false,
}));

// ── Health check ─────────────────────────────────────────
app.get('/', (_req, res) =>
  res.json({ status: 'ok', service: 'LocalServe Webhook Gateway', role: 'node-concurrency' })
);

// ── Webhook verification (Meta calls this on setup) ──────
app.get('/webhook', (req, res) => {
  const { 'hub.mode': mode, 'hub.verify_token': token, 'hub.challenge': challenge } = req.query;
  if (mode === 'subscribe' && token === WHATSAPP_VERIFY_TOKEN) {
    console.log('✅ Webhook verified by Meta');
    return res.status(200).send(challenge);
  }
  console.warn('❌ Webhook verification failed');
  res.sendStatus(403);
});

// ── Incoming messages ─────────────────────────────────────
app.post('/webhook', (req, res) => {
  // Step 1: respond to Meta IMMEDIATELY (must be < 200ms)
  res.sendStatus(200);

  // Step 2: verify signature (async, after response sent)
  if (!verifySignature(req)) {
    console.warn('Invalid Meta signature — dropping');
    return;
  }

  // Step 3: extract messages and forward to Python
  const body = req.body;
  if (body.object !== 'whatsapp_business_account') return;

  for (const entry of body.entry ?? []) {
    for (const change of entry.changes ?? []) {
      if (change.field !== 'messages') continue;
      const value = change.value;
      for (const message of value.messages ?? []) {
        forwardToPython(message, value.contacts?.[0] ?? {});
      }
    }
  }
});

// ── Forward to Python bot engine ─────────────────────────
async function forwardToPython(message, contact) {
  const payload = {
    phone:        message.from,
    message_id:   message.id,
    type:         message.type,
    text:         message.text?.body   ?? null,
    location:     message.location     ?? null,
    contact_name: contact?.profile?.name ?? null,
  };

  try {
    await axios.post(`${BOT_ENGINE_URL}/process`, payload, { timeout: 30_000 });
  } catch (err) {
    // Python may be slow or temporarily down — log and move on.
    // The user will get no reply this time, but Meta won't retry
    // (we already sent 200). Consider a dead-letter queue for Phase 2.
    const status = err.response?.status ?? 'no-response';
    console.error(`Python engine error [${status}] for ${payload.phone}: ${err.message}`);
  }
}

// ── HMAC-SHA256 signature check ───────────────────────────
function verifySignature(req) {
  if (!WHATSAPP_APP_SECRET) return true; // skip in dev
  const sig = req.headers['x-hub-signature-256'] ?? '';
  if (!sig.startsWith('sha256=')) return false;
  const expected = 'sha256=' + crypto
    .createHmac('sha256', WHATSAPP_APP_SECRET)
    .update(JSON.stringify(req.body))
    .digest('hex');
  return crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
}

app.listen(PORT, () => {
  console.log(`\n🟢 Webhook Gateway (Node.js) on :${PORT}`);
  console.log(`   Forwarding to Python engine → ${BOT_ENGINE_URL}/process`);
  console.log(`   Verify token: ${WHATSAPP_VERIFY_TOKEN ?? '(not set)'}\n`);
});

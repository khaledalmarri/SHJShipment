// Vercel function: the dashboard's chat goes through here to the SAER chat agent on SilkRunner.
// The API key stays on the server. Set these in Vercel, Project Settings, Environment Variables:
//   SILKRUNNER_API_KEY       Bearer key from Inception, Settings, Integrations (required)
//   SILKRUNNER_CHAT_FLOW_ID  id of the "SAER Chat Assistant" flow (required)
//   SILKRUNNER_BASE_URL      default https://ap.inceptionai.app
//   SAER_ACCESS_CODE         optional; when set, the page must be opened with ?code=<same value>
const readUp = async r => { const t = await r.text().catch(() => ''); let o = {}; try { o = JSON.parse(t) || {}; } catch {} o._detail = { content_type: r.headers.get('content-type'), server: r.headers.get('server'), body: t.replace(/\s+/g, ' ').slice(0, 300) }; return o; };
export const config = { runtime: 'edge' };

const json = (obj, status) =>
  new Response(JSON.stringify(obj), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });

export default async function handler(req) {
  if (req.method !== 'POST') return json({ error: 'Use POST.', code: 'method_not_allowed' }, 405);

  const key = process.env.SILKRUNNER_API_KEY;
  const flowId = Number(process.env.SILKRUNNER_CHAT_FLOW_ID);
  const base = (process.env.SILKRUNNER_BASE_URL || 'https://ap.inceptionai.app').replace(/\/+$/, '');
  if (!key || !flowId) return json({ error: 'Chat backend is not configured.', code: 'not_configured' }, 503);

  const code = process.env.SAER_ACCESS_CODE;
  if (code && req.headers.get('x-saer-code') !== code) return json({ error: 'Access code missing or wrong.', code: 'forbidden_code' }, 403);

  let body;
  try { body = await req.json(); } catch { return json({ error: 'Body is not JSON.', code: 'invalid_json' }, 400); }
  const message = String(body.message || '').trim().slice(0, 2000);
  if (!message) return json({ error: 'Empty message.', code: 'invalid_input' }, 400);
  const state = JSON.stringify(body.state ?? {}).slice(0, 14000);

  const payload = {
    message:
      'LIVE STATE OF THE SAER SIMULATION (synthetic data, generated in the browser):\n' + state +
      '\n\nDISPATCHER MESSAGE:\n' + message,
  };
  if (body.session_id) payload.session_id = String(body.session_id).slice(0, 200);
  else { payload.flow_id = flowId; payload.metadata = { source: 'saer-dashboard' }; }

  let up;
  try {
    up = await fetch(base + '/api/v1/external/conversations/', {   // trailing slash is required
      method: 'POST',
      headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(payload),
    });
  } catch {
    return json({ error: 'Could not reach SilkRunner.', code: 'upstream_unreachable' }, 502);
  }

  if (!up.ok || !up.body) {
    const uj = await readUp(up); const upCode = uj.code || null;
    const status = up.status === 429 ? 429 : up.status === 400 ? 400 : 502;
    const res = json({ error: 'SilkRunner answered ' + up.status + '.', code: upCode || 'upstream_' + up.status, detail: uj._detail }, status);
    const ra = up.headers.get('Retry-After');
    if (ra) res.headers.set('Retry-After', ra);
    return res;
  }

  // Pass the SSE stream straight through to the browser.
  const headers = { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache, no-transform' };
  for (const h of ['X-Session-ID', 'X-Issue-ID', 'X-Execution-ID']) { const v = up.headers.get(h); if (v) headers[h] = v; }
  return new Response(up.body, { headers });
}

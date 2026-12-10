// POST /api/decide: answers the SilkRunner review for a cycle. Body: { issue_id, decision_id, action, note, actor }
const readUp = async r => { const t = await r.text().catch(() => ''); let o = {}; try { o = JSON.parse(t) || {}; } catch {} o._detail = { content_type: r.headers.get('content-type'), server: r.headers.get('server'), body: t.replace(/\s+/g, ' ').slice(0, 300) }; return o; };
export const config = { runtime: 'edge' };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
const ACTIONS = new Set(['approve', 'reject', 'cancel', 'submit', 'confirm']);

export default async function handler(req) {
  if (req.method !== 'POST') return json({ error: 'Use POST.', code: 'method_not_allowed' }, 405);
  const key = process.env.SILKRUNNER_API_KEY;
  const base = (process.env.SILKRUNNER_BASE_URL || 'https://ap.inceptionai.app').replace(/\/+$/, '');
  if (!key) return json({ error: 'Not configured.', code: 'not_configured' }, 503);
  const code = process.env.SAER_ACCESS_CODE;
  if (code && req.headers.get('x-saer-code') !== code) return json({ error: 'Access code missing or wrong.', code: 'forbidden_code' }, 403);
  let b; try { b = await req.json(); } catch { return json({ error: 'Body is not JSON.', code: 'invalid_json' }, 400); }
  const issue = Number(b.issue_id), decision = Number(b.decision_id), action = String(b.action || '');
  if (!issue || !decision || !ACTIONS.has(action)) return json({ error: 'issue_id, decision_id and a valid action are required.', code: 'invalid_input' }, 400);
  const body = { action, actor: String(b.actor || 'SAER dashboard').slice(0, 120) };
  if (b.note) body.note = String(b.note).slice(0, 2000);
  let up;
  try {
    up = await fetch(`${base}/api/v1/external/issues/${issue}/hitl/${decision}/respond/`, {
      method: 'POST', headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
  } catch { return json({ error: 'Could not reach SilkRunner.', code: 'upstream_unreachable' }, 502); }
  const j = await readUp(up);
  if (!up.ok) return json({ error: j.error || 'SilkRunner answered ' + up.status + '.', code: j.code || 'upstream_' + up.status, detail: j._detail }, up.status === 400 ? 400 : up.status === 429 ? 429 : 502);
  return json(j);
}

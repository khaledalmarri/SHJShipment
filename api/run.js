// GET /api/run?issue=&exec=: status of one cycle, the review it waits on, and the plan JSON if one can be found.
const readUp = async r => { const t = await r.text().catch(() => ''); let o = {}; try { o = JSON.parse(t) || {}; } catch {} o._detail = { content_type: r.headers.get('content-type'), server: r.headers.get('server'), body: t.replace(/\s+/g, ' ').slice(0, 300) }; return o; };
export const config = { runtime: 'edge' };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });

function tryParse(s) {
  if (typeof s !== 'string' || (!s.includes('"plan"') && !s.includes('"at_risk"'))) return null;
  try { const o = JSON.parse(s); if (o && typeof o === 'object') return o; } catch {}
  const a = s.indexOf('{'), b = s.lastIndexOf('}');
  if (a >= 0 && b > a) { try { return JSON.parse(s.slice(a, b + 1)); } catch {} }
  return null;
}
// Collect every object that looks like the plan (has a plan or at_risk array), in document order.
function findAll(v, out, depth = 0) {
  if (v == null || depth > 12 || out.length > 50) return out;
  if (typeof v === 'string') { const p = tryParse(v); if (p) findAll(p, out, depth + 1); return out; }
  if (typeof v !== 'object') return out;
  if (Array.isArray(v.plan) || Array.isArray(v.at_risk)) { out.push(v); return out; }
  for (const k of Object.keys(v)) findAll(v[k], out, depth + 1);
  return out;
}
const trunc = (x, n) => (typeof x === 'string' ? x.slice(0, n) : x == null ? '' : JSON.stringify(x).slice(0, n));

export default async function handler(req) {
  const key = process.env.SILKRUNNER_API_KEY;
  const base = (process.env.SILKRUNNER_BASE_URL || 'https://ap.inceptionai.app').replace(/\/+$/, '');
  if (!key) return json({ error: 'Not configured.', code: 'not_configured' }, 503);
  const code = process.env.SAER_ACCESS_CODE;
  if (code && req.headers.get('x-saer-code') !== code) return json({ error: 'Access code missing or wrong.', code: 'forbidden_code' }, 403);
  const u = new URL(req.url), issue = Number(u.searchParams.get('issue')), exec = Number(u.searchParams.get('exec'));
  if (!issue || !exec) return json({ error: 'issue and exec are required.', code: 'invalid_parameter' }, 400);
  const h = { Authorization: 'Bearer ' + key };

  let ex, pend;
  try {
    [ex, pend] = await Promise.all([
      fetch(`${base}/api/v1/external/issues/${issue}/executions/${exec}/`, { headers: h }),
      fetch(`${base}/api/v1/external/issues/${issue}/hitl/pending/?execution_id=${exec}`, { headers: h }),
    ]);
  } catch { return json({ error: 'Could not reach SilkRunner.', code: 'upstream_unreachable' }, 502); }
  const e = await readUp(ex);
  if (!ex.ok) return json({ error: 'SilkRunner answered ' + ex.status + '.', code: e.code || 'upstream_' + ex.status, detail: e._detail }, ex.status === 429 ? 429 : 502);
  const p = pend.ok ? await pend.json().catch(() => ({})) : {};

  const pending = (p.decisions || []).map(d => ({
    decision_id: d.decision_id, decision_type: d.decision_type, node_name: d.node_name,
    message: trunc(d.message, 4000), allowed_actions: d.allowed_actions || [],
    context: trunc(d.ui_config && (d.ui_config.context || d.ui_config.message), 8000),
    review: d.ui_config && d.ui_config.review ? { round: d.ui_config.review.round, max: d.ui_config.review.max, reject_stops: d.ui_config.review.reject_stops } : null,
  }));

  const results = e.results || {};
  // Prefer the final content, then what the review shows, then the newest plan in the step record.
  const fromContent = findAll(results.content, []);
  const fromPending = findAll(p.decisions || [], []);
  const fromDetails = fromContent.length || fromPending.length ? [] : findAll(results.details, []);
  const proposal = fromContent[fromContent.length - 1] || fromPending[fromPending.length - 1] || fromDetails[fromDetails.length - 1] || null;

  return json({
    status: e.status, error_message: e.error_message || null,
    content: e.status === 'completed' ? (typeof results.content === 'string' ? results.content.slice(0, 60000) : results.content ?? null) : null,
    pending, proposal, tokens: { input: e.input_tokens || 0, output: e.output_tokens || 0 }, duration_seconds: e.duration_seconds ?? null,
  });
}

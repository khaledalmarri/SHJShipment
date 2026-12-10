// POST /api/plan: starts one SilkRunner decision cycle on the SAER Planning flow.
// Body: { cycle, state }  ->  { issue_id, execution_id }
// Env: SILKRUNNER_API_KEY, SILKRUNNER_PLAN_FLOW_ID, optional SILKRUNNER_PLAN_PROJECT_ID, SILKRUNNER_BASE_URL, SAER_ACCESS_CODE
const readUp = async r => { const t = await r.text().catch(() => ''); let o = {}; try { o = JSON.parse(t) || {}; } catch {} o._detail = { content_type: r.headers.get('content-type'), server: r.headers.get('server'), body: t.replace(/\s+/g, ' ').slice(0, 300) }; return o; };
export const config = { runtime: 'edge' };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });

export default async function handler(req) {
  if (req.method !== 'POST') return json({ error: 'Use POST.', code: 'method_not_allowed' }, 405);
  const key = process.env.SILKRUNNER_API_KEY, flowId = Number(process.env.SILKRUNNER_PLAN_FLOW_ID);
  const base = (process.env.SILKRUNNER_BASE_URL || 'https://ap.inceptionai.app').replace(/\/+$/, '');
  if (!key || !flowId) return json({ error: 'Planning is not configured.', code: 'not_configured' }, 503);
  const code = process.env.SAER_ACCESS_CODE;
  if (code && req.headers.get('x-saer-code') !== code) return json({ error: 'Access code missing or wrong.', code: 'forbidden_code' }, 403);

  let body; try { body = await req.json(); } catch { return json({ error: 'Body is not JSON.', code: 'invalid_json' }, 400); }
  const state = JSON.stringify(body.state ?? {});
  if (state.length > 60000) return json({ error: 'State too large.', code: 'invalid_input' }, 400);
  const cycle = Number(body.cycle) || 0;

  const description =
    'MODE: PLAN\n' +
    'LIVE STATE OF THE SAER SIMULATION (synthetic data, generated in the browser):\n' + state +
    '\n\nDISPATCHER MESSAGE:\nDecide every request and every at-risk shipment in this cycle. Choose only from the option_id values given. ' +
    'Return the JSON object described in your instructions and nothing else.';

  const payload = {
    data: [{ title: 'SAER cycle ' + cycle, description, external_id: 'saer-cycle-' + Date.now() + '-' + cycle }],
    flow_id: flowId,
    stream_deltas: false,
  };
  const pid = Number(process.env.SILKRUNNER_PLAN_PROJECT_ID);
  if (pid) payload.project_id = pid;

  let up;
  try {
    up = await fetch(base + '/api/v1/external/issues/', {
      method: 'POST',
      headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch { return json({ error: 'Could not reach SilkRunner.', code: 'upstream_unreachable' }, 502); }
  const j = await readUp(up);
  if (!up.ok) return json({ error: 'SilkRunner answered ' + up.status + '.', code: j.code || 'upstream_' + up.status, detail: j._detail }, up.status === 429 ? 429 : 502);
  const issue = (j.issues || [])[0] || {};
  if (!issue.issue_id || !issue.execution_id) return json({ error: 'Run did not start.', code: 'execution_start_failed' }, 502);
  return json({ issue_id: issue.issue_id, execution_id: issue.execution_id });
}

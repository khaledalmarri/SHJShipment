// GET /api/status: tells the dashboard which SilkRunner features are configured. Never returns secrets.
export const config = { runtime: 'edge' };
export default function handler() {
  const key = !!process.env.SILKRUNNER_API_KEY;
  return new Response(JSON.stringify({
    chat: key && !!Number(process.env.SILKRUNNER_CHAT_FLOW_ID),
    plan: key && !!Number(process.env.SILKRUNNER_PLAN_FLOW_ID),
    access_code: !!process.env.SAER_ACCESS_CODE,
  }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}

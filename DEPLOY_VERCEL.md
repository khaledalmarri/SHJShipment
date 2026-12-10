# SAER: deploy the simulator, the chat and the SilkRunner decision cycles on Vercel

Updated 9 December 2026.

| Part | Where | What it does |
| --- | --- | --- |
| Simulator, map, Orders, notifications, Start / Stop / Reset | index.html in the browser | Synthetic orders appear, trucks drive and deliver to a drop-off site. The simulator works out the options: trucks, departures, routes, arrival times and reroute savings. |
| Decisions | SilkRunner flow 5734 "SAER Planning", through api/plan.js, api/run.js, api/decide.js | In "SilkRunner" mode every cycle of new orders and delays goes to the flow, which chooses truck, departure and route, blocks or escalates, reroutes and drafts notices. The dashboard applies only what was approved. |
| Approval | SilkRunner review checkpoint on the Composer, answered from the Dispatch tab | Approve, Send back (with a comment the Composer acts on) or Cancel run. In Auto mode a cycle with no escalations is approved automatically. |
| Chat | SilkRunner flow 5735 "SAER Chat Assistant", through api/chat.js | Answers questions about the live state. |

Switch "Decisions by" in the header between SilkRunner and Local rules. Local rules is the old scripted planner and
is used automatically when SilkRunner planning is not configured or cannot be reached.

## Vercel settings (Project, Settings, Environment Variables, or `npx vercel env add NAME`)

| Name | Value |
| --- | --- |
| SILKRUNNER_API_KEY | API key from Inception, Settings, Integrations |
| SILKRUNNER_PLAN_FLOW_ID | 5734 |
| SILKRUNNER_CHAT_FLOW_ID | 5735 |
| SAER_ACCESS_CODE | optional password; open the site as https://<site>/?code=<password> |
| SILKRUNNER_BASE_URL | only if your instance is not https://ap.inceptionai.app |
| SILKRUNNER_PLAN_PROJECT_ID | optional; not needed, the cycle carries its own data |

After changing settings, run `npx vercel --prod` again.

## Before the first cycle

Update flow 5734 with inception/planning_update_prompt.md and approve the new version. The old instructions expect
raw travel times; the new ones choose from the simulator's numbered options.

## How a cycle runs

1. With Decisions by = SilkRunner and the simulation running, new orders wait as "Waiting for SilkRunner" and delayed
   shipments are flagged.
2. When there is something to decide (at most every 30 simulated minutes), the simulation pauses and up to 6 orders
   and 4 delayed shipments go to flow 5734 as one task titled "SAER cycle N".
3. The agents work [Likely 1 to 5 minutes]. When the Composer finishes, the review appears in the Dispatch tab with
   the proposed assignments, reroutes, escalations and a sample notice.
4. Approve: the flow completes, the dashboard reads the final JSON and applies it, and the simulation resumes.
   Send back: your comment goes to the Composer, which redoes the round. Cancel run: the orders return to the queue.
5. Every cycle is a normal task in Inception, so its audit trail and HITL history are there too.

## Not verified

- Tested end to end against a local mock of the SilkRunner API (issues, executions, hitl pending and respond),
  not against SilkRunner itself.
- Where the Composer's JSON appears while the review is open. The dashboard looks in the review's context, the
  final result and the step record. If it cannot find it, the review still shows SilkRunner's message and works.
- The Edge runtime on Vercel for these functions.

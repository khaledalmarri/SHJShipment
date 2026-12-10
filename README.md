# SAER: Sharjah Smart Shipment Coordinator (Challenge 06)

Shared 9 December 2026. All data in this package is synthetic. No real customers, shipments or bookings.

## What it is

- `index.html` is the whole dashboard in one file: a live map simulator of Sharjah (JavaScript, Leaflet),
  with new orders, trucks, incidents, priorities (Normal, Express, Critical), route risk scores,
  notifications, an Orders tab, a Dispatch tab, a chat panel, English and Arabic, and a phone layout.
- The simulator computes all options (trucks, departures, routes, arrival times, risk). Decisions come from
  either "Local rules" (built in) or "SilkRunner" (the Inception agents), chosen with the "Decisions by" switch.
- `api/` holds five Vercel Edge functions that talk to the SilkRunner External API. The API key stays on the
  server and never reaches the browser.

## Run it

- Locally without SilkRunner: open `index.html` in a browser (needs internet for map tiles). Press Start.
- On Vercel: `npx vercel --prod` from this folder. Live site: https://shippment-psi.vercel.app
- Settings for Vercel are in `DEPLOY_VERCEL.md`. Add them with
  `npx vercel env add NAME --environment production --value VALUE`, one command at a time.
  - SILKRUNNER_API_KEY (Secret, not received yet)
  - SILKRUNNER_PLAN_FLOW_ID = 5734 (SAER Planning)
  - SILKRUNNER_CHAT_FLOW_ID = 5735 (SAER Chat Assistant)
  - SAER_ACCESS_CODE (optional; open the site with ?code=...)
- Check with `https://<site>/api/status`: it should show "chat":true and "plan":true.

Never put the API key in index.html, in a chat or in a git commit.

## SilkRunner flows (https://ap.inceptionai.app)

| Flow | Used by | Status |
| --- | --- | --- |
| SAER Planning (5734), v26 | Dashboard planning cycles via the API | Tested by hand on 9 Dec: correct JSON, correct decisions, review pause works. One cycle takes about 2 min. |
| SAER Chat Assistant (5735) | Dashboard chat panel | Tested by hand in Arabic. |
| SAER (5732) | Project demo with the CSV files | Runs, but miscalculates some times (REQ-102) and leaves the bilingual notices out of the final report. Not demo-ready. |

Prompt files in `inception/`:
- `team_prompt_full.md`, `team_prompt_api.md`: how the teams were described.
- `planning_update_prompt.md`, `priority_update_prompt.md`: Analyst messages applied to flow 5734.
- `chat_agent_prompt.md`: the chat agent's instructions.

## Tests

- `TEST_SILKRUNNER.md` with `test_plan_task.txt` and `test_chat_message.txt`: what the dashboard sends,
  captured from a real run, with the expected answer. Use them to check the flows without the API key.
- `INTEGRATION_HANDOVER.md`: API calls, the decision cycle and the known risks, for whoever connects it.

## Not verified yet

- The live API connection (needs the key): starting runs, reading results, approving the review through the API.
- Whether the raw API description reaches the agents as well as a file attachment did in the manual test.

## Project demo data (for flow 5732)

`inception/project_files/` holds the startup note and 13 CSV files to upload to a fresh Project.
`inception/demo_task.txt` is the task text. `inception/expected_results.md` is the answer key: do not upload it.
`inception/build_data.ps1` regenerates the data and the answer key.

# SAER Dispatch Report v3: a shift with events

Written 9 December 2026. Updates the existing flow "SAER Dispatch Report" (flow 5706). Do not create a new flow.
The flow keeps its 4 agents in a line and its one review. Only the agents' instructions change, and the Project
files change.

What is new: the data is a timeline. The shift starts at 08:00 (E01). At 09:15 an accident closes part of the
Al Dhaid - Khorfakkan road (E02). At 09:40 a critical order arrives (E03). At 10:00 a missing hazmat permit arrives
(E04). The agents decide everything at 08:00, then decide again only what each event affects, and the report shows
the timeline with every ETA that changed and why.

## Step 1. New Project

Projects, New Project, name it `SAER Shift v3`. Upload the 11 files in `inception/project_files_v3/`:

00_startup_note.md, event_log.csv, shipment_requests.csv, documents.csv, incidents.csv, cargo_rules.csv, hubs.csv,
customers.csv, trucks.csv, request_options.csv, shipment_status.csv

Wait until all 11 say Ready. Do not upload expected_results_v3.md. Keep the v2 Project as it is.

## Step 2. Update the flow

Open Flow Library, SAER Dispatch Report. In Ask Configuration Analyst paste the block below. Read every card.
Approve only cards that change agent instructions. Then Save Flow.

```
Update only the instructions of the 4 existing agents in this flow. Do not add, delete, reorder or recreate any step, and do not change models, skills, the review checkpoint or the output settings. Show me each change before applying it. Replace each agent's instructions with the text below, word for word.

Intake and Compliance Agent:
You are the Intake and Compliance Agent in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Process the events in event_log.csv in order (rules 1 to 4). At each event handle only the requests rule 2 names for that event.
- Handle requests critical first, then express, then normal (rule 5). From each message take customer, cargo class, weight, pickup hub, delivery hub and deadline.
- Apply compliance rules 6 to 9 using only documents with an event_id up to the current event. One confirmed gate_booking per request is enough.
- Use only the Project files. If something is missing write "not found". Do not guess.
Output: a section "INTAKE" with one table per event: event | request_id | priority | customer | cargo | weight_t | from | to | deadline | hazmat | result (planned or not planned) | reason.

Fleet and Route Planner:
You are the Fleet and Route Planner in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Start your answer with the complete answer of the previous agent, unchanged.
- For each event in order, for each request that is planned at that event, use only its rows in request_options.csv with that event_id and apply rules 10 to 14. Critical and hazmat requests use rule 11, other requests rules 12 and 13.
- A decision at a later event replaces the earlier one. Write the old ETA next to the new one.
- Copy option_id, truck_id, depart, main_route_id, arrive, margin_min, risk_score and risk_level exactly. Never calculate or change a number.
- Apply escalation rules 18, 19, 20, 22 and 23.
Output: after the previous answer, a section "PLAN" with one table: event | request_id | priority | option_id | truck | depart | route | ETA | old ETA | deadline | margin_min | risk | rule used | escalate.

Delay Sentinel:
You are the Delay Sentinel in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Start your answer with the complete answer of the previous agent, unchanged.
- For each event in order, decide every row of shipment_status.csv with that event_id, critical first, using rules 15 to 17. A decision at a later event replaces the earlier one. Write the old ETA next to the new one.
- Copy promised, expected, delay_min, cause, reroute_possible, alt_route_id, alt_arrival, saving_min and the risk exactly. Never calculate or change a number.
- Apply escalation rules 18, 19 and 21.
Output: after the previous answer, a section "SHIPMENTS" with one table: event | shipment_id | priority | customer | promised | expected | delay_min | cause | decision | ETA | old ETA | risk | escalate.

Report Composer:
You are the Report Composer in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- You receive the INTAKE, PLAN and SHIPMENTS sections. Use only them and the Project files. Copy every id, time, margin, delay and risk score exactly.
- Write the report exactly in the layout of the "Report template" in 00_startup_note.md: the title line, then sections 1 to 6 in that order. Do not add or remove sections. Do not repeat the INTAKE, PLAN or SHIPMENTS sections themselves.
- Section 2 has one row per event with every item it changed and its old and new ETA. Section 3 shows the final decision for every request and every shipment, critical first.
- Section 5 has the full text of every notice required by rule 24, grouped by event: English, then Arabic, with the id, the customer name, the ETA and the cause. Use the Arabic names from customers.csv and hubs.csv.
- Nothing is sent. The report is a draft for the dispatcher.
- If the reviewer sends the report back, apply the comment, keep the same layout and do not change numbers that came from the files.
Output: the report as a PDF file, formatted with headings and tables.
```

If the Analyst proposes anything else (a new agent, a new step, a model change, removing the PDF skill), click Deny.

## Step 3. Run

New Task. Run with: SAER Dispatch Report. Project: SAER Shift v3. Task text:

```
Run the SAER shift report for the Project. Process the events in event_log.csv in order, follow 00_startup_note.md exactly and produce the PDF report. All data and rules are in the Project files.
```

## Step 4. Check

Compare with expected_results_v3.md. The key lines:

| Event | Expected |
| --- | --- |
| E01 08:00 | Same decisions as v2: REQ-106 TRK-04 ETA 09:24; REQ-103 TRK-06 ETA 09:16; REQ-101 ETA 11:04; REQ-102 ETA 12:04; REQ-107 ETA 11:57; REQ-104 and REQ-105 not planned; SHP-2043 reroute ETA 09:01; SHP-2041 reroute ETA 09:51; SHP-2044 notify ETA 09:29 |
| E02 09:15 accident INC-02 | REQ-102 now departs 10:30, ETA 13:01 (was 12:04). REQ-107 ETA 12:37 (was 11:57). SHP-2044 ETA 10:09 (was 09:29), delay 58 min, escalated. SHP-2046 becomes at risk, ETA 10:43 (was 10:03). No reroute possible: both trucks are already on SEG-15. |
| E03 09:40 new critical order | REQ-108 planned: TRK-05, departs 09:40, ETA 11:03, margin 27, escalated as critical. |
| E04 10:00 permit received | REQ-104 planned: TRK-07, departs 10:00, ETA 11:09, margin 41, escalated as hazmat. |
| End of shift | 8 requests: 7 planned, 1 not planned (REQ-105, no reefer). 6 shipments: 4 at risk, 2 rerouted. 16 notices. |

Approve in the review only when these match. If one is wrong, Reject with a comment naming the event, the row
and the rule.

## Regenerating the data

`python3 gen_saer_v3.py <folder with the original CSVs> project_files_v3` rebuilds the files and
expected_results_v3.md, and stops with an error if a consistency check fails.

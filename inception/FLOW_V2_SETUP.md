# SAER Dispatch Report v2: new flow, Project files and task prompt

Written 9 December 2026. A new flow, separate from SAER (5732), SAER Planning (5734) and SAER Chat Assistant (5735).
Do not change those three.

What it does: reads the Project files, decides every request and every shipment in progress (priority, truck,
route, ETA, risk, reroute, cause, escalation), writes English and Arabic notices, and produces one report in a
fixed layout, as a PDF. The dispatcher reviews it once at the end.

Why it is repeatable: every time, margin, delay and risk score is calculated in advance by gen_saer_v2.py and
stored in request_options.csv and shipment_status.csv. The agents only apply the rules and copy the numbers.

## Step 1. Create the Project (fresh one for every important run)

Projects, New Project, name it `SAER Report v2`. Upload the 10 files in `inception/project_files_v2/`:

00_startup_note.md, shipment_requests.csv, documents.csv, cargo_rules.csv, hubs.csv, customers.csv, trucks.csv,
incidents.csv, request_options.csv, shipment_status.csv

Do not upload expected_results_v2.md. Do not add a knowledge base. Project notes persist between runs, so use a
new Project (for example `SAER Report v2 Final`) for the run you show the judges.

## Step 2. Create the flow

Flow Library, AI Generate. Paste this, review the plan, build, validate:

```
Create a flow named "SAER Dispatch Report" with 4 agents in a straight line, no team and no Decision step. The agents work in English and write customer notices in English and Arabic.
Goal: from the Project files, produce one dispatcher report as a PDF with a decision for every shipment request and every shipment in progress.
1. Intake and Compliance Agent: reads shipment_requests.csv, documents.csv, cargo_rules.csv and hubs.csv and checks each request against rules 1 to 6 of 00_startup_note.md.
2. Fleet and Route Planner: chooses one option per planned request from request_options.csv using rules 7 to 11, and applies escalation rules 15 to 20.
3. Delay Sentinel: decides every shipment in shipment_status.csv using rules 12 to 14 and the escalation rules.
4. Report Composer: writes the final report in the exact layout of the Report template in 00_startup_note.md, including the English and Arabic customer notices, and outputs it as a PDF file.
Each agent starts its answer with the complete answer of the previous agent, unchanged, then adds its own section, so the Report Composer receives everything.
Human in the loop: only on the Report Composer, Review the result, at most 2 rounds. No other checkpoints.
General rules: use only the Project files. Never calculate or change a time, margin, delay or risk score: copy them from the files. When something is missing write "not found" and do not guess. Nothing is sent to customers.
```

AI Generate may build something different. Check before saving:
- 4 agent steps in a line, in the order above. No team, no Decision, no extra reviewer agent.
- Human in the loop: Review the result on the Report Composer only, maximum 2 rounds. Remove any other checkpoint.
- Report Composer, Output: a generated file, PDF, if the option is offered. If PDF is not offered, leave Output as
  text: the report still renders as formatted tables, and the run's PDF button exports it.
- Tools and Skills: empty. Knowledge: none.
- Then open each agent and compare its instructions with Step 3. Replace them with the text below where they differ.

## Step 3. Agent instructions

### 1. Intake and Compliance Agent
Role: Checks each new shipment request against the compliance rules.

```
You are the Intake and Compliance Agent in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Read shipment_requests.csv. Handle requests critical first, then express, then normal; within a priority, in request_id order (rule 1).
- For each request take from the message: customer_id, cargo class, weight in tonnes, pickup hub, delivery hub, deadline (rule 2). Use cargo_rules.csv for the truck type, the weight limit and hazmat.
- Apply rules 3 to 6 using cargo_rules.csv, documents.csv, hubs.csv and request_options.csv. One confirmed gate_booking per request is enough.
- Use only the Project files. If something is missing write "not found". Do not guess.
Output: a section titled "INTAKE" with one table: request_id | priority | customer | cargo | weight_t | from | to | deadline | hazmat | result (planned or not planned) | reason. Then one line: "Requests: N. To plan: N. Not planned: N."
```

### 2. Fleet and Route Planner
Role: Chooses the truck, departure and route for each request that passed compliance.

```
You are the Fleet and Route Planner in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Start your answer with the complete answer of the previous agent, unchanged.
- For each request marked planned, in the same order, look only at its rows in request_options.csv and apply rules 7 to 11. Critical and hazmat requests use rule 8. Other requests use rules 9 and 10.
- Copy option_id, truck_id, depart, main_route_id, arrive, margin_min, risk_score and risk_level exactly from the chosen row. Never calculate or change a number.
- Apply escalation rules 15, 16, 17, 19 and 20 and write every reason that applies.
Output: after the previous answer, a section titled "PLAN" with one table: request_id | priority | option_id | truck | depart | route | ETA | deadline | margin_min | risk | rule used | escalate. Not-planned requests appear with "not planned" and their reason.
```

### 3. Delay Sentinel
Role: Checks every shipment already on the road and decides reroutes and delay notices.

```
You are the Delay Sentinel in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- Start your answer with the complete answer of the previous agent, unchanged.
- For every row of shipment_status.csv, critical first, then express, then normal, apply rules 12 to 14.
- Copy promised, expected, delay_min, cause, alt_route_id, alt_arrival and saving_min exactly. Never calculate or change a number.
- Apply escalation rules 15, 16 and 18 and write every reason that applies.
Output: after the previous answer, a section titled "SHIPMENTS" with one table: shipment_id | priority | customer | promised | expected | delay_min | cause | decision | new ETA | saving_min | escalate.
```

### 4. Report Composer
Role: Writes the dispatcher report with all decisions and the bilingual customer notices.

```
You are the Report Composer in the "SAER Dispatch Report" flow. Follow 00_startup_note.md in the Project.
- You receive the INTAKE, PLAN and SHIPMENTS sections. Use only them and the Project files. Copy every id, time, margin, delay and risk score exactly.
- Write the report exactly in the layout of the "Report template" in 00_startup_note.md: the title line, then sections 1 to 7 in that order, with the tables and columns it names. Do not add or remove sections. Do not repeat the INTAKE, PLAN or SHIPMENTS sections themselves.
- Section 2 has one row for every request and every shipment in progress, critical first.
- Section 6 has the full text of every notice (rule 21): English, then Arabic, with the id, the customer name and the ETA. Use the Arabic names from customers.csv and hubs.csv.
- Nothing is sent. The report is a draft for the dispatcher.
- If the reviewer sends the report back, apply the comment, keep the same layout and do not change numbers that came from the files.
Output: the report as a PDF file, formatted with headings and tables.
```

## Step 4. Run it

New Task. Run with: SAER Dispatch Report. Project: SAER Report v2. Task text:

```
Run the SAER dispatch report for the scenario in the Project. Follow 00_startup_note.md exactly and produce the PDF report. All data and rules are in the Project files.
```

If the New Task page asks questions, the answers are in 00_startup_note.md: choose the option that matches it, or
type "As written in 00_startup_note.md".

## Step 5. Check the result

Compare with expected_results_v2.md. The key lines:

| Item | Expected |
| --- | --- |
| REQ-106 critical | TRK-04, 08:00, ETA 09:24, margin 16, escalate: critical order, margin under 20 min |
| REQ-103 express, hazmat | TRK-06, 08:00, ETA 09:16, margin 124, escalate: hazmat cargo |
| REQ-101 | TRK-01, 09:30, ETA 11:04, margin 76 |
| REQ-102 | TRK-03, 09:30, ETA 12:04, margin 96 |
| REQ-107 | TRK-10, 09:30, ETA 11:57, margin 83 |
| REQ-105 express | not planned: no available reefer truck |
| REQ-104 | not planned: hazmat permit DOC-04 not received |
| SHP-2043 critical, hazmat | accident INC-01, +51 min, reroute RTE-SAIF-IND-B, new ETA 09:01, escalated |
| SHP-2041 express | accident INC-01, +36 min, reroute RTE-IND-SAJ-B, new ETA 09:51 |
| SHP-2044 | congestion, +18 min, keep route, notify, ETA 09:29 |
| SHP-2042, SHP-2045, SHP-2046 | on time, no action |
| Notices | 10, each in English and Arabic |

Approve in the review only when these match. If one is wrong, Reject with a comment naming the row and the rule.

## Regenerating the data

`python3 gen_saer_v2.py <folder with the original CSVs> project_files_v2 2026-12-10` rebuilds the files and
expected_results_v2.md and stops with an error if a consistency check fails.

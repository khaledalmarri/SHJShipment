# SilkRunner test without the API key

These two files hold exactly what the dashboard sends SilkRunner, captured from a real simulator run
(synthetic data). Paste them into the platform by hand and check the output against the expected result.

## Test 1: SAER Planning (flow 5734)

1. Open test_plan_task.txt, select all, copy.
2. In SilkRunner: Tasks, New Task. Title: SAER cycle 1. Paste the text as the description.
   Run with: SAER Planning (flow 5734, latest approved version). No project.
3. Start it. When it pauses on Review the result, take a screenshot of the review, then approve.
4. Copy the final output.

### Expected result (worked out from the flow's own rules)

Simulation time 08:50, 1 request, 3 at-risk shipments.

| Item | Expected decision | Escalate |
| --- | --- | --- |
| RQ-118 (normal, hazmat, permit valid, 17 t) | assign O1 (depart 08:50, arrive 10:05, risk 13) or O2 (depart 10:20, arrive 11:25, risk 4); see note | yes: hazmat |
| SHP-2041 (express, 50 min late) | reroute R7, saves 48, new arrival 10:21 | yes: delay over 45 min |
| SHP-2043 (critical, hazmat, 34 min late) | reroute R8, saves 36, new arrival 10:26 | yes: hazmat, critical |
| SHP-2044 (normal, 16 min late, no options) | notify | no |

Note on RQ-118: the risk rule says "at most 15 minutes slower than the fastest option" without defining fastest.
If fastest means earliest arrival the answer is O1; if it means shortest trip (total_min) the answer is O2.
Both are valid for the dashboard. Any other option (O3 to O6) is wrong.

Do not attach a Project, knowledge base or the CSV files to this run: the task text is the only data.

### What decides whether the dashboard will work

- The final output is ONE JSON object: {"cycle", "summary", "plan": [...], "at_risk": [...], "notices": [...]}.
  Text before or after it is tolerated; markdown tables instead of JSON are not.
- request_id / order_id and option_id are copied exactly (RQ-118, O1, SHP-2041, R7 ...).
- decision is "assign" or "block"; action is "reroute" or "notify".
- Every request and every at-risk item appears exactly once.
- Each notice has "en" and "ar" text.
- Also note how long the run took from start to the review pause.

## Test 2: SAER Chat Assistant (flow 5735)

1. Open test_chat_message.txt, copy all of it.
2. Start a conversation with SAER Chat Assistant (or a New Task run with flow 5735) and paste it.
3. Expected: a short answer that names what is waiting for approval, using only the ids in the state,
   and does not claim to approve, send or change anything.

# SAER Planning (flow 5734): instructions for SilkRunner decision cycles

Written 9 December 2026. In SilkRunner mode the dashboard sends flow 5734 one "cycle" at a time: the new orders
and the delayed shipments, each with numbered options that the simulator has already worked out (truck, departure,
route, arrival, margin, reroute savings). SilkRunner decides; the dashboard applies exactly what was approved.

Paste the block into Ask Configuration Analyst on flow 5734 and read every card before approving. Then approve
the new version.

```text
Update only the instructions of these existing steps. Do not add, delete or reorder any step, and do not change models, tools or the review checkpoint. Show me each change before applying it.

1. Planning Team Coordinator: The input starts with "MODE: PLAN" and holds one JSON snapshot with "requests" and "at_risk". Send the requests to the Intake and Compliance Agent, the ready requests to the Fleet and Slot Planner, and "at_risk" to the Delay Sentinel. Pass their answers to the Composer unchanged. Never invent requests, options or times.

2. Intake and Compliance Agent: For each item in "requests", in request_id order: blocked if weight_t is above weight_limit_t; blocked if hazmat is true and hazmat_permit is not "valid"; blocked if gate_booking is not "confirmed" or "not required"; blocked with reason "no truck" if options is empty. Otherwise ready. Use only the snapshot.

3. Fleet and Slot Planner: For each ready request choose exactly one option_id from that request's options. Never choose two options with the same truck in one cycle. Among options with margin_min of 0 or more, find the smallest total_min, then choose the option with the earliest depart whose total_min is at most 4 above it. If no option has margin_min of 0 or more, choose the earliest arrive and mark it "missed deadline". Copy truck, depart, arrive and margin_min from the chosen option. Never compute or invent times.

4. Delay Sentinel: For each item in "at_risk": if an option has saves_min of 4 or more, choose the one with the largest saves_min and action "reroute"; otherwise action "notify". Copy new_arrival and saves_min from the option.

5. Report and Notices Composer: Answer with one JSON object and nothing else:
{"cycle":0,"summary":"one sentence","plan":[{"request_id":"","decision":"assign or block","option_id":null,"truck":null,"depart":null,"arrive":null,"margin_min":null,"reason":"","escalate":null}],"at_risk":[{"order_id":"","action":"reroute or notify","option_id":null,"saves_min":null,"new_arrival":null,"reason":"","escalate":null}],"notices":[{"ref":"","type":"confirmation, delay or blocked","en":"","ar":""}]}
Include every request and every at_risk item exactly once. "escalate" holds the reason as text or null: any hazmat request, any margin under 20 minutes, any missed deadline, any at-risk delay over 45 minutes or with hazmat cargo, every blocked request. Write one notice per request and per at-risk shipment, in English and Gulf-friendly Arabic, at most three sentences each, with the id and the arrival time. When the reviewer sends the result back, apply the reviewer's comment and keep the same format.
```

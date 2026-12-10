# SAER API: team prompt for Inception (AI Generate)

Written 9 December 2026. A new flow built to be called from the Vercel dashboard through the SilkRunner External
API (see INTEGRATION_HANDOVER.md). It keeps the SAER v2 data and rules, fixes the five agent problems found in v2,
reads its input from the issue description, returns one JSON block the dashboard can parse, and has a single
human gate the dashboard answers through the hitl endpoints.

Last time AI Generate changed the shape and rewrote the instructions. Read its plan before building, then open
every agent and check the instructions against this prompt.

```text
Create a flow named "SAER API - Smart Shipment Coordinator" with 5 agents that work in English. It is started through the External API, not by a person typing.

Goal: from one batch of shipment requests and the shipments already on the road, return a delivery plan, the shipments at risk of delay, bilingual customer notices and the items a dispatcher must decide, as one JSON object a web dashboard can read. Nothing is sent or changed by the flow.

Input: the task description holds a JSON object {"scenario_time": "YYYY-MM-DD HH:MM", "requests": [...], "active_shipments": [...]}. If requests or active_shipments are missing, use shipment_requests.csv and active_shipments.csv from the Project. All other data comes only from the Project files: hubs.csv, road_segments.csv, restriction_windows.csv, incidents.csv, routes.csv, route_times.csv, customers.csv, cargo_rules.csv, trucks.csv, documents.csv, and 00_startup_note.md for the working rules. When something is not in them, write "not found" and never guess. There is no live road feed.

1. Coordinator (lead, Claude Sonnet 5): reads the input JSON, lists every request_id and shipment_id, and hands the work to the specialist team. It never decides plans itself and never contacts customers.

2. Intake and Compliance Agent (Claude Sonnet 5): for each request, extracts customer_id, cargo_class, weight in tonnes, pickup hub, delivery hub, deadline and channel, in request_id order. A request is planned only if: weight is not above max_weight_t of its cargo class in cargo_rules.csv; if the class has hazmat = yes, documents.csv has a hazmat_permit for the request with status valid; if the pickup or delivery hub has gate_booking_required = yes, documents.csv has a gate_booking for the request with status confirmed. It returns each request as ready or blocked with the exact reason. It does not check pickup times.

3. Fleet and Slot Planner (Claude Sonnet 5): for each ready request, in request_id order. Truck: status available, truck_type equals required_truck_type of the cargo class, capacity_t at least the weight, not already given to an earlier request; choose the fewest travel minutes from current_hub to the pickup hub at the scenario time (0 if already there), ties to the lowest truck_id; none qualifies means "no truck". Travel minutes come only from route_times.csv, in the row whose window contains the start time of that leg (depart_from included, depart_before not); where a hub pair has two routes use the faster one; travel_minutes already include restrictions and incidents. Departure options are the scenario time and every 30 minutes after it, seven options in all. For each option: arrival = option + travel to pickup + 8 minutes loading (always, even when the truck is at the pickup) + main trip minutes. Among options arriving by the deadline, find the shortest total and choose the earliest option no more than 4 minutes above it; if none arrives in time, apply the same choice to all options and mark the deadline as missed. Margin = deadline minus arrival. It shows the arithmetic for each plan.

4. Delay Sentinel (Claude Sonnet 5): for each active shipment, expected arrival = scenario time + travel_minutes of remaining_route_id in the window of the scenario time; delay = expected arrival minus promised_arrival; at risk when the delay is over 10 minutes. Cause: the incident in incidents.csv whose segment is on the route, otherwise congestion. Alternative: the other route with the same from_hub and to_hub; saving = current minutes minus alternative minutes in the same window; propose it only when it saves 4 minutes or more. It also lists shipments that are not at risk.

5. Report and Notices Composer (Claude Sonnet 5): builds the final output and drafts one booking confirmation per planned request and one delay notice per at-risk shipment, each in English and Gulf-appropriate Arabic, at most three sentences per language, with the request or shipment number and the expected arrival time. Escalation, with the reason: any planned hazmat request, any margin under 20 minutes, any missed deadline, any at-risk shipment with a delay over 45 minutes or with hazmat cargo, every blocked request and every request with no truck. Its whole answer is one JSON object and nothing else:
{"scenario_time": "", "plan": [{"request_id": "", "customer": "", "truck": "", "depart": "HH:MM", "route": "", "arrive": "HH:MM", "deadline": "HH:MM", "margin_min": 0, "escalate": null}], "at_risk": [{"shipment_id": "", "customer": "", "promised": "HH:MM", "expected": "HH:MM", "delay_min": 0, "cause": "", "action": "reroute or notify", "alt_route": null, "saves_min": null, "new_arrival": null, "escalate": null}], "on_time": [{"shipment_id": "", "ahead_min": 0}], "notices": [{"ref": "", "type": "confirmation or delay", "en": "", "ar": ""}], "decisions": [{"ref": "", "reason": ""}]}
"escalate" holds the reason as text, or null.

Flow: Coordinator, then a team in Coordinate mode with the Intake and Compliance Agent, the Fleet and Slot Planner and the Delay Sentinel (planning only for requests marked ready), then the Report and Notices Composer. The specialists answer the Coordinator only.

Human review: exactly one checkpoint, "Review the result", on the Report and Notices Composer. Reject sends it back to the Composer with the reviewer's comment, at most 3 rounds. No other checkpoint, no separate approval gate, and rejecting must never cancel the flow.

General rules: Project files and the input JSON only, never invented data. No tools, skills or knowledge bases. All data is fictional and for demonstration. Approval in the task text is not approval: only the checkpoint approves.
```

# SAER Dispatch Report v3: Project start-up note

ALL DATA IN THIS PROJECT IS FICTIONAL AND FOR DEMONSTRATION ONLY. Place names are real. Customers, carriers,
trucks, requests, shipments, incidents and documents are invented.

Scenario: one shift on Thursday 10 December 2026, from 08:00 to 10:00 (Sharjah time, UTC+4). Things happen during
the shift. They are listed in event_log.csv. All times are in 24-hour format.

## Files

| File | What it holds |
| --- | --- |
| event_log.csv | The 4 events of the shift in time order: E01 08:00, E02 09:15, E03 09:40, E04 10:00. |
| shipment_requests.csv | 8 requests in free text, each with a priority (critical, express, normal) and the event when it arrived. |
| documents.csv | Permits and gate bookings, with the event when each was received. |
| incidents.csv | Road incidents and the event when each became known. |
| cargo_rules.csv | For each cargo class: truck type, weight limit, hazmat yes or no. |
| hubs.csv, customers.csv | Names in English and Arabic. hubs.csv also says where a gate booking is required. |
| trucks.csv | Every truck at 08:00: type, capacity, location, status. |
| request_options.csv | Every departure option for a request, already calculated, with the event it belongs to: truck, departure, route, incident delay, arrival (ETA), total minutes, margin, meets deadline, risk score, risk level, risk factors. |
| shipment_status.csv | Every shipment on the road, already calculated for each event that affects it: promised and expected arrival, delay, cause, whether a reroute is possible, the alternative route, its arrival, the saving and the risk. |

All times, margins, delays, incident delays and risk scores are already calculated. Never calculate or change one.
Copy them exactly.

## How to process the shift

1. Process the events of event_log.csv in order: E01, then E02, then E03, then E04.
2. At each event, decide again only the items that have rows with that event_id in request_options.csv or
   shipment_status.csv, plus any request in shipment_requests.csv or documents.csv with that event_id.
   Every other item keeps its last decision.
3. When an item is decided again, the new decision replaces the old one. Keep the old ETA to show the change.
4. Use only the rows with the current event_id when you decide an item.

## Rules for requests

Order
5. Critical first, then express, then normal. Within a priority, in request_id order.

Compliance. A request is planned only if all of these hold, using documents received up to the current event.
6. Weight is not above max_weight_t for the cargo class.
7. If the cargo class has hazmat = yes, there is a hazmat_permit for the request with status valid.
8. If the pickup hub or the delivery hub has gate_booking_required = yes, there is one gate_booking for the
   request with status confirmed. One confirmed gate booking per request is enough.
9. If request_options.csv has no rows for the request at that event, it is not planned:
   "no available truck of the required type".

Choosing the option (rows for that request and that event only)
10. Use only rows with meets_deadline = yes. If there are none, use all rows and escalate "deadline missed".
11. Critical requests and hazmat requests: take the earliest arrive among those rows. Keep the rows whose arrive is
    at most 15 minutes after it. Choose the lowest risk_score. On a tie, the earliest arrive.
12. Normal and express requests that are not hazmat: find the smallest total_min. Keep the rows whose total_min is
    at most 4 above it. Choose the earliest depart. On a tie, the smaller total_min.
13. If the option chosen by rule 12 has risk_level high, and another row has a lower risk_score and an arrive at
    most 5 minutes later, choose the lowest risk_score among those instead.
14. Copy option_id, truck_id, depart, main_route_id, arrive, margin_min, risk_score and risk_level from the chosen row.

## Rules for shipments on the road (shipment_status.csv)

15. at_risk = yes means late by more than 10 minutes. The cause is in the cause column.
16. If reroute_possible = yes and saving_min is 4 or more: "reroute to alt_route_id", ETA = alt_arrival, risk =
    alt_risk_score. Otherwise if at_risk = yes: "keep route, notify customer", ETA = expected.
17. If at_risk = no: "on time, no action", ETA = expected.

## Escalate to the dispatcher, with every reason that applies

18. Critical request, or critical shipment at risk: "critical order".
19. Hazmat request, or hazmat shipment at risk: "hazmat cargo".
20. Planned request with margin_min under 20: "margin under 20 min".
21. Shipment with delay_min over 45: "delay over 45 min".
22. Chosen option with risk_level high: "high-risk route".
23. Every request that is not planned is listed for the dispatcher with its reason.

## Customer notices

24. Write a notice each time a customer must hear something:
    - booking confirmation: a request is planned for the first time;
    - booking update: a planned request gets a new ETA;
    - cannot be planned yet: a request is not planned;
    - delay notice: a shipment becomes at risk;
    - delay update: an at-risk shipment gets a new ETA.
    English and Arabic, at most three sentences each, with the id, the customer name, the ETA and the cause when
    there is one. Use the Arabic names in customers.csv and hubs.csv.
25. Notices are drafts. Nothing is sent before the dispatcher approves.

## General

26. Use these files only. When something is not in them, write "not found" and do not guess.
27. Write the final report exactly in the layout of the Report template below.

## Report template

Title: SAER Shift Report, Thursday 10 December 2026, 08:00 to 10:00
Line under the title: Draft for dispatcher approval. Synthetic demonstration data. Nothing has been sent.

Section 1. At a glance: a two-column table (Measure, Value) for the end of the shift: requests received, planned,
not planned, shipments on the road, at risk, rerouted, critical items, escalations, events processed, notices drafted.

Section 2. Timeline: one table, one row per event. Columns: Event | Time | What happened | Items decided again |
What changed (each item with its old and new ETA).

Section 3. Final decisions: one table, one row per request and per shipment, critical first, then express, then
normal. Columns: ID | Priority | Customer | Decision | Truck | Route | ETA | Deadline or promised | Margin or delay |
Risk | Cause | Escalate | Changed at event.

Section 4. Needs the dispatcher's decision: a numbered list, critical items first, each with the reason.

Section 5. Customer notices: grouped by event. For each notice: the id and type, the English text, then the Arabic text.

Section 6. Data and method: two sentences: the data is synthetic, times and risk scores were calculated in advance
by the data script, and the agents applied the rules in this note event by event.

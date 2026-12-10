# SAER Dispatch Report v2: Project start-up note

ALL DATA IN THIS PROJECT IS FICTIONAL AND FOR DEMONSTRATION ONLY. Place names are real. Customers, carriers,
trucks, requests, shipments, the incident and the truck-restriction windows are invented.

Scenario: Thursday 10 December 2026, 08:00 (Sharjah time, UTC+4). All times are on this day, in 24-hour format.

## Files

| File | What it holds |
| --- | --- |
| shipment_requests.csv | 7 new requests in free text, each with a priority: critical, express or normal. |
| documents.csv | Permits and gate bookings on file for each request. |
| cargo_rules.csv | For each cargo class: truck type, weight limit, hazmat yes or no. |
| hubs.csv | The 13 hubs, in English and Arabic, and whether a gate booking is required. |
| customers.csv | Customer names in English and Arabic. |
| trucks.csv | Every truck, its type, capacity, location and status. |
| incidents.csv | Road incidents active at 08:00. |
| request_options.csv | Every departure option already calculated for each request: truck, departure, route, arrival (ETA), total minutes, margin, whether it meets the deadline, risk score, risk level and risk factors. |
| shipment_status.csv | Every shipment already on the road at 08:00, already calculated: promised and expected arrival, delay, cause, the alternative route, its new arrival, the saving and its risk. |

All times, margins, delays and risk scores are already calculated in request_options.csv and shipment_status.csv.
Never calculate or change a time, a margin, a delay or a risk score. Copy them exactly.

## Working rules

Order
1. Handle requests critical first, then express, then normal. Within the same priority, in request_id order.

Intake
2. From each message take: customer, cargo class, weight in tonnes, pickup hub, delivery hub, deadline.

Compliance. A request is planned only if all of these hold. Otherwise it is "not planned", with the reason.
3. Weight is not above max_weight_t for the cargo class.
4. If the cargo class has hazmat = yes, documents.csv has a hazmat_permit for the request with status valid.
5. If the pickup hub or the delivery hub has gate_booking_required = yes, documents.csv has one gate_booking for
   the request with status confirmed. One confirmed gate booking per request is enough.
6. If request_options.csv has no rows for the request, it is not planned: "no available truck of the required type".

Choosing the option (rows of request_options.csv for that request only)
7. Use only rows with meets_deadline = yes. If there are none, use all rows and escalate "deadline missed".
8. Critical requests and hazmat requests: take the earliest arrive among those rows. Keep the rows whose arrive is at
   most 15 minutes after it. Choose the lowest risk_score. On a tie, the earliest arrive.
9. Normal and express requests that are not hazmat: find the smallest total_min. Keep the rows whose total_min is at
   most 4 above it. Choose the earliest depart. On a tie, the smaller total_min.
10. If the option chosen by rule 9 has risk_level high, and another row has a lower risk_score and an arrive at most
    5 minutes later, choose the lowest risk_score among those instead.
11. Copy option_id, truck_id, depart, main_route_id, arrive, margin_min, risk_score and risk_level from the chosen row.

Shipments in progress (shipment_status.csv)
12. at_risk = yes means late by more than 10 minutes. The cause is in the cause column.
13. If saving_min is 4 or more: decision "reroute to alt_route_id", new ETA = alt_arrival.
    Otherwise: decision "keep route, notify customer", new ETA = expected.
14. Shipments with at_risk = no: "on time, no action", ETA = expected. List them too.

Escalate to the dispatcher, with every reason that applies
15. Any critical request or critical shipment: "critical order".
16. Any hazmat request or hazmat shipment: "hazmat cargo".
17. Any planned request with margin_min under 20: "margin under 20 min".
18. Any at-risk shipment with delay_min over 45: "delay over 45 min".
19. Any chosen option with risk_level high: "high-risk route".
20. Every not-planned request is listed for the dispatcher with its reason.

Customer notices
21. One notice for each planned request (booking confirmation), each at-risk shipment (delay notice) and each
    not-planned request (cannot be planned yet). English and Arabic, at most three sentences each, with the
    request or shipment id, the customer name and the ETA when there is one. Use the Arabic names from
    customers.csv and hubs.csv.
22. Notices are drafts. Nothing is sent before the dispatcher approves.

General
23. Use these files only. When something is not in them, write «لا يوجد» / "not found" and do not guess.
24. Write the final report exactly in the layout of the Report template below. Do not add or remove sections.

## Report template

Title: SAER Dispatch Report, Thursday 10 December 2026, 08:00
Line under the title: Draft for dispatcher approval. Synthetic demonstration data. Nothing has been sent.

Section 1. At a glance: one table with two columns (Measure, Value): requests received, planned, not planned,
shipments in progress, at risk, rerouted, critical items, escalations, notices drafted.

Section 2. Decisions: one table, one row per request and per shipment in progress, critical first, then express,
then normal. Columns: ID | Priority | Customer | Decision | Truck | Route | ETA | Deadline or promised |
Margin or delay | Risk | Cause | Escalate.

Section 3. Delivery plan: one short line per planned request saying why the option was chosen (which rule).

Section 4. Shipments in progress: one row per shipment. Columns: Shipment | Priority | Promised | Expected |
Delay | Cause | Action | New ETA.

Section 5. Needs the dispatcher's decision: a numbered list, critical items first, each with the reason.

Section 6. Customer notices: for each notice, a heading with the id and type, the English text, then the Arabic text.

Section 7. Data and method: two sentences: the data is synthetic, times and risk scores were calculated in
advance by the data script, and the agents applied the rules in this note.

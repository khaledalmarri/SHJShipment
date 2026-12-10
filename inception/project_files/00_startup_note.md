# SAER Smart Shipment Coordinator: Project start-up note

ALL DATA IN THIS PROJECT IS FICTIONAL AND FOR DEMONSTRATION ONLY. Place names are real. Customers, carriers,
trucks, requests, shipments, the incident and the truck-restriction windows are invented.

Scenario: Thursday 10 December 2026, 08:00. All times are on this day, in 24-hour format.

## Files

| File | What it holds |
| --- | --- |
| hubs.csv | The 13 hubs. gate_booking_required says whether a pickup or delivery there needs a gate booking. |
| road_segments.csv | The 20 road segments between hubs, with distance, free-flow minutes and whether trucks are restricted. |
| restriction_windows.csv | Hours when trucks may not enter restricted segments. |
| incidents.csv | Road incidents active in the scenario. |
| routes.csv | Route options between hub pairs. A pair has one or two routes. |
| route_times.csv | Travel minutes for each route, by departure window. |
| customers.csv | Customer names in English and Arabic. |
| cargo_rules.csv | For each cargo class: the truck type it needs, the weight limit, and required documents. |
| trucks.csv | Every truck, its type, capacity, where it is and whether it is available. |
| shipment_requests.csv | New requests as they arrived, in free text. |
| documents.csv | Documents on file for each request and their status. |
| active_shipments.csv | Shipments already on the road at 08:00. |

## Working rules

Intake
1. From each message extract: customer, cargo class, weight in tonnes, pickup hub, delivery hub, deadline, channel.
2. Process requests in request_id order.

Compliance. A request is planned only if all of these hold. Otherwise it is not planned and is listed for the
dispatcher with the reason.
3. Weight is not above max_weight_t for the cargo class.
4. If the cargo class has hazmat = yes, documents.csv has a hazmat_permit for the request with status valid.
5. If the pickup hub or the delivery hub has gate_booking_required = yes, documents.csv has a gate_booking for
   the request with status confirmed.

Truck
6. A truck qualifies if status is available, truck_type equals required_truck_type, capacity_t is at least the
   weight, and it has not already been given to an earlier request in this plan.
7. Among qualifying trucks choose the one with the fewest travel minutes from current_hub to the pickup hub at
   08:00. A truck already at the pickup hub counts as 0 minutes. On a tie choose the lowest truck_id.
8. If no truck qualifies, say "not found" and list the request for the dispatcher.

Travel time
9. Travel minutes come from route_times.csv only. Use the row whose window contains the departure time:
   depart_from is included, depart_before is not.
10. When a hub pair has two routes, use the one with fewer travel minutes in that window.
11. travel_minutes already includes waiting for truck restrictions and the effect of incidents. Add nothing.

Departure time
12. The departure options are 08:00, 08:30, 09:00, 09:30, 10:00, 10:30 and 11:00.
13. For each option: the truck leaves its current hub at the option time and drives to the pickup hub. Loading
    takes 8 minutes, also when the truck is already there. The main trip starts when loading ends.
    Arrival = option time + travel to pickup + 8 + main trip minutes. Total = arrival - option time.
14. Among the options that arrive by the deadline, find the shortest total. Choose the earliest option whose
    total is no more than 4 minutes above that shortest total.
15. If no option arrives by the deadline, apply rule 14 to all options and tell the dispatcher the deadline is missed.
16. Margin = deadline - arrival, in minutes.

Delay check on shipments in progress
17. Each active shipment is at last_hub_passed at 08:00.
    Expected arrival = 08:00 + travel_minutes of remaining_route_id in the 08:00 window.
18. Delay = expected arrival - promised_arrival. A shipment is at risk when the delay is more than 10 minutes.
19. Cause: if the remaining route uses a segment listed in incidents.csv, the cause is that incident.
    Otherwise the cause is congestion.
20. Alternative: the other route in routes.csv with the same from_hub and to_hub, if there is one.
    Saving = current travel minutes - alternative travel minutes in the 08:00 window.
    Propose the alternative only when the saving is 4 minutes or more.

Escalate to the dispatcher, with the reason
21. Any planned request with hazmat cargo.
22. Any planned request with a margin under 20 minutes.
23. Any at-risk shipment with a delay over 45 minutes, or with hazmat cargo.

Customer notices
24. One booking confirmation for each planned request and one delay notice for each at-risk shipment.
    Each is written in Arabic and in English and includes the request or shipment number and the expected arrival time.
25. Notices are drafts. Nothing is sent before the dispatcher approves.

General
26. Use these files only. When something is not in them, say "not found" and do not guess.
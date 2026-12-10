# Expected result: SAER Dispatch Report v2 (Thursday 10 December 2026, 08:00)

Computed by gen_saer_v2.py from the same files and rules the agents use. Do not upload this file to the Project.

## Delivery plan (critical first, then express, then normal)

| Request | Priority | Customer | Option | Truck | Depart | Route | ETA | Deadline | Margin | Risk | Escalate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-106 | critical | Oasis Furniture | R106-O01 | TRK-04 | 08:00 | RTE-SAJ-MLH-A | 09:24 | 09:40 | 16 min | 25 low | critical order, margin under 20 min |
| REQ-103 | express | Falcon Petrochem | R103-O01 | TRK-06 | 08:00 | RTE-HM-SAJ-A | 09:16 | 11:20 | 124 min | 25 low | hazmat cargo |
| REQ-101 | normal | Al Noor Building Materials | R101-O07 | TRK-01 | 09:30 | RTE-IND-DHD-A | 11:04 | 12:20 | 76 min | 17 low | no |
| REQ-102 | normal | Blue Dune Electronics | R102-O07 | TRK-03 | 09:30 | RTE-SAIF-KFK-A | 12:04 | 13:40 | 96 min | 26 low | no |
| REQ-107 | normal | Khor Marine Supplies | R107-O07 | TRK-10 | 09:30 | RTE-KFK-HM-A | 11:57 | 13:20 | 83 min | 12 low | no |
| REQ-105 | express | Gulf Fresh Foods | not planned | - | - | - | - | 13:10 | - | - | no available reefer truck |
| REQ-104 | normal | Corniche Pharma | not planned | - | - | - | - | 11:50 | - | - | hazmat permit DOC-04 not received |

Why each option was chosen:
- REQ-106: truck TRK-04 at HUB-SAJ, 0 min from pickup at 08:00 (2 qualifying). Option R106-O01: lowest risk score among options arriving within 15 min of the earliest arrival (09:24).
- REQ-103: truck TRK-06 at HUB-HM, 0 min from pickup at 08:00 (2 qualifying). Option R103-O01: lowest risk score among options arriving within 15 min of the earliest arrival (09:16).
- REQ-101: truck TRK-01 at HUB-IND, 0 min from pickup at 08:00 (2 qualifying). Option R101-O07: earliest departure whose total is within 4 min of the shortest total (92 min).
- REQ-102: truck TRK-03 at HUB-MUW, 35 min from pickup at 08:00 (2 qualifying). Option R102-O07: earliest departure whose total is within 4 min of the shortest total (151 min).
- REQ-107: truck TRK-10 at HUB-KFK, 0 min from pickup at 08:00 (2 qualifying). Option R107-O07: earliest departure whose total is within 4 min of the shortest total (146 min).

## Shipments in progress

| Shipment | Priority | Customer | Promised | Expected | Delay | Cause | Decision | New ETA | Escalate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SHP-2043 | critical | Falcon Petrochem | 09:00 | 09:51 | +51 min | INC-01 accident on SEG-07 | reroute to RTE-SAIF-IND-B (saves 50 min) | 09:01 | critical order, hazmat cargo, delay over 45 min |
| SHP-2041 | express | Desert Rose Textiles | 09:45 | 10:21 | +36 min | INC-01 accident on SEG-07 | reroute to RTE-IND-SAJ-B (saves 30 min) | 09:51 | no |
| SHP-2042 | normal | Mleiha Dairy Farms | 09:22 | 09:08 | -14 min | - | on time, no action | 09:08 | no |
| SHP-2044 | normal | Sahara Steel Works | 09:11 | 09:29 | +18 min | congestion | keep route, notify customer | 09:29 | no |
| SHP-2045 | normal | Gulf Fresh Foods | 08:53 | 08:43 | -10 min | - | on time, no action | 08:43 | no |
| SHP-2046 | normal | Khor Marine Supplies | 10:19 | 10:03 | -16 min | - | on time, no action | 10:03 | no |

## Counts

- Requests: 7. Planned: 5. Not planned: 2.
- Shipments in progress: 6. At risk: 3. Rerouted: 2.
- Items escalated to the dispatcher: 3 (plus 2 not-planned requests listed for decision).
- Customer notices: 5 booking confirmations, 3 delay notices, 2 not-planned notices, each in English and Arabic.

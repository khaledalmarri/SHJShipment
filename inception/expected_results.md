# Expected result for the demo task (Thursday 10 December 2026, 08:00)

Computed by build_data.ps1 from the same tables and rules the agents use. Do not upload this file to the Project.

## 1. Delivery plan

| Request | Customer | Cargo | Truck | Depart | Route | Arrive | Deadline | Margin | Escalate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-101 | Al Noor Building Materials | 14 t steel and building materials | TRK-01 | 09:30 | RTE-IND-DHD-A | 11:04 | 12:20 | 76 min | no |
| REQ-102 | Blue Dune Electronics | 6 t general goods | TRK-03 | 09:30 | RTE-SAIF-KFK-A | 12:04 | 13:40 | 96 min | no |
| REQ-103 | Falcon Petrochem | 18 t chemicals (hazmat) | TRK-06 | 09:30 | RTE-HM-SAJ-A | 10:20 | 11:20 | 60 min | hazmat |
| REQ-106 | Oasis Furniture | 5 t general goods | TRK-04 | 08:00 | RTE-SAJ-MLH-A | 09:24 | 09:40 | 16 min | margin under 20 |
| REQ-107 | Khor Marine Supplies | 22 t containers | TRK-10 | 09:30 | RTE-KFK-HM-A | 11:57 | 13:20 | 83 min | no |

How each plan was reached:
- REQ-101: 2 qualifying truck(s). TRK-01 is already at the pickup. Main trip starts 09:38, 86 min on RTE-IND-DHD-A (Industrial Areas > Muwaileh - University City > Mleiha > Al Dhaid). Leaving at 08:00 would take 142 min in total; leaving at 09:30 takes 94 min.
- REQ-102: 3 qualifying truck(s). TRK-03 drives 18 min from Muwaileh - University City to the pickup. Main trip starts 09:56, 128 min on RTE-SAIF-KFK-A (SAIF Zone - Airport > Al Sajaa Industrial > Al Dhaid > Khorfakkan Port). Leaving at 08:00 would take 187 min in total; leaving at 09:30 takes 154 min.
- REQ-103: 2 qualifying truck(s). TRK-06 is already at the pickup. Main trip starts 09:38, 42 min on RTE-HM-SAJ-A (Hamriyah Port and Free Zone > Al Sajaa Industrial). Leaving at 08:00 would take 76 min in total; leaving at 09:30 takes 50 min.
- REQ-106: 2 qualifying truck(s). TRK-04 is already at the pickup. Main trip starts 08:08, 76 min on RTE-SAJ-MLH-A (Al Sajaa Industrial > Al Dhaid > Mleiha). Leaving at 08:00 is the best option.
- REQ-107: 2 qualifying truck(s). TRK-10 is already at the pickup. Main trip starts 09:38, 139 min on RTE-KFK-HM-A (Khorfakkan Port > Al Dhaid > Al Sajaa Industrial > Hamriyah Port and Free Zone). Leaving at 08:00 would take 172 min in total; leaving at 09:30 takes 147 min.

## 2. Shipments at risk of delay

| Shipment | Customer | Remaining route | Promised | Expected | Delay | Cause | Proposed action | Escalate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SHP-2041 | Desert Rose Textiles | RTE-IND-SAJ-A | 09:45 | 10:21 | 36 min | incident INC-01 | reroute to RTE-IND-SAJ-B, saves 30 min, new arrival 09:51 | no |
| SHP-2043 | Falcon Petrochem | RTE-SAIF-IND-A | 09:00 | 09:51 | 51 min | incident INC-01 | reroute to RTE-SAIF-IND-B, saves 50 min, new arrival 09:01 | yes |
| SHP-2044 | Sahara Steel Works | RTE-DHD-KFK-A | 09:11 | 09:29 | 18 min | congestion | no faster route, keep the route and notify the customer | no |

Not at risk: SHP-2042 (14 min ahead of its promised time), SHP-2045 (10 min ahead of its promised time), SHP-2046 (16 min ahead of its promised time).

## 3. Draft customer notices

5 booking confirmations (one per planned request) and 3 delay notices (one per at-risk shipment), each in Arabic and English. The wording is the agent's own; check that each has the right number, customer and arrival time.

## 4. For the dispatcher's decision

- REQ-104 (Corniche Pharma): not planned, hazmat permit not received.
- REQ-105 (Gulf Fresh Foods): not planned, no available reefer.
- REQ-103: planned, hazmat cargo needs approval.
- REQ-106: planned, margin is only 16 min.
- SHP-2043: delay 51 min, hazmat cargo.

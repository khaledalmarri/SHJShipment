# SAER Planning (flow 5734): add shipment priority

Written 9 December 2026. The dashboard now gives every order a priority: normal, express or critical. Each
request and at-risk shipment in a cycle carries a "priority" field. Paste into Ask Configuration Analyst on
SAER Planning, check each card, then save and approve the new version.

```text
Add one instruction to each of these existing steps. Do not change anything else: no other instructions, models, tools, step order or the review checkpoint. Show me each change before applying it.
1. Planning Team Coordinator: "Handle items in priority order: critical first, then express, then normal."
2. Fleet and Slot Planner: "Plan critical requests first, then express, then normal, so critical orders get the best truck. For a critical request prefer the option with the largest margin_min among those within 10 minutes of the shortest total_min."
3. Delay Sentinel: "For a critical shipment, choose reroute when any option saves 1 minute or more."
4. Report and Notices Composer: "Every critical request and every critical at-risk shipment gets escalate set to 'critical order' (or the stronger reason if there is one). List critical items first in plan and at_risk."
```

## Route risk (added the same day)

Every option and every reroute option now carries risk_score (0 to 100), risk_level (low, medium, high) and
risk_factors. Paste this as a second message to the Analyst on SAER Planning:

```text
Add one instruction to each of these existing steps. Do not change anything else. Show me each change before applying it.
1. Fleet and Slot Planner: "Route risk: for hazmat or critical requests, this rule replaces the largest-margin rule: choose the option with the lowest risk_score that meets the deadline and is at most 15 minutes slower than the fastest option; if two are within 5 points of risk, take the larger margin_min. For other requests, choose the fastest option unless its risk_level is high and another option is at most 5 minutes slower with a lower risk_score. Copy risk_score into your answer."
2. Delay Sentinel: "When two reroute options save about the same time (within 5 minutes), choose the one with the lower risk_score."
3. Report and Notices Composer: "Add risk_score to each plan item. Escalate any chosen option whose risk_level is high, with the reason 'high-risk route' and its risk_factors."
```

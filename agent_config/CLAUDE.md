# Agent Behavioral Instructions

## Required action sequence
fetch_data → classify_relations → check_constraints → gate_profitability → dry_run → output_report

## Allowed actions
- Read market data from snapshots or live API
- Call LLM to classify market relations
- Calculate theoretical constraints and profit estimates
- Execute dry_run and write report to data/reports/

## Prohibited actions
- Submit live order without explicit human approval
- Use position size exceeding risk_limits.yaml caps
- Report candidate with relation confidence below 0.7
- Modify risk_limits.yaml autonomously

## Kill switch
Check kill_switch.is_active() at the start of every loop iteration.

"""Tool definitions for the Claude agent loop."""

from __future__ import annotations

# Tool schemas passed to the Claude API
AGENT_TOOLS: list[dict] = [
    {
        "name": "load_snapshot",
        "description": "Load the most recent market snapshot from disk.",
        "input_schema": {
            "type": "object",
            "properties": {
                "snapshot_path": {
                    "type": "string",
                    "description": "Optional path to specific snapshot file.",
                }
            },
            "required": [],
        },
    },
    {
        "name": "fetch_live_markets",
        "description": "Fetch fresh market data from Gamma and CLOB APIs.",
        "input_schema": {
            "type": "object",
            "properties": {
                "max_markets": {"type": "integer", "default": 200},
            },
            "required": [],
        },
    },
    {
        "name": "classify_relations",
        "description": "Run LLM classification on similar market pairs.",
        "input_schema": {
            "type": "object",
            "properties": {
                "min_similarity": {"type": "number", "default": 0.6},
            },
            "required": [],
        },
    },
    {
        "name": "detect_arbitrage",
        "description": "Detect impossible probabilities and generate ArbCandidates.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "gate_profitability",
        "description": "Filter candidates by net profit after fees and slippage.",
        "input_schema": {
            "type": "object",
            "properties": {
                "min_net_profit": {"type": "number", "default": 5.0},
                "trade_size": {"type": "number", "default": 100.0},
            },
            "required": [],
        },
    },
    {
        "name": "dry_run_report",
        "description": "Write a dry-run report for all profitable candidates.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
]

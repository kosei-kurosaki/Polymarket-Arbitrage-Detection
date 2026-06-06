# polymarket-arb

Polymarket上のconditional-logicアービトラージを検出するエージェントシステム。

## 概要

2種類のミスプライシングを検出する:

1. **Impossible Probability** — 複数マーケットの確率が論理的に矛盾している
2. **Conditional-Logic Arbitrage** — subset / mutex / conditional関係から生じる価格乖離

検出フロー:
```
fetch_data → classify_relations → check_constraints → gate_profitability → dry_run → report
```

## セットアップ

```bash
pip install -e ".[dev]"
cp .env.example .env
# .envにAPIキーを設定
```

## 使い方

```bash
# マーケットデータ収集
python scripts/collect_markets.py

# アービトラージ検出（dry_run）
python scripts/run_detector.py

# レポート表示
python scripts/generate_report.py

# テスト
pytest tests/unit/
```

## フェーズ構成

| Phase | 内容 | 状態 |
|-------|------|------|
| 1 | Data Ingestion (Gamma + CLOB API) | ✅ |
| 2 | Semantic Analysis (埋め込み + LLM分類) | ✅ |
| 3 | Arbitrage Detection Logic | ✅ |
| 4 | Execution Feasibility Analysis | ✅ |
| 5 | Agent Integration (dry_run) | ✅ |
| 5+ | Live Execution | 要人間承認 |

## 設定

| ファイル | 内容 |
|----------|------|
| `.env` | APIキー、DB URL、実行モード |
| `agent_config/config/risk_limits.yaml` | ポジションキャップ、最大損失 |
| `agent_config/config/fees.yaml` | 手数料パラメータ |
| `agent_config/config/execution.yaml` | dry_run / live モード |

## ディレクトリ構造

```
src/polymarket_arb/
├── connectors/         Gamma / CLOB / Wallet API
├── ingestion/          マーケットデータ取得
├── semantics/          タイトル正規化・LLM分類
├── logic/              制約検出・アービトラージ候補生成
├── pricing/            理論価格・EV計算
├── execution_analysis/ 流動性・手数料・収益性ゲート
├── execution/          dry_run実行（liveはPhase 5+）
└── agents/             エージェントループ
```

> 詳細仕様: [SPEC.md](SPEC.md)

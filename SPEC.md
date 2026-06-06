# Polymarket Conditional-Logic Arbitrage Agent — Full Specification

> このファイルはセッションをclearした後も作業を再開するための完全な仕様書。

## Objective

Polymarket上で2種類のミスプライシングを検出するエージェントシステムを構築する:

1. **Impossible Probability**: 複数マーケットの確率が論理的に矛盾している
2. **Conditional-Logic Arbitrage**: containment / mutual-exclusion / conditional関係から生じる価格乖離

---

## Implementation Phases

### Phase 1 — Data Ingestion ✅
- Gamma API + CLOB APIクライアント
- マーケット一覧、価格、オーダーブックの取得
- ローカルスナップショット保存

### Phase 2 — Semantic Analysis ✅
- マーケットタイトルの正規化と埋め込み
- 類似マーケットペアの抽出
- LLMによる関係分類: `subset | mutex | conditional | independent`

### Phase 3 — Arbitrage Detection Logic ✅
- 分類された関係から確率制約を生成
- 不可能な確率の組み合わせを検出
- Conditional-logicアービトラージ候補を生成

### Phase 4 — Execution Feasibility Analysis ✅
- 流動性、スプレッド、手数料、スリッページの計算
- 収益性ゲート（全コスト後ネット利益）
- トレード候補レポートの生成

### Phase 5 — Agent Integration ✅ (dry_run only)
- Phase 1-4を連続エージェントループに統合
- フロー: dry_run → manual_approval → report output

> **Rule**: `live_executor`はPhase 5完了後、人間の承認確認後まで実装しない

---

## Directory Structure

```
polymarket-arb/
├── CLAUDE.md
├── SPEC.md                          ← このファイル（仕様書）
├── README.md
├── pyproject.toml
├── .env.example
│
├── .claude/
│   ├── hooks/
│   │   ├── pre-tool-use.sh
│   │   ├── secret-scan.sh
│   │   └── risk-review.sh
│   └── commands/
│       ├── detect.md
│       ├── review-trade.md
│       └── audit-risk.md
│
├── src/polymarket_arb/
│   ├── connectors/         # Gamma / CLOB / Wallet API
│   ├── ingestion/          # マーケットデータ取得とスナップショット
│   ├── semantics/          # タイトル理解とLLM分類
│   ├── logic/              # 不可能確率検出とconditional-logicアービトラージ
│   ├── pricing/            # 理論価格とEV計算
│   ├── execution_analysis/ # 流動性、手数料、スリッページ、収益性ゲート
│   ├── execution/          # オーダー構築 — dry_runのみ(Phase 5まで)
│   ├── agents/             # Phase 1-4を統合したエージェントループ
│   ├── storage/            # データモデルとDB
│   ├── monitoring/         # ロギング
│   └── utils/              # 数学ユーティリティとエラー
│
├── agent_config/
│   ├── CLAUDE.md           # エージェント自身が読む行動指示
│   ├── config/
│   │   ├── risk_limits.yaml
│   │   ├── fees.yaml
│   │   └── execution.yaml
│   └── prompts/
│       ├── relation_extraction.md
│       ├── constraint_generation.md
│       ├── trade_rationale.md
│       └── risk_review.md
│
├── data/
│   ├── snapshots/
│   └── reports/
│
├── scripts/
│   ├── collect_markets.py  # マーケット収集
│   ├── run_detector.py     # 検出実行
│   └── generate_report.py  # レポート表示
│
└── tests/
    ├── unit/               # Phase 1-4テスト
    ├── integration/
    └── fixtures/
        └── markets.json    # モックマーケットデータ
```

---

## Core Data Types

```python
@dataclass
class Market:
    id: str
    question: str
    yes_price: float   # cents (0-100)
    no_price: float
    volume: float

@dataclass
class MarketRelation:
    market_a_id: str
    market_b_id: str
    relation: Literal["subset", "mutex", "conditional", "independent"]
    confidence: float  # 0.0-1.0

@dataclass
class ArbCandidate:
    markets: list[Market]
    relation: MarketRelation
    gross_profit: float
    net_profit: float  # after fees and slippage
    confidence: float
    rationale: str
```

---

## Stack

- Python 3.11+, strict type hints
- Async: `asyncio` + `httpx`
- Config: `.env` + `agent_config/config/*.yaml`
- LLM: Claude API via `anthropic` SDK (claude-haiku-4-5-20251001 for classification)
- Embeddings: TF-IDF (sklearn) — swap for dense embeddings if needed

---

## Coding Rules

- `tests/unit/`に先に書いてから実装
- APIキー・秘密鍵はコードにハードコードしない
- 全設定値は`.env`か`agent_config/config/`から
- 関数にはdocstringと型ヒント必須

---

## Phase Constraints

- Phase 1: コネクターとingestionのみ — LLM呼び出しなし
- Phase 2: semanticsのみ — トレードロジックなし
- Phase 3: logicのみ — 実行コードなし
- Phase 4: execution_analysisのみ — 読み取り専用、注文送信なし
- Phase 5: エージェント統合 — dry_run優先、liveは人間サインオフ後

---

## Agent Behavioral Rules

```
fetch_data → classify_relations → check_constraints → gate_profitability → dry_run → output_report
```

- kill_switch.is_active()を毎ループ冒頭でチェック
- confidence < 0.7の候補は報告しない
- risk_limits.yamlを自律的に変更しない

---

## Development Checklist

- [x] Phase 1: Gamma + CLOBクライアント（型付きMarketオブジェクト）
- [x] Phase 1: スナップショットライター
- [x] Phase 1: tests/fixtures/markets.json
- [x] Phase 2: 埋め込みによる類似ペア検出
- [x] Phase 2: LLM分類器（confidence >= 0.7）
- [x] Phase 3: impossibility.py（制約違反検出）
- [x] Phase 3: conditional_arb.py（ArbCandidate生成）
- [x] Phase 4: profitability.py（全コスト後net_profit > 0確認）
- [x] Phase 4: data/reports/にレポート生成
- [x] Phase 5: エージェントループ（dry_runモード）
- [ ] Phase 5: manual_approval.pyゲートのテスト（live実行前）

---

## Next Steps (resuming work)

1. `pip install -e ".[dev]"` でセットアップ
2. `cp .env.example .env` してAPIキーを設定
3. `pytest tests/unit/` でテスト実行
4. `python scripts/collect_markets.py` でスナップショット収集
5. `python scripts/run_detector.py` で検出実行
6. Phase 5完了後にlive_executorの実装を検討

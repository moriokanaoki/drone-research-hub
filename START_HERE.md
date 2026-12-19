# START HERE（はじめに読む案内図）

最終更新：2026-12-20  
このリポジトリ（`moriokanaoki/drone-research-hub`）は、ドローン・空水両用機研究の**頭脳・台帳・開発レビュー基盤**です。  
大容量の生ログ・動画・CAD・バックアップは Google Drive 5TB倉庫（[Drone_Research_Master](https://drive.google.com/drive/folders/1EHUaz3NMOGYKdV6Dulj5i9cSifb6N9Yf)）に保存し、GitHub 側の目録と一対一で紐付けています。

---

## 目的別：最初に開くファイル

| やりたいこと | 開くファイル |
| :--- | :--- |
| 研究全体のテーマ・構成を知りたい | [`RESEARCH_OVERVIEW.md`](./RESEARCH_OVERVIEW.md) |
| 今どこまで出来ていて何が未検証か知りたい | [`STATUS.md`](./STATUS.md) |
| 次にやるべき優先タスク・未解決課題を見たい | [`ROADMAP.md`](./ROADMAP.md) |
| 実験・シミュレーション一覧（11/21実機、11/24 vs 11/25 GPS等）を見たい | [`EXPERIMENTS.md`](./EXPERIMENTS.md) |
| 最新修士論文（v11）の所在・根拠対応・図表を見たい | [`THESIS_EVIDENCE.md`](./THESIS_EVIDENCE.md) |
| 過去の設計判断・方式選定の理由を知りたい | [`DECISIONS.md`](./DECISIONS.md) |
| データの保存場所（Google Drive URL / SHA-256）を探したい | [`CATALOG.md`](./CATALOG.md) / [`catalog.csv`](./catalog.csv) / [`docs/ARTIFACTS_INDEX.csv`](./docs/ARTIFACTS_INDEX.csv) |
| 略語・機体名・ID体系（DS/EXP/SIM/DES/DEC/REV/ISSUE）を確認したい | [`GLOSSARY.md`](./GLOSSARY.md) |
| Antigravity / ChatGPT Pro・Codex の運用ルールを確認したい | [`AGENTS.md`](./AGENTS.md) |
| AI 監査結果・レビュー履歴を見たい | [`reviews/`](./reviews/) |

---

## 3分で把握する基本ルール

1. **原本保護**：既存の研究原本（PCローカル・Google Drive）を無断で削除・移動・上書きしない。
2. **4段階の区別**：すべての研究項目は **「設計」「実装」「数値検証（SITL/Gazebo/静的解析）」「実機検証」** を厳密に区別して記録し、推測で結果や進捗率を作らない。
3. **実機安全最優先**：Codex 初回監査（`REV-20261220-01`）の `S1〜S6` が未解消の間、`src/lua/` の実機新規適用・飛行試験は保留とする。
4. **変更はブランチ＋PR**：大きな変更および実機関連のすべての変更は、作業ブランチと Pull Request で2つのAIが相互レビューする。

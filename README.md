# Drone Research Hub（ドローン・空水機 研究ハブ）

このリポジトリは、**どのPCからでも確認でき、Antigravity と ChatGPT Pro の2つのAIから共同で開発・レビュー・監視を行う**ための研究ハブ（頭脳・台帳）です。

---

## 全体の仕組み（二層構成）

| 場所 | 役割 | 保存するもの | リンク |
| :--- | :--- | :--- | :--- |
| **GitHub（このリポジトリ）** | 頭脳・台帳・開発・レビュー | コード（Lua/Python）、設定（`.param`/`.waypoints`）、**データ目録（`CATALOG.md`）**、**研究記録（`lab-notes/`）**、AIレビュー記録（`reviews/`） | このリポジトリ |
| **Google Drive（5TB倉庫）** | 大容量データ倉庫 | フライトログ（`.tlog`/`.rlog`/`.bin`）、実験データ、CAD/STL/STEP、修論・資料、動画 | [Drone_Research_Master](https://drive.google.com/drive/folders/1EHUaz3NMOGYKdV6Dulj5i9cSifb6N9Yf) |

> **重要**：重い生データ（`.tlog`, `.bin`, `.mp4`, `.zip`, `.stl` 等）は `.gitignore` で除外しています。必ず Google Drive に保存し、このリポジトリの [`CATALOG.md`](./CATALOG.md) と [`catalog.csv`](./catalog.csv) にリンクを追記してください。

---

## リポジトリ構成

最初に読む案内図は [`START_HERE.md`](./START_HERE.md) です。

```text
drone-research-hub/
├── START_HERE.md        ← ★最初に開く案内図
├── README.md            ← 全体地図・Google Driveリンク一覧
├── RESEARCH_OVERVIEW.md ← 研究全体像（5領域）
├── STATUS.md            ← 4段階（設計/実装/数値検証/実機検証）ステータス・ISSUE一覧
├── ROADMAP.md           ← 優先アクション・今後の計画
├── EXPERIMENTS.md       ← 実機試験（EXP-*）・数値検証（SIM-*）台帳
├── THESIS_EVIDENCE.md   ← 最新修士論文（v11）の所在・判断根拠・根拠対応表
├── DECISIONS.md         ← 設計・方式・運用の意思決定ログ（DEC-*）
├── GLOSSARY.md          ← 用語集・ID体系（DS/EXP/SIM/DES/DEC/REV/ISSUE）
├── CATALOG.md           ← ★データセット目録（閲覧用）
├── catalog.csv          ← データセット目録（正本CSV）
├── AGENTS.md            ← ★Antigravity / ChatGPT Pro・Codex 共通ルール
├── GEMINI.md            ← Antigravity 固有ルール
├── docs/                ← 証跡（ARTIFACTS_INDEX.csv / UPLOAD_RECEIPT / manifests）
├── lab-notes/           ← ★研究記録・実験日誌（日付順）
├── reviews/             ← AI同士の相互レビュー・監査レポート（REV-*）
└── src/                 ← 制御・解析・CAD生成コード
    ├── lua/             ← ArduPilot Lua スクリプト（※現在実機新規適用保留中）
    ├── params/          ← パラメータ・ウェイポイント
    ├── analysis/        ← ログ解析・Gazebo検証スクリプト
    └── cad_scripts/     ← VU200 水密容器 CAD生成スクリプト
```

---

## Google Drive フォルダ一覧（アカウント：`pmma.c19504@gmail.com`）

* **ルート**：[Drone_Research_Master](https://drive.google.com/drive/folders/1EHUaz3NMOGYKdV6Dulj5i9cSifb6N9Yf)
  * **01_flight_logs**（フライトログ・実機実験）
    * [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) — Mission Planner 機体別ログ一式（HEXAROTOR / QUADROTOR / SITL / ADSB / SMALL / FIXED_WING）＋全ファイル一覧CSV
    * [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) — 実機モータ確認・Hexa飛行確認・20261121ログ・A-B空中比較・Luaスクリプト
    * [03_downloads_and_home_logs](https://drive.google.com/drive/folders/1Gjq5hBSldM1VhvTlfoOfCbt4Hehn0SdP) — Downloads/ホーム直下に散らばっていた `.tlog` / `.param` / `.waypoints` / `.lua`
  * **02_codex_projects**（ChatGPT Codex 作成プロジェクト）
    * [2026-06-10_hexa_tilt15_analysis](https://drive.google.com/drive/folders/1WkbTSX0dl42gNmde7EQrrNOq8b5U3CEV) — Hexa / Tilt15 経路誤差解析・ポスター図表
    * [2026-11-24_buoy_aircraft_depth_gazebo](https://drive.google.com/drive/folders/1kmI12P1YVXE9M6OKUQL6z0gHMm_Qz35j) — BlueROV深度センサ・単一GPS切替・Gazebo SITL検証
    * [2026-12-02_vu200_waterproof_enclosure](https://drive.google.com/drive/folders/1AJFGNTjfd5v1xUH-Dv0Kpn8tGE3kv5hT) — VU200 水密容器 CAD（STEP/STL/プレビュー/購入一覧）
  * **03_thesis_and_docs**（論文・CAD・手順書）
    * [01_thesis_and_nokimo](https://drive.google.com/drive/folders/1-QJt0hm6BSenfsKygEqmpnmZa-XWkdzB) — 修論チェック・NOKIMO退避目次・M1中間発表・ポスター
    * [02_cad_and_3d_models](https://drive.google.com/drive/folders/140nPOBi33hCVjTby3i9QBYocGEsyHs0F) — Fusion360 / STL / 3MF / G-code 各種モデル
    * [03_manuals_and_notes](https://drive.google.com/drive/folders/1b1YmR9iOalz9JZ3PGgXAgGG1B_drAKvF) — Gazebo起動メモ・空水機ガイド・BLHeli資料・動画
  * **05_environments_backup**（開発環境バックアップ）
    * [05_environments_backup](https://drive.google.com/drive/folders/1MITNIx0OMW3Jk-gy5jQbd_BpT_h-wNwX) — WSL `ubuntu_backup_20260511.tar`（8.20 GB）

---

## 2つのAIでの日常運用フロー

1. **開発・データ整理（Antigravity）**：手元PCでログ解析・コード修正・Google Driveアップロードを行い、`CATALOG.md` と `lab-notes/` を更新して GitHub へ push。
2. **レビュー・監視（ChatGPT Pro）**：GitHubコネクター / Codex から本リポジトリを参照し、コードの安全性・目録の抜け漏れ・研究記録の整合性をレビューして `reviews/` へ記録。
3. **共通ルール**：両AIとも [`AGENTS.md`](./AGENTS.md) を参照して動作する。

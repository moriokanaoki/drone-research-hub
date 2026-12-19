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

```text
drone-research-hub/
├── README.md        ← このファイル（全体の見取り図）
├── CATALOG.md       ← ★全データの目録（何がGoogle Driveのどこにあるか一覧）
├── catalog.csv      ← プログラム・AI検索用の目録CSV
├── AGENTS.md        ← ★Antigravity / ChatGPT Pro 共通の運用・レビュー・監視ルール
├── GEMINI.md        ← Antigravity 固有ルール
├── lab-notes/       ← ★研究記録・実験日誌（日付順）
├── reviews/         ← AI同士の相互レビュー・監査レポート
└── src/             ← 制御・解析・CAD生成コード
    ├── lua/         ← ArduPilot Lua スクリプト
    ├── params/      ← パラメータ・ウェイポイント
    ├── analysis/    ← ログ解析・Gazebo検証スクリプト
    └── cad_scripts/ ← VU200 水密容器 CAD生成スクリプト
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

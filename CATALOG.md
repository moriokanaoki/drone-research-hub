# 研究データ目録（Master Catalog）

最終更新：2026-12-20  
Google Drive ルート：[Drone_Research_Master](https://drive.google.com/drive/folders/1EHUaz3NMOGYKdV6Dulj5i9cSifb6N9Yf)（アカウント：`pmma.c19504@gmail.com`）

> 各ZIPアーカイブの隣には、中身1ファイルごとの名前・サイズ・更新日時を一覧化した `*_MANIFEST.csv` を配置しています。重いZIPをダウンロードしなくても、人間もAIも中身を検索できます。

---

## 1. フライトログ・実機実験（`01_flight_logs/`）

| ID | データセット名 | 内容概要 | ファイル数 | 元サイズ | 保存形式・サイズ | Google Drive フォルダ | SHA-256（先頭16桁） | 元PCパス |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-001` | MP_logs_HEXAROTOR | Mission Planner ヘキサローターログ一式（`.tlog`/`.rlog`/`.bin`/`.jpg`） | 1,328 | 1,728.0 MB | ZIP (841.3 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `4804c0726987b26f` | `OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR` |
| `DS-002` | MP_logs_QUADROTOR | Mission Planner クアッドローターログ一式 | 516 | 804.6 MB | ZIP (399.4 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `1106fb1c1bb785f2` | `OneDrive/ドキュメント/Mission Planner/logs/QUADROTOR` |
| `DS-003` | MP_logs_SITL | Mission Planner SITL シミュレーションログ一式 | 108 | 629.2 MB | ZIP (333.5 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `859d4db6132209ec` | `OneDrive/ドキュメント/Mission Planner/logs/SITL` |
| `DS-004` | MP_logs_ADSB | Mission Planner ADSB ログ | 36 | 11.9 MB | ZIP (5.7 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `0a1ea5d4a6482538` | `OneDrive/ドキュメント/Mission Planner/logs/ADSB` |
| `DS-005` | MP_logs_SMALL | Mission Planner SMALL 機体ログ | 207 | 1.0 MB | ZIP (0.3 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `93b0d2e960412a9c` | `OneDrive/ドキュメント/Mission Planner/logs/SMALL` |
| `DS-006` | MP_logs_FIXED_WING | Mission Planner 固定翼ログ | 3 | 0.5 MB | ZIP (0.3 MB) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `32869543c73603dd` | `OneDrive/ドキュメント/Mission Planner/logs/FIXED_WING` |
| `DS-007` | Mission Planner 設定XML | `config.xml`, ジョイスティック設定XML, `stats.xml` ＋ `MP_logs_MANIFEST.csv` | 5 | 0.2 MB | 個別ファイル | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | — | `OneDrive/ドキュメント/Mission Planner/` |
| `DS-008` | 20261121LOG | 2026-11-21 実機ログ（HEXAROTOR / SMALL の `.tlog` 等） | 30 | 30.3 MB | ZIP (14.4 MB) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `d21b70a551f8bcb7` | `OneDrive/デスクトップ/20261121LOG` |
| `DS-009` | Hexa飛行確認_オフライン資料_20261016 | 2026-10-16 Hexa飛行確認オフライン資料 | 12 | 4.8 MB | ZIP (2.5 MB) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `0496f01c02223e1e` | `OneDrive/デスクトップ/Hexa飛行確認_オフライン資料_20261016` |
| `DS-010` | 20261105_実機モータ確認_空水Lua472 | 2026-11-05 実機モータ確認・空水Lua 4.7.2 | 6 | 0.1 MB | ZIP (0.02 MB) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `cb82ed2a2148585c` | `OneDrive/デスクトップ/20261105_実機モータ確認_空水Lua472` |
| `DS-011` | 明日用_A-B_空中比較_20261121 ＋ Lua 2件 | A-B空中比較資料＋ `reference_both_immediate_30deg.lua`, `tilt15_both_immediate_30deg_diag.lua`（GitHub `src/lua/` にも同期済） | 12 | 0.1 MB | ZIP + 個別ファイル | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `08fa110188d32460` | `OneDrive/デスクトップ/` |
| `DS-012` | Downloads・ホーム直下ログ＆パラメータ | 2026-02-07/08 `.tlog` (80MB), `home_mav.*`, `kakuninnsite.param`, `normal_Hexa*.lua`, `四角形*.waypoints` | 10 | 84.7 MB | 個別ファイル | [03_downloads_and_home_logs](https://drive.google.com/drive/folders/1Gjq5hBSldM1VhvTlfoOfCbt4Hehn0SdP) | — | `Downloads/` & `C:/Users/naoki/` |

---

## 2. ChatGPT Codex 作成プロジェクト（`02_codex_projects/`）

| ID | データセット名 | 内容概要 | ファイル数 | 元サイズ | 保存形式・サイズ | Google Drive フォルダ | SHA-256（先頭16桁） | 元PCパス |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-013` | 2026-06-10 Hexa / Tilt15 解析 | binlog経路誤差解析、10m四角形ミッション比較、ポスター用図表一式（※主要Pythonスクリプトは GitHub `src/analysis/2026-06-10_hexa_tilt15/` にも同期済） | 328 | 96.3 MB | ZIP (22.2 MB) + `MANIFEST.csv` | [2026-06-10_hexa_tilt15_analysis](https://drive.google.com/drive/folders/1WkbTSX0dl42gNmde7EQrrNOq8b5U3CEV) | `64f9cf9abc58d3d3` | `Documents/Codex/2026-06-10/txt` |
| `DS-014` | 2026-11-24 空水ブイ・深度センサ・Gazebo統合 | BlueROV深度センサ・単一GPS切替・Gazebo SITL検証成果物（HTML/動画/手順書は個別配置）＋ `work` 全ファイルZIP（※主要スクリプトは GitHub `src/analysis/2026-11-24_buoy_depth/` に同期済） | 2,148 | 165.3 MB | 個別成果物10件 + ZIP (69.7 MB) | [2026-11-24_buoy_aircraft_depth_gazebo](https://drive.google.com/drive/folders/1kmI12P1YVXE9M6OKUQL6z0gHMm_Qz35j) | `b7c4f7c9ec7ee2bc` | `Documents/Codex/2026-11-24/new-chat` |
| `DS-015` | 2026-12-02 VU200 水密容器 CAD＆購入一覧 | VU200 STEP/STL/SVG/PNG/購入一覧Excel＋生成スクリプト（※1.15GBのPythonライブラリ環境 `cadlibs/` のみ除外、スクリプトは GitHub `src/cad_scripts/vu200/` に同期済） | 81 | 45.6 MB | ZIP 2件 (10.7 MB) + Excel/PNG直接配置 | [2026-12-02_vu200_waterproof_enclosure](https://drive.google.com/drive/folders/1AJFGNTjfd5v1xUH-Dv0Kpn8tGE3kv5hT) | `f42ad1bf6ce800ad` / `87329579effacab9` | `Documents/Codex/2026-12-02/referenced-chatgpt-conversation-this-is-an` |

---

## 3. 論文・NOKIMO退避目次・CAD・手順書（`03_thesis_and_docs/`）

| ID | データセット名 | 内容概要 | ファイル数 | 元サイズ | 保存形式・サイズ | Google Drive フォルダ | SHA-256 | 元PCパス |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-016` | 修論チェック・NOKIMO退避目次・発表資料 | `Fitz_修論*`, `NOKIMO_退避目次と復元手順`（第1・第2版）, `master_thesis_project_summary_20260826`, M1中間発表シート, `ぽすた.pdf`, `Arducopter-stamp用.docx` | 12 | 1.3 MB | 個別ファイル | [01_thesis_and_nokimo](https://drive.google.com/drive/folders/1-QJt0hm6BSenfsKygEqmpnmZa-XWkdzB) | — | `Documents/`, `NOKIMO_研究データ退避/`, `Desktop/`, `Downloads/` |
| `DS-017` | CAD・3Dプリントモデル集 | `クアッドプレーン1.f3d`, `ドローン_ジョイント.f3z`, `アタッチメント.f3d/.stl`, `クランプ20260911.stl/.gcode`, `drone_frame_mesh_for_reel.3mf`, `reel_assembled.glb` | 8 | 16.7 MB | 個別ファイル | [02_cad_and_3d_models](https://drive.google.com/drive/folders/140nPOBi33hCVjTby3i9QBYocGEsyHs0F) | — | `Downloads/` |
| `DS-018` | 各種マニュアル・メモ・参考動画 | `buoy-aircraft-air-water-guide.pdf`, `buoy-aircraft-wiring-guide.pdf`, `1. Gazebo起動.txt`, `BLHeli Instruction.pdf`, `EMAX_BLHeli_日本語訳.docx`, `水密容器_購入希望品一覧.xlsx`, Gitコマンドメモ, 画面録画MP4 | 8 | 24.4 MB | 個別ファイル | [03_manuals_and_notes](https://drive.google.com/drive/folders/1b1YmR9iOalz9JZ3PGgXAgGG1B_drAKvF) | — | `Desktop/`, `Downloads/`, `OneDrive/ドキュメント/` |

---

## 4. 開発環境バックアップ（`05_environments_backup/`）

| ID | データセット名 | 内容概要 | ファイル数 | 元サイズ | 保存形式・サイズ | Google Drive フォルダ | SHA-256（先頭16桁） | 元PCパス |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-019` | WSL Ubuntu バックアップ（2026-05-11） | `ubuntu_backup_20260511.tar`（`wsl --import` で復元可能、稼働中 `Ubuntu-2` とは別の旧バックアップ） | 1 | 8,396.7 MB | TAR (8.20 GB) | [05_environments_backup](https://drive.google.com/drive/folders/1MITNIx0OMW3Jk-gy5jQbd_BpT_h-wNwX) | `b33547ca9d90db72` | `C:/WSL/ubuntu_backup.tar`（移行・照合後にローカル解放済） |

---

## 補足：未移行（PC残置・今後の整理候補）
* `C:/WSL/Ubuntu-2`（81.08 GB：稼働中のWSL本体）
* `OneDrive/ドキュメント/Virtual Machines/naoki_miwalab`（18.89 GB：2025-09-03最終更新）
* `C:/Users/naoki/.codex/visualizations/2026/10/07/01a11567-...`（5.8 GB / 83フォルダ：修論 `v01`〜`v07`・`outputs`・`reel_drone_integration`・`tmp` 3.0 GB等）
* `C:/hakoniwa-project`（2.22 GB）、`stampfly_ecosystem`（1.31 GB）、`Videos`（2.08 GB）
* `OneDrive/デスクトップ/naoki個人`（3.55 GB：個人フォルダ）

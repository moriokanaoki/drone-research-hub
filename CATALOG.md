# 研究データ目録（Master Catalog）

最終更新：2026-12-20（Codex 初回監査・ChatGPT Pro 総合監査反映済）  
正本CSV：[`catalog.csv`](./catalog.csv) ／ アーカイブ単位完全SHA-256正本：[`docs/ARTIFACTS_INDEX.csv`](./docs/ARTIFACTS_INDEX.csv)（全23アーカイブ：ZIP 22本＋TAR 1本）  
Google Drive ルート：[Drone_Research_Master](https://drive.google.com/drive/folders/1EHUaz3NMOGYKdV6Dulj5i9cSifb6N9Yf)（アカウント：`pmma.c19504@gmail.com`）

> **表記ルール**：
> - 容量単位はすべて **MiB**（`bytes / 1,048,576`）に統一し、バイト合計から最後に丸めています。
> - `DS-015` の 2 本の ZIP や `DS-014` の 5 本の ZIP、`DS-020`〜`DS-022` の 4 本の ZIP を含む**全23アーカイブ**は、[`docs/ARTIFACTS_INDEX.csv`](./docs/ARTIFACTS_INDEX.csv) で **1アーカイブ1行の完全64桁SHA-256・DriveファイルID・正確なバイト数**を追跡できます。
> - Antigravity で新規アーカイブ化した 14 本の ZIP は、全ファイル一覧（`docs/manifests/*.csv`）とも紐付けています。

---

## 1. フライトログ・実機実験（`01_flight_logs/`）

| ID | データセット名 | 内容概要 | 論理件数 | 元サイズ | 保管サイズ・形式 | Google Drive フォルダ | SHA-256（先頭16桁） | 元PCパス・状態 |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-001` | MP_logs_HEXAROTOR | Mission Planner ヘキサローターログ一式（`.tlog`/`.rlog`/`.bin`/`.jpg`） | 1,328 | 1,728.00 MiB | 841.27 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `4804c0726987b26f` | `Mission Planner/logs/HEXAROTOR`（解放済） |
| `DS-002` | MP_logs_QUADROTOR | Mission Planner クアッドローターログ一式 | 516 | 804.58 MiB | 399.37 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `1106fb1c1bb785f2` | `Mission Planner/logs/QUADROTOR`（解放済） |
| `DS-003` | MP_logs_SITL | Mission Planner SITL シミュレーションログ一式 | 108 | 629.21 MiB | 333.47 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `859d4db6132209ec` | `Mission Planner/logs/SITL`（解放済） |
| `DS-004` | MP_logs_ADSB | Mission Planner ADSB ログ | 36 | 11.86 MiB | 5.73 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `0a1ea5d4a6482538` | `Mission Planner/logs/ADSB`（解放済） |
| `DS-005` | MP_logs_SMALL | Mission Planner SMALL 機体ログ | 207 | 0.98 MiB | 0.27 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `93b0d2e960412a9c` | `Mission Planner/logs/SMALL`（解放済） |
| `DS-006` | MP_logs_FIXED_WING | Mission Planner 固定翼ログ | 3 | 0.52 MiB | 0.26 MiB (ZIP) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | `32869543c73603dd` | `Mission Planner/logs/FIXED_WING`（解放済） |
| `DS-007` | Mission Planner 設定XML＋一覧CSV | 設定XML 4件（`config.xml`, `joystick*.xml`, `stats.xml`）＋生成した `MP_logs_MANIFEST.csv` 1件（計5件） | 5 | 0.20 MiB | 0.20 MiB (個別) | [01_mission_planner](https://drive.google.com/drive/folders/1JQ4KcV8Vu907vW2QV8XdwsuNviRiu7Rg) | — | `Mission Planner/`（XML 4件はPCにも残置） |
| `DS-008` | 20261121LOG | 2026-11-21 実機ログ（HEXAROTOR / SMALL の `.tlog` 等） | 30 | 30.30 MiB | 14.39 MiB (ZIP) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `d21b70a551f8bcb7` | `OneDrive/デスクトップ/20261121LOG`（解放済） |
| `DS-009` | Hexa飛行確認_オフライン資料_20261016 | 2026-10-16 Hexa飛行確認オフライン資料 | 12 | 4.79 MiB | 2.45 MiB (ZIP) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `0496f01c02223e1e` | `OneDrive/デスクトップ/Hexa飛行確認_...`（解放済） |
| `DS-010` | 20261105_実機モータ確認_空水Lua472 | 2026-11-05 実機モータ確認・空水Lua 4.7.2 | 6 | 0.05 MiB | 0.02 MiB (ZIP) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `cb82ed2a2148585c` | `OneDrive/デスクトップ/20261105_...`（解放済） |
| `DS-011` | 明日用_A-B_空中比較_20261121 ＋ Lua 2件 | A-B空中比較資料（ZIP内10件）＋直置き Lua 2件（`reference_both_immediate_30deg.lua`, `tilt15_both_immediate_30deg_diag.lua`） | 12 | 0.12 MiB | 0.05 MiB (ZIP+個別) | [02_desktop_experiments](https://drive.google.com/drive/folders/12qVePTUEC8oZY5o8JiwbpThZfEebqrAl) | `08fa110188d32460` | `OneDrive/デスクトップ/`（解放済） |
| `DS-012` | Downloads・ホーム直下ログ＆パラメータ | 2026-02-07/08 `.tlog` (80 MiB), `home_mav.*`, `kakuninnsite.param`, `normal_Hexa*.lua`, `四角形*.waypoints` | 10 | 84.74 MiB | 84.74 MiB (個別) | [03_downloads_and_home_logs](https://drive.google.com/drive/folders/1Gjq5hBSldM1VhvTlfoOfCbt4Hehn0SdP) | — | `Downloads/` & `C:/Users/naoki/`（解放済） |
| `DS-021` | 2026-11-21 B版全ログ詳細解析＋先生向け資料 | `20261121_B_全ログ解析`（全22件ZIP）＋プレビュー直置き（詳細解析PDF/HTML・Gazebo再生HTML）＋`先生向け_B版の制御とモータ配分.pdf` | 23 | 1.25 MiB | 1.04 MiB (ZIP+プレビュー4) | [20261121_B_full_analysis](https://drive.google.com/drive/folders/1yxY_IZ_nXgfXlW0VhjODFPb_F2D-bpvj) | `83697223617c760d` | `.codex/visualizations/.../20261121_B_全ログ解析`（**原本残置**） |

> **Mission Planner 棚卸し件数との突合（2,213件 vs 2,198件 ＝ 差15件の内訳と処置）**：
> - **4件**：`Mission Planner/` 直下の設定XML → `DS-007` としてバックアップ済み（かつPCにも残置）
> - **11件**：`Mission Planner/logs/` 直下（機体別サブフォルダ外）にあった `.gpsbase` ファイル（合計約 0.5 MiB）。機体別フォルダ単位でZIP化したため**アーカイブ対象外のまま、親フォルダ `Mission Planner/logs` 解放に伴いローカル削除**（※OneDrive 配下だったため Web 版 OneDrive のごみ箱に30日間保持の可能性あり）。フライトログ（`.tlog`/`.rlog`/`.bin`）の欠損は 0 件。

---

## 2. ChatGPT Codex 作成プロジェクト（`02_codex_projects/`）

| ID | データセット名 | 内容概要 | 論理件数 | 元サイズ | 保管サイズ・形式 | Google Drive フォルダ | SHA-256（先頭16桁） | 元PCパス・状態 |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-013` | 2026-06-10 Hexa / Tilt15 解析 | binlog経路誤差解析、10m四角形ミッション比較、ポスター用図表一式（※主要Pythonスクリプトは `src/analysis/2026-06-10_hexa_tilt15/` にも同期済） | 328 | 96.28 MiB | 22.16 MiB (ZIP) | [2026-06-10_hexa_tilt15_analysis](https://drive.google.com/drive/folders/1WkbTSX0dl42gNmde7EQrrNOq8b5U3CEV) | `64f9cf9abc58d3d3` | `Documents/Codex/2026-06-10/txt`（解放済） |
| `DS-014` | 2026-11-24 空水ブイ・深度センサ・Gazebo統合 | 個別成果物10件（HTML/動画/手順書/既存配布ZIP 4件）＋ `work` 全ファイルZIP（2,138件、WSL由来の壊れた `sonar` リンク5件のみ除外） | 2,148 | 165.33 MiB | 86.46 MiB (個別10+ZIP) | [2026-11-24_buoy_aircraft_depth_gazebo](https://drive.google.com/drive/folders/1kmI12P1YVXE9M6OKUQL6z0gHMm_Qz35j) | `b7c4f7c9ec7ee2bc` | `Documents/Codex/2026-11-24/new-chat`（解放済） |
| `DS-015` | 2026-12-02 VU200 水密容器 CAD＆購入一覧 | `outputs` ZIP（27件）＋ `work` スクリプトZIP（54件、`cadlibs/` 1.15 GiB除外）＋ 閲覧用Excel/PNG直置き7件（※7件は `outputs` ZIPと同一原本のプレビュー用複製） | 81 | 45.64 MiB | 11.16 MiB (ZIP 2+プレビュー7) | [2026-12-02_vu200_waterproof_enclosure](https://drive.google.com/drive/folders/1AJFGNTjfd5v1xUH-Dv0Kpn8tGE3kv5hT) | outputs: `f42ad1bf6ce800ad`<br>work: `87329579effacab9` | `Documents/Codex/2026-12-02/...`（解放済） |
| `DS-022` | 2026-12-16 VU200 R6 最新設計一式 | `20261216_vu200_R6`（全63件ZIP＋`00_最初に読む.txt`直置き）＋配布ZIP `VU200_R6_B_巻取軸と止水_最終購入表付.zip`（50件） | 64 | 42.60 MiB | 17.14 MiB (ZIP 2+txt 1) | [2026-12-16_vu200_R6_latest](https://drive.google.com/drive/folders/14QU4S6sW8sqkKbK8NQsxEkF-PYB2zdu4) | full: `db9b51d7010807a8`<br>R6_B: `86e99c72b01c8bdf` | `.codex/visualizations/.../outputs/20261216_vu200_R6`（**原本残置**） |

---

## 3. 論文・NOKIMO退避目次・CAD・手順書（`03_thesis_and_docs/`）

| ID | データセット名 | 内容概要 | 論理件数 | 元サイズ | 保管サイズ・形式 | Google Drive フォルダ | 証跡 | 元PCパス・状態 |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-016` | 修論チェック・NOKIMO退避目次・発表資料 | `Fitz_修論*`, `NOKIMO_退避目次と復元手順`（第1・第2版）, `master_thesis_project_summary_20260826`, M1中間発表シート, `ぽすた.pdf`, `Arducopter-stamp用.docx` | 12 | 1.26 MiB | 1.26 MiB (個別) | [01_thesis_and_nokimo](https://drive.google.com/drive/folders/1-QJt0hm6BSenfsKygEqmpnmZa-XWkdzB) | `UPLOAD_RECEIPT_2026-12-20.csv` | `NOKIMO_研究データ退避/` 2件のみPC残置、他は解放済 |
| `DS-017` | CAD・3Dプリントモデル集 | `クアッドプレーン1.f3d`, `ドローン_ジョイント.f3z`, `アタッチメント.f3d/.stl`, `クランプ20260911.stl/.gcode`, `drone_frame_mesh_for_reel.3mf`, `reel_assembled.glb` | 8 | 16.72 MiB | 16.72 MiB (個別) | [02_cad_and_3d_models](https://drive.google.com/drive/folders/140nPOBi33hCVjTby3i9QBYocGEsyHs0F) | `UPLOAD_RECEIPT_2026-12-20.csv` | `Downloads/`（解放済） |
| `DS-018` | 各種マニュアル・メモ・参考動画 | `buoy-aircraft-air-water-guide.pdf`, `buoy-aircraft-wiring-guide.pdf`, `1. Gazebo起動.txt`, `BLHeli Instruction.pdf`, `EMAX_BLHeli_日本語訳.docx`, `水密容器_購入希望品一覧.xlsx`, Gitコマンドメモ, 画面録画MP4 | 8 | 24.35 MiB | 24.35 MiB (個別) | [03_manuals_and_notes](https://drive.google.com/drive/folders/1b1YmR9iOalz9JZ3PGgXAgGG1B_drAKvF) | `UPLOAD_RECEIPT_2026-12-20.csv` | `OneDrive/ドキュメント/` PDF 2件残置、他は解放済 |
| `DS-020` | 最新修士論文 v11 指導確認用一式＋v10精査記録 | `修士論文_統合原稿_v11_指導確認用.docx/.pdf`, `修士論文_v11_根拠資料.zip`, `修士論文_v11_指導所見.md`, `修士論文_v10_内容精査記録.md` | 5 | 9.36 MiB | 9.36 MiB (個別5件) | [20261214_thesis_v11_指導確認](https://drive.google.com/drive/folders/1zXhsk3DNj-zWAxUv0oEMf8KewPN3K_Hq) | [`UPLOAD_RECEIPT_ISSUE002_2026-12-20.csv`](./docs/UPLOAD_RECEIPT_ISSUE002_2026-12-20.csv) | `.codex/visualizations/.../outputs/20261214_thesis_v11_指導確認`（**原本残置**） |

---

## 4. 開発環境バックアップ（`05_environments_backup/`）

| ID | データセット名 | 内容概要 | 論理件数 | 元サイズ | 保管サイズ・形式 | Google Drive フォルダ | SHA-256（先頭16桁） | 証跡・状態 |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- |
| `DS-019` | WSL Ubuntu バックアップ（2026-05-11） | `ubuntu_backup_20260511.tar`（`8,804,536,320` bytes、`wsl --import` で復元可能、稼働中 `Ubuntu-2` とは別の旧バックアップ） | 1 | 8,396.66 MiB | 8,396.66 MiB (TAR) | [05_environments_backup](https://drive.google.com/drive/folders/1MITNIx0OMW3Jk-gy5jQbd_BpT_h-wNwX) | `b33547ca9d90db72` | [`UPLOAD_RECEIPT_DS019_2026-12-20.csv`](./docs/UPLOAD_RECEIPT_DS019_2026-12-20.csv)（完全SHA-256・Drive ID記録済／ローカル解放済） |

---

## 補足：未移行（PC残置・今後の整理候補）
* `C:/WSL/Ubuntu-2`（81.08 GiB：稼働中のWSL本体）
* `OneDrive/ドキュメント/Virtual Machines/naoki_miwalab`（18.89 GiB：2025-09-03最終更新）
* `C:/Users/naoki/.codex/visualizations/2026/10/07/01a11567-...`（5.80 GiB / 83フォルダ：うち最新修論 `v11`・`20261121_B_全ログ解析`・`VU200 R6` は **`DS-020`〜`DS-022` として Google Drive 退避・照合済**；残る `master_thesis_v01`〜`v07`・`VU200 R2〜R5`・`reel_drone_integration`・`tmp` 3.01 GiB 等はPC残置）
* `C:/hakoniwa-project`（2.22 GiB）、`stampfly_ecosystem`（1.31 GiB）、`Videos`（2.08 GiB）
* `OneDrive/デスクトップ/naoki個人`（3.55 GiB：個人フォルダ）

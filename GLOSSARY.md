# GLOSSARY（用語集・識別番号体系）

最終更新：2026-12-20

---

## 1. 研究管理の識別番号体系（ID Rules）

すべての識別番号は**一意**とし、廃止した場合も欠番を再利用しません。

| 接頭辞 | 対象 | 採番形式 | 正本・管理場所 |
| :--- | :--- | :--- | :--- |
| **`DS`** | データセット（Google Drive 保存単位） | `DS-001`, `DS-002`, ... | [`catalog.csv`](./catalog.csv) / [`CATALOG.md`](./CATALOG.md) |
| **`EXP`** | 実機試験（地上ベンチ・飛行・実水域） | `EXP-YYYYMMDD-NN`（例：`EXP-20261121-01`） | [`EXPERIMENTS.md`](./EXPERIMENTS.md) / [`lab-notes/`](./lab-notes/) |
| **`SIM`** | 数値検証・SITL / Gazebo・静的解析 | `SIM-YYYYMMDD-NN`（例：`SIM-20261125-01`） | [`EXPERIMENTS.md`](./EXPERIMENTS.md) / [`lab-notes/`](./lab-notes/) |
| **`DES`** | 機構・CAD・回路・システム設計 | `DES-<領域>-NN`（例：`DES-VU200-01`, `DES-REEL-01`） | [`RESEARCH_OVERVIEW.md`](./RESEARCH_OVERVIEW.md) / [`STATUS.md`](./STATUS.md) |
| **`DEC`** | 設計・方式・運用の意思決定 | `DEC-001`, `DEC-002`, ... | [`DECISIONS.md`](./DECISIONS.md) |
| **`REV`** | AI または人間による監査・レビュー | `REV-YYYYMMDD-NN`（例：`REV-20261220-01`） | [`reviews/`](./reviews/) |
| **`ISSUE`** | 未解決課題・リスク・保留事項 | `ISSUE-001`, `ISSUE-002`, ... | [`STATUS.md`](./STATUS.md) / [`ROADMAP.md`](./ROADMAP.md) |

---

## 2. 研究・機体・制御用語

| 用語 / 略語 | 意味・本研究での位置づけ |
| :--- | :--- |
| **Tilt15（固定傾斜六発機）** | ロータを 15° 固定傾斜させた 6 発マルチコプタ（ArduCopter 6DoF フレーム `FRAME_CLASS=16`）。 |
| **A版（`A_native_472.lua`）** | ArduCopter 4.7.2 の C++ 6DoF 配分（水平係数 3.0）と PWM 連携を用い、v18 の姿勢目標受渡し・診断を組み合わせた比較版。 |
| **B版（`B_air_water_tilt15_472_v18.lua`）** | Lua 側で空中配分（水平係数 4.2）および空水切替（AIR / STOP / WATER）を行う版。`v18_gps` は単一GPS・深度センサ連携対応版。 |
| **LEAN / LEVEL** | 機体を傾けて水平移動する通常風制御（`LEAN`）と、機体を水平に保ちつつ直接水平推力で移動する制御（`LEVEL`）。 |
| **AIR / STOP / WATER** | プロポ RC10（SC等）で切り替える空水媒体モード。安全のため STOP 滞在・スロットル条件を経て遷移する設計。 |
| **AWRT** | B版 Lua が記録するランタイム診断ログ（出力 API へ渡した指令値・連番・間隔。実ロータ回転数とは別）。 |
| **2系統GPS方式（11/24）** | 機体 u-blox を `GPS1` に残し、ブイ＋ソナー合算 NMEA を `GPS2` に入れて `GPS_AUTO_SWITCH=1` で切り替える先行検証方式（`SIM-20261124-01`）。 |
| **単一GPS方式（11/25）** | `GPS1` 1系統のみを使い、機体 Lua の `AW_GPS_SRC` に連動して上側ラズパイが AIR（生GPS）と WATER（合算位置）を切り替える現行候補方式（`SIM-20261125-01`）。 |
| **AW_GPS_SRC / AW_DPT_IN / AW_VERT_M** | MAVLink `NAMED_VALUE_FLOAT` の独自メッセージ。それぞれ空水GPSソース通知、下側Piからの深度入力、Mission Planner Quick欄（`MAV_AW_VERT_M`）への共用高度・深度出力。 |
| **Bar30 / Bar02（MS5837）** | Blue Robotics 製の水圧・深度センサ（I2C アドレス `0x76`）。 |
| **VU200** | 呼び径 200 の塩ビ規格管をベースとした水密容器シリーズ（12/02 初期版は `DS-015`、R2〜R6 改訂版はPCローカル保管中）。 |
| **BIN / TLOG / RLOG** | ArduPilot のオンボード DataFlash ログ（`.bin`）、Mission Planner のテレメトリログ（`.tlog`）、生テレメトリログ（`.rlog`）。 |
| **SITL / Gazebo** | ArduPilot の Software-In-The-Loop シミュレータおよび物理シミュレータ。実機検証とは厳密に区別する。 |
| **MiB / GiB** | 2進接頭辞による容量単位（`1 MiB = 1,048,576 bytes`）。本リポジトリの目録容量は MiB に統一。 |

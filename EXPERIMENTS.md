# EXPERIMENTS（実機試験・数値検証台帳）

最終更新：2026-12-20  
※ **「実機検証（`EXP-*`）」** と **「数値検証・SITL/Gazebo（`SIM-*`）」** を厳密に分離し、実験当日の使用が直接確認できないファイルは必ず **`候補`** と明記しています。推測で実験結果を作成していません。

---

## 1. 実機試験一覧（`EXP-*`）

### `EXP-20261121-01`：2026-11-21 固定傾斜六発機 B版v18 空中実機試験（通常風・Stabilize）
- **分類**: 実機検証（空中のみ；水中切替なし）
- **対象ハードウェア / FW（BIN直接確認）**: Pixhawk 6C（Mini）、`ArduCopter V4.7.2 (fb773567)`
- **関連データセット**: `DS-008`（`20261121LOG.zip`）、`DS-011`（`明日用_A-B_空中比較_20261121.zip`）、`DS-012`（`kakuninnsite.param` ※候補）、PCローカル `.codex/.../20261121_B_全ログ解析/`（未移行：`ISSUE-002`）

#### 当日使用の紐付け（確認済み vs 候補）

| 区分 | 確認状況 | ファイル・記録 | 所在・証跡 | 備考 |
| :--- | :--- | :--- | :--- | :--- |
| **生BIN（主ログ）** | **確認済み** | `HEXAROTOR/1/2026-11-21 14-02-45.bin`（1,798,144 bytes） | `DS-008` (`20261121LOG.zip`)<br>SHA-256: `741305c15ce115f1be99d384a8837265ce88dc50bc14f3a16aabc303d7490a74` | Pixhawk6C / Copter 4.7.2 (`fb773567`)、GPS1 u-blox 230400 bps（276件すべてGPS1）、RC10=1935 µs（553件すべて＝水中切替なし）、`AWRT` 記録あり |
| **生BIN（別ファイル）** | **候補** | `HEXAROTOR/1/300 1980-01-01 9-00-00.bin`（987,136 bytes） | `DS-008` (`20261121LOG.zip`) | 2026-11-21 12:31:50 保存（GPS時刻未同期状態）。当日どの試行に対応するか未突合 |
| **生TLOG / RLOG** | **確認済み（当日取得群）** | `HEXAROTOR/1/2026-11-21 12-08-13` 〜 `14-07-48`（9組）、`SMALL/2026-11-21 14-00-34`（1組） | `DS-008` (`20261121LOG.zip`)、一覧は `docs/manifests/02_desktop_experiments_desktop_experiments_MANIFEST.csv` | `14-01-19.tlog` / `14-07-48.tlog` が 14:02 BIN 前後に該当。各TLOGと個別試行（地上確認/飛行）の1対1対応表は未作成 |
| **使用パラメータ（BIN内確認値）** | **確認済み** | `GPS1_TYPE=1`, `GPS2_TYPE=0`, `GPS_PRIMARY=0`, `GPS_AUTO_SWITCH=1`, `SERIAL3/4_PROTOCOL=5`, `SERIAL3/4_BAUD=230`, `SERIAL1/2_PROTOCOL=2`, `SERIAL1/2_BAUD=57`, `EK3_SRC1_POSXY/VELXY/VELZ=3`, `POSZ=1` | `DS-014`（`ドローンとソナーの統合検証.txt` による14:02 BIN復号値） | 当日の実配線・空き端子は未確認 |
| **パラメータファイル** | **候補** | `src/params/kakuninnsite.param`（2026-11-21 12:12 保存、`SCR_LD_CHECKSUM=2503390`）<br>`DS-011` `設定差分_STAGE0.param` | `DS-012`, `DS-011`, GitHub `src/params/` | 14:02 BIN 内の全パラメータダンプとの完全一致は未照合（`設定差分_STAGE0.param` は差分のみ） |
| **使用Lua** | **候補（事前配布版は確認済、SD内実体CRC照合は未確認）** | `B_air_water_tilt15_472_v18.lua`（33,366 bytes、SHA-256: `e2cb0465c63f80be3babe47ee9f3628ccb37131639de15b7454758f436f5d50c`）<br>`A_native_472.lua`（32,752 bytes、SHA-256: `41a2cdb0...` ※当日実機飛行の有無自体が未確認） | `DS-011` (`明日用_A-B_空中比較_20261121.zip`)、修論 v11 根拠資料ZIP（`F007` / `F013`） | 14:02 BINでB版の `AWRT` 指令は記録されているが、SDカードに載っていた実体ファイルと `F007` の完全一致・`SCR_LD_CHECKSUM=2503390` との照合は未確認。GitHub `src/lua/` の4本（`normal_Hexa*.lua`, `reference_both_immediate_30deg.lua`, `tilt15_both_immediate_30deg_diag.lua`）は **11/21当日使用未確認（別系・候補外）** |
| **解析結果** | **確認済み（Drive `DS-021` 退避済＋PCローカル残置）** | `B版_全ログ詳細解析.pdf`, `詳細解析.html`, `SITL_Gazebo_実機入力再生.html`, `SITL_Gazebo_再生比較.json`, `replay_*.csv`（16本）, `全メッセージ種別.csv`, `全数値項目の統計.csv`, `先生向け_B版の制御とモータ配分.pdf` | Google Drive `DS-021`（[20261121_B_full_analysis](https://drive.google.com/drive/folders/1yxY_IZ_nXgfXlW0VhjODFPb_F2D-bpvj)）＋ PCローカル `.codex/.../20261121_B_全ログ解析/`（原本残置） | 通常風1飛行で Lua 指令が記録される中でロール誤差が増加。電圧はロール極値より前に低下し、最低値は極値の後に記録（修論 v11 所見記載） |
| **修論 v11 該当箇所** | **確認済み** | 要旨、`1.3〜1.5`、`2.2`、`3.2`、`4.6.2`、`7.11〜7.14`、`8.4`、`8.11`、`9.1` 節 | PCローカル `20261214_thesis_v11_指導確認/修士論文_v11_指導所見.md` および `修士論文_統合原稿_v11_指導確認用.pdf/.docx` | 当日の離陸質量・バッテリ・推進器記録、負荷時ロータ別RPM/推力校正、風・接触記録は不足（指導確認課題） |

---

## 2. 数値検証・SITL / Gazebo 試験一覧（`SIM-*`）

### `SIM-20261220-01`　Antigravity による PR #3 の隔離 SITL
- [試験報告](./lab-notes/2026-12-20_ISSUE001_v18安全修正S6-S3と隔離SITL検証.md)。対象 `6f93ccf`。4条件を各1試行。生ログの所在と注入差分は要補足。実機適用保留。

### `SIM-20261220-02`　Codex による v18 の再現試験
- [研究ノート](./lab-notes/2026-12-20_ISSUE001_PR2_PR3再監査とv18隔離試験.md)。PR #2 の構成記録、PR #3 原文と修正候補 C1 を比較。地上相当の隔離試験。実機・飛行性能は未検証。
- [再監査 REV-20261220-03](./reviews/2026-12-20_ISSUE001_PR2_PR3_by_codex.md)。対象は `ISSUE-001`、関連データは `DS-008`、`DS-011`、`DS-012`、`DS-021`。

### `SIM-20261220-03`　純正 4.7.2 空中専用 Lua 隔離試作（`cand1`〜`cand5`）と Codex / Antigravity 監査まとめ
- [研究ノート](./lab-notes/2026-12-20_ISSUE001_純正472空中専用Lua試作cand1-cand5と隔離検証まとめ.md) ／ [Rev3 監査レポート](./reviews/2026-12-20_ISSUE001_cand3_audit_rev3.md) ／ [Rev4 補足](./reviews/2026-12-20_ISSUE001_cand3_param_provenance_rev4.md) ／ 隔離候補 [`experimental/issue-001-air-only-hold/`](./experimental/issue-001-air-only-hold/)。
- 生証跡・Codex 配布 ZIP 一式：Google Drive [2026-12-20_ISSUE001_audit_and_air_candidates](https://drive.google.com/drive/folders/1ckmm0pulvkxeXNzN_DcSHGg_6PV1ofTR)（Antigravity ZIP `d948c5cd...`）。STOP 跨ぎ・400 Hz 6 軸混在未解決のため**実機適用・飛行保留（`HOLD`）**。

### `SIM-20261120-01`：2026-11-20 A版 vs B版 空中比較 SITL / Gazebo 事前検証（11/21実機準備）
- **分類**: 数値検証（SITL / Gazebo；名目モデル 7 kg、最大推力 40 N/ロータ、ArduCopter 4.7.2）
- **対象**: A版（`A_native_472.lua`：C++ 6DoF配分・水平係数 3.0） vs B版（`B_air_water_tilt15_472_v18.lua`：Lua空中配分・水平係数 4.2）
- **確認済み結果**（`v18_ab_20261121/検証結果.txt` および 修論 v11 `recheck_results.json`）：
  - 水平入力方向・モード・5°以内：A `16/16`、B `16/16`（方向試験の最大傾き：A `1.14°`、B `0.25°`；移動距離中央値：A `1.16 m`、B `1.25 m`）
  - スティック保持中の SD 切替（8区間）：初回 A 最大傾斜 `5.08°`（高度変化 `0.031 m`）、B 最大傾斜 `5.64°`（高度変化 `0.071 m`）／再試験（`F033`）A `5.08°`、B `5.66°`
  - 制約：係数・水平入力平滑化・姿勢要求処理が同時に異なるため、配分アルゴリズム単独の因果比較ではない。
- **関連**: `DS-011`, 修論 v11 根拠資料ZIP（`F007`, `F008`, `F013`, `F033`, `check_v11.py`）

---

### `SIM-20261124-01`：2026-11-24 空水ブイ「2系統GPS方式」SITL 受信・EKF切替検証
- **分類**: 数値検証（ArduCopter 4.7.2 非アーム・静止SITL、標準 quad モデル）
- **方式構成**:
  - 機体の既存 u-blox を `GPS1`（`GPS1_TYPE=1`）に維持
  - ブイGPS＋ソナー水平変位の合算 NMEA（1 Hz）を `SERIAL4`（`SERIAL4_PROTOCOL=5`, `SERIAL4_BAUD=115`）経由で `GPS2`（`GPS2_TYPE=5`）へ投入、`GPS_AUTO_SWITCH=1` で切替
- **検証範囲と結果**（`DS-014` `ドローンとソナーの統合検証.txt`、`統合検証_試験ログと再現コード.zip`）：
  - 11/21実機設定再現（`GPS2_TYPE=0`）：`GPS2_RAW` 受信 0 件
  - 2系統有効化（88秒静止試行）：
    - 0〜30秒：両方測位、u-blox確立後に GPS1 選択（北方向 `-0.01 m`）
    - 30〜49秒：GPS1無効化 → 約 `30.37 秒` で両 EKF コアが GPS2 へ切替（据置時 `-0.02 m`）
    - 49〜68秒：GPS2 へ北 `+6.0 m` 段差投入 → 推定位置 `+5.75 m`（試験中に `GPS Glitch or Compass error` 警告あり、原因未切分け）
    - 68〜88秒：GPS1 復帰 → 約 `68.37 秒` で両 EKF コアが GPS1 へ復帰（`-0.01 m`）
- **未検証範囲**: 実機制御Lua・機体運動・UART電気特性・実機統合試験・水中位置保持。
- **課題と採用状況**: ブイ側衛星数や測位品質だけでは水中推定位置の良否判定ができず、GPS自動選択と `AIR/WATER` モードの一致も保証されない。後続の 11/25 単一GPS方式（`SIM-20261125-01`）へ発展検討され、**現行候補は単一GPS方式側（2系統方式は比較・先行検証として保持）**。

---

### `SIM-20261125-01`：2026-11-25 空水ブイ「単一GPS・AIR/WATER連動方式」SITL / Gazebo 検証
- **分類**: 数値検証（ArduCopter 4.7.2 非アーム SITL / Gazebo SITL）
- **方式構成**（`DS-014` `単一GPS切替_使い方と検証結果.txt`, `単一GPS切替_B版v18_ラズパイとLua.zip`, `Gazebo_SITL_単一GPS統合_再現環境と試験ログ.zip`）：
  - 飛行中もブイとGPSアンテナが機体と共に移動する構成向け
  - フラコンの GPS 入力は **1系統のみ**（例：`GPS1_TYPE=5`, `GPS2_TYPE=0`, `SERIAL3_PROTOCOL=5`, `SERIAL3_BAUD=115`）
  - RC10（LOW=WATER / MID=STOP / HIGH=AIR）→ 機体 Lua（`B_air_water_tilt15_472_v18_gps.lua`）で成立したモードを `NAMED_VALUE_FLOAT` の `AW_GPS_SRC`（0=未確定, 1=AIR, 2=WATER）として下側→上側 MAVProxy 経由で上側ラズパイ（`127.0.0.1:14661`）へ通知
  - 上側ラズパイが AIR=生ブイGGA/RMC、WATER=ブイGPS＋ソナー水平変位（`--smooth-position` 対応）を切替出力。ソナー欠測／有効期限超過（既定 3.0 秒）／モード通知途絶（1.5 秒）時は**測位無効とし、生GPSへ飛び戻らない**
- **検証範囲と結果**:
  - 仮想 S.BUS → 上下中継 → FC S.BUS デコーダ → B版Lua → 実 MAVProxy 2プロセス → 上下位置中継 → FC `GPS1` を通した非アーム試験で以下を確認：
    - ソナー未接続時の AIR 測位（東経 `149.1652370°`）
    - STOP 非経由での WATER 要求拒否（AIR座標維持）
    - STOP 経由での WATER 成立（東へ約 40 m：`149.1656776°`）
    - ソナー途絶時の `fix_type=1`（無効化）および復帰時の `fix_type=3`
    - STOP 経由での AIR 復帰、通知重複・逆順・送信元違い・途絶・再起動
    - ※水中側で高度空欄でも単一受信側の GPS 高度欄に直前の空中値（18 m）が残存する挙動を確認（水深は表さない）
- **未検証範囲**: 実機 UART 占有状況・配線、実機水中測位精度、切替時 EKF 追従、飛行・水中の位置制御性能。
- **採用状況**: **設計・SITL上の現行候補（実機採用は非アーム地上照合・実水域試験後に判断）**。

---

### `SIM-20261125-02`：2026-11-25 BlueROV 深度センサ（Bar30/Bar02）＋単一GPS 統合模擬検証
- **分類**: 数値検証（Gazebo / SITL 模擬圧力センサ）
- **方式構成**（`DS-014` `BlueROV深度センサ_配線と表示手順.txt`, `BlueROV深度センサ_単一GPS統合版.zip`）：
  - 下側ラズパイ I2C（`0x76` / MS5837-30BA または 02BA）で水面ゼロ校正後、WATER成立時のみ圧力読取り → `AW_DPT_IN` → フラコン Lua が `AW_VERT_M`（約 4 Hz）として地上局へ送信。Mission Planner Quick 欄の `MAV_AW_VERT_M` 1枠で AIR 相対高度／WATER 深度（負値 m）を共用表示。異常・未校正時は `NaN`。
- **未検証範囲**: 実機防水、実 I2C 読取り、既知深度での絶対精度、実波による水圧変動影響。
- **採用状況**: **設計・模擬検証済（実機初回照合待ち）**。

---

### `SIM-20260628-01`：2026-06-10〜06-29 Hexa / Tilt15 経路誤差解析・ポスター図表作成
- **分類**: 数値検証・ログ解析（`DS-013`, `src/analysis/2026-06-10_hexa_tilt15/`）
- **内容**: 10m 四角形ミッション比較、WP6–9 傾斜角解析、ポスター用図表生成（※未コミット拡張付き ArduCopter 4.6.3 系の旧構成であり、現行 4.7.2 実機安全性の直接根拠とはしない）。

---

## 3. 移行時スキップされたソナー関連シンボリックリンク5件の調査結果

- **対象パス（5件）**:
  - `Documents/Codex/2026-11-24/new-chat/work/single_gps_{n7isrr5q, q3g3qsko, sp9jcz99, t_47pqx0, z9q2b7hz}/sonar`
- **調査根拠**: `DS-014` 内 `Gazebo_SITL_単一GPS統合_再現環境と試験ログ.zip` の `gazebo_check.py`（L99, L102, L108, L142–143）および `run_trial.py`
- **調査結論**:
  1. **元の参照先**: Linux 実行時に `pty.openpty()`（`make_pty(stack)`）で動的生成された一時仮想端末デバイス（`/dev/pts/<N>`）。
  2. **実体と生成目的**: 「ソナー未接続の AIR 確認」から「試験途中（`t > 13`）でのソナー UART 接続・途絶・復帰」を模擬するため、ランタイム中に `sonar_link.symlink_to(sonar_port)` で一時作成されたシンボリックリンク。
  3. **欠落の有無**: **データ実体の欠落は 0 件**。プロセス終了後に消滅する Linux 仮想端末デバイスを指すリンクであり、元の試験ランナー `run_trial.py` 自体も結果保存時に `shutil.copytree(..., ignore=shutil.ignore_patterns('sonar'))` で明示除外している。
  4. **実行・再現への影響**: **影響なし**。再現試験を実行するとスクリプトが新規 PTY と `sonar` シンボリックリンクを自動再生成する。

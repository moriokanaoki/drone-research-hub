# ISSUE-001 純正 ArduCopter 4.7.2 向け空中専用 Lua 候補（cand3）隔離検証・訂正統合レポート（Rev3）

- **作成日時**: 2026-12-20（JST）
- **対象 FW**: 純正 `ArduCopter V4.7.2 (fb773567896014da007bca58358704d4a0d8516f)` 無変更（SITL バイナリ SHA-256: `098ce8533ac605dfb09e4102fb1816daeb120d0d6447407fd4365a5275edfead`、`git status --short` クリーン）
- **判定**: **`ISSUE-001` 継続・実機適用／飛行／入水は `HOLD`（未承認・飛行用完成品ではない）**

---

## 0. 旧報告との関係および重要な訂正（上書きなし・履歴保全）

既存報告は上書きせず保全した上で、本 Rev3 を最新の統合記録とします。

| 版 | ファイル（`scratch/stock472_air_cand3_20261220_1553/`） | 本 Rev3 との関係・訂正対象 |
|---|---|---|
| Rev1 (16:01) | `CAND3_ISOLATED_VERIFICATION_REPORT_20261220.md` | 保全・失効箇所あり：①「構造限界の受容可否」の表現を**全面訂正**（下記）、② `1600` の `MOT_SPIN_MIN` 元値を `0.15` と誤記（正しくは `0.2`）、③ `1540`/`1556` の原因解釈を観測・仮説へ再分離、④ `SCR.Total_mem` 定義と `ps` `rc/stderr` 確認を補足。 |
| Rev2 (16:06) | `CAND3_FINAL_AUDIT_REPORT_20261220_REV2.md` | 保全・失効箇所あり：第 4 節の「構造限界の受容」の表現を**全面訂正**（下記）。 |
| **Rev3（本報告）** | **`CAND3_FINAL_AUDIT_REPORT_20261220_REV3.md`** | **最新の統合版**。 |

### 重大な訂正：「構造限界の受容」で飛行可とはならない
- 旧報告（Rev1 / Rev2）の「純正 4.7.2 の構造限界の受容可否」という記載を撤回・訂正します。
- **STOP 跨ぎ（書込み中〜Post-Write 上書き前の一時旧駆動 push）および 6 軸世代混在（400 Hz `calc_pwm()` 割込み）は未解決の重大安全課題であり、本人の受容や同意だけで飛行可となるものではありません。**
- これらが未解決である限り飛行判定は **`HOLD`** を維持します。解消には、**解決策の設計・独立検証・専門レビュー**が必要です。**低頻度サンプル（10〜20 Hz / 50–100 Hz 自己ログ）や当事者の同意を安全の証明に用いません。**

---

## 1. 候補パス・SHA-256・差分一覧

| 対象 | パス（`scratch/` 相対） | サイズ | SHA-256 | CRC23 |
|---|---|---:|---|---:|
| `cand1` | `B_air_only_tilt15_472_v18_cand1.lua` | 35,790 B | `c61b2fc361b9c9c7561ebf37ed0fe195832e1d0964a43b995ef3da2d7dbee452` | `376531` |
| `cand2` | `stock472_air_cand2_20261220_1518/B_air_only_tilt15_472_v18_cand2.lua` | 36,907 B | `15d4695847ecbad13cf21336795ecc0e4f3b45a845589737a33b5a60479e6b83` | `2017588` |
| **`cand3`** | `stock472_air_cand3_20261220_1553/B_air_only_tilt15_472_v18_cand3.lua` | 37,604 B | `04435b328730b37e3ef67c39ac8c5ece6b26b9ec51ee6aed74ef287face8ce91` | `290412` |
| `cand1→2` 差分 | `stock472_air_cand2_20261220_1518/cand1_to_cand2.diff` | 5,950 B | `4e5ccaadc236c863e0f843feb7148848363db29e531b425a8d47424ce3fca886` | — |
| `cand2→3` 差分 | `stock472_air_cand3_20261220_1553/cand2_to_cand3.diff` | 8,709 B | `e64410f98dab127863dc1f8dec654e0f211a2ae34c03cdbc4e21e5b009754440` | — |

- **`cand3` Windows 絶対パス**:
  `C:\Users\naoki\.gemini\antigravity\brain\fb237994-8900-4842-b28f-76feea7f7f94\scratch\stock472_air_cand3_20261220_1553\B_air_only_tilt15_472_v18_cand3.lua`

---

## 2. 独立 `AW_FMAX` 試験（`1604`）の詳細記録

- **作業領域**: `scratch/sitl_cand3_awfmax_only_20261220_1604/`（`--instance 48`, port `6240`, `SIM_ENGINE_FAIL=63, SIM_ENGINE_MUL=0`, `ARMING_CHECK=1`, force-arm 不使用、SITL 仮定として非武装時 `AW_STAGE=2/CONF=47215/TESTM=0/RLOG=1` を設定 ※現物 commissioning 証明ではない）
- **接続前 PID・リスナー照合（`listener_verified.json`）**: `child_pid=437`, `port=6240`, `listener_local_addr="00000000:1860"`, `listener_inode="342846"`, `verified_before_mavlink=true`
- **生ログ**: `work/logs/00000001.BIN`（`4,227,072 B`, SHA-256 `576668052535a8904892d52e1f1814ce611e512d8364126d57f63fac08812531`）、`cand3` 前後 SHA-256 一致
- **注入前駆動・注入時刻・応答（生 BIN 照合）**:
  - 初期パラメータ確認：`2.457 s` `MOT_SPIN_MIN=0.2`（事前改変なし）
  - 位置推定・武装：`41.607/41.609 s` `EKF3 IMU0/1 is using GPS` → `42.747 s` `Arming motors`
  - 注入前定常駆動：`47.439 s`〜 `RCOU DRV (1720..1721 µs)`、`01_steady_air_drive_before_awfmax`（20 Hz MAVLink）**`30/30` 全 6 軸 `1720..1722 µs`**
  - 単独注入：`49.152 s` `PARM AW_FMAX=25.0`（初期値 `20.0` から変更）
  - 検知・中立化：**`49.159 s`（`+7 ms`）`MSG AW status 7`** → `49.239 s` `RCOU NEU (1502..1502 µs)`、`02_after_awfmax_tamper`（20 Hz MAVLink）**`31/31` 全 6 軸 `1502 µs`**
- **終了確認（`post_exit_check.json`）**: `child_pid=437`, `child_wait_returncode=-2` (`SIGINT`), `proc_pid_exists=false`, `ps_returncode=0`, `ps_total_lines=24`, `ps_arducopter_matches=[]`, `port_listeners_after_exit=[]`

---

## 3. 全試験の成否・既知の訂正・観測と盲点の分離

### 3.1 既知の失敗・訂正履歴（すべて非上書き保全）
1. **オフライン Run 1 失敗** (`offline_run1_failed_record.txt`): PowerShell `ParserError` による `test_cand3_offline.lua` 不在、`rc64=1, rc32=1`。Run 2 (`offline_test_results.txt`, 12/12 PASS) および Run 3 (`offline_run3_param_handle_results.txt`, `Parameter:init` 失敗 fail-closed 2/2 PASS) と分離。
2. **`1534`（Try 1）**: 新規 EEPROM の `AW_STAGE=0` により `PreArm/Arm: AW: STAGE0 or commissioning incomplete` で仕様どおりネイティブアーム拒否（`summary.json` 未書出しのため `pid/inode` 未保存）。
3. **`1537`（Try 2）**: `SCR_DEBUG_OPTS=0`（`SCR=0`、実行予算未観測）・`FS_THR_ENABLE=1(RTL)`・`STOP` 滞留 `1.2 s` 不足で `02..09` 未投入・`11` は `Mode 6(RTL)` 残留（`pid=445`, `inode=271622` 保存済み）。
4. **`1540`（Try 3, `cand2`）**: SITL 完走・生 BIN (`cd621383...`) 保存、末尾パーサの `AttributeError: FreeMem` により `summary.json` 未書出し（`pid/inode` 未保存）。
5. **`1600`（`cand3` 改変試験）**: `MOT_SPIN_MIN=0.25`（元値 `0.2`）の動的検出（`+6 ms` `AW status 7`・`30/30` `1502 µs`）のみ実証。復元値 `0.1` が元値 `0.2` と不一致のため `03` が `31/31` 中立残留し、`04 AW_FMAX` は独立検出として無効（`1604` で独立再検証済み）。
6. **`1540` vs `1556` の原因解釈訂正**: 各 1 試行の `AWRT` 駆動間隔一致（`p50=11.662 ms, p95=18.326 ms`；単発最大 `19.159` vs `25.823 ms`）だけでは Lua 処理負荷を除外できず、SITL スケジューリング／`833 µs` 量子化を主因とも断定しない。性能改善は未確認。
7. **`SCR` 定義訂正**: `SCR.Total_mem` は `lua_gc` による **Lua VM 使用中メモリ量 [bytes]** であり空きメモリではない。`SCR.Runtime` は `AP_HAL::micros()` 経過時間であり VM 命令数ではない。

### 3.2 サンプリング盲点・未解決事項・実機未検証（飛行 `HOLD` 根拠）
- **サンプリング盲点**: 20 Hz MAVLink・10 Hz `RCOU`/`RCIN`/`AWDG`・50–100 Hz `AWRT` 自己ログはいずれも **400 Hz `calc_pwm()`・IOMCU・実端子 PWM 波形・ESC 応答の証明にはならない**。
- **未解決の STOP 跨ぎ・6 軸世代混在**: 純正 4.7.2 の逐次 `set_output_pwm_chan_timeout` ×6 構造に起因する 400 Hz 割込み混在・書込み中〜上書き前の STOP 跨ぎ一時旧駆動 push は**未解決のまま `HOLD`**。解消には解決策の設計・独立検証・専門レビューが必要。
- **未検証事項**: `AWST` 例外注入（S6）の純正 SITL、`cand3` の 400 Hz 計装 SITL、Gazebo 閉ループ飛行（DS-014 11 月版モデルの推力校正含む）、実機 Pixhawk 6C（プロペラ外し・ESC 動力物理遮断）での RTOS 実行時間・6 軸同時端子波形・AM32 EEPROM・現物 commissioning（`STAGE=0→1→2`）・新電源（未確認）負荷試験・コンパス／地磁気確認。
- **結論**: **`ISSUE-001` 継続・実機適用／飛行／入水は `HOLD` 維持**。

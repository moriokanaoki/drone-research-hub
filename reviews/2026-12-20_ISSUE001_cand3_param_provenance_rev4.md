# ISSUE-001 補足訂正（Rev4）：`MOT_SPIN_MIN` の原資料照合と `1600` SITL 実行値の区別

- **作成日時**: 2026-12-20（JST）
- **既存報告との関係**: `CAND3_ISOLATED_VERIFICATION_REPORT_20261220.md`（Rev1）、`CAND3_FINAL_AUDIT_REPORT_20261220_REV2.md`（Rev2）、`CAND3_FINAL_AUDIT_REPORT_20261220_REV3.md`（Rev3）を上書きせず保全した上で、**`MOT_SPIN_MIN` の原資料照合と「提供ダンプ／SITL 実行値／実機現在値」の区別**を明記する補足。
- **判定**: **`ISSUE-001` 継続・実機適用／飛行／入水は `HOLD` 維持**。

---

## 1. `MOT_SPIN_MIN` の原資料照合結果（読取専用）

| 資料 | ファイルパス | SHA-256 先頭16桁 | `MOT_SPIN_MIN` 該当行 | 役割・生成条件 |
|---|---|---|---|---|
| 提供元ダンプ（`20261220.param`） | `.user_uploaded/media_1797718952005_1fa3648b.param` | `a8ee24f0208153ce` | **L674: `MOT_SPIN_MIN,0.2`** | 2026-12-20 にユーザーから提供されたパラメータダンプ |
| ArduPilot SITL 標準設定 | `~/ardupilot-Copter-4.7.2/Tools/autotest/default_params/copter.parm` | `5e01345b45d1c619` | 記載なし（0 件） | SITL 仮想センサー等のベース設定 |
| `1600` SITL 読込設定 | `scratch/sitl_cand3_param_tamper_20261220_1600/work/sitl_cand3.parm` | `2e3a3a9b49c66a85` | **L171: `MOT_SPIN_MIN 0.2`** | `build_sitl_parm()` が `20261220.param` から `MOT_` 接頭辞でそのまま抽出し、SITL オーバーライド節では上書きしていない |
| `1604` SITL 読込設定 | `scratch/sitl_cand3_awfmax_only_20261220_1604/work/sitl_cand3.parm` | `2e3a3a9b49c66a85` | **L171: `MOT_SPIN_MIN 0.2`** | 同上 |
| `1600` 生 BIN (`PARM`) | `scratch/sitl_cand3_param_tamper_20261220_1600/work/logs/00000001.BIN` | `daf3b2cac534fa17` | `2.462 s: 0.2` → `48.079 s: 0.25` → `49.882 s: 0.1` | 当該隔離 SITL の実行値および注入履歴 |
| `1604` 生 BIN (`PARM`) | `scratch/sitl_cand3_awfmax_only_20261220_1604/work/logs/00000001.BIN` | `576668052535a890` | `2.457 s: 0.2` | 当該隔離 SITL の実行値（変更なし） |

---

## 2. 訂正と区別
1. **過去の誤記（`0.15`）の訂正**: 当方が一時「元値は `0.15`」と述べたのは未照合による誤認であり、提供元ダンプ `20261220.param`（L674）および `1600`/`1604` SITL 読込値はいずれも **`0.2`** でした。
2. **SITL 実行値と実機現在値の区別**: `1600` / `1604` 生 BIN の `0.2` はあくまで**提供ダンプ `20261220.param` を読み込んだ隔離 SITL の実行値**であり、現在の現物 Pixhawk 6C 内のライブ値は直接読出しなしに断定しません。
3. **`1600` の `04 AW_FMAX` 判定は不変（無効）**: 初期 SITL 値 `0.2` に対し `49.882 s` の復元値が `0.1` と不一致だったため、`03`・`04` とも `config_ok=false` が残留しており、`1600` の `04` は独立試験として無効のままです（独立実証は `1604` に分離済み）。

引き続き `ISSUE-001` 継続・実機適用／飛行／入水は **`HOLD`** 維持です。

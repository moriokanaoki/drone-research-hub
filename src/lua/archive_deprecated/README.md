# 旧世代 Lua スクリプト（アーカイブ・実機適用禁止）

このディレクトリに格納された 4 ファイルは、2026-12-20 の `ISSUE-001` 実機構成ヒアリングおよび Codex 初回監査（`REV-20261220-01`）の結果に基づき、**現行実機（Pixhawk 6C / ArduCopter 4.7.2 `fb773567` / AM32 50A 可逆 ESC × 6基）への適用対象外・実機適用禁止**として隔離した過去版です。

## 隔離対象（4本）
1. `normal_Hexa.lua`（可逆・水平係数ゼロ・直接推力無効化なし：`S1` 該当）
2. `normal_Hexa_real_first_test.lua`（**非可逆**・水平係数ゼロ・直接推力無効化なし：`S1` / `S2` 該当）
3. `reference_both_immediate_30deg.lua`（旧 Tilt15 非可逆系：`S2`〜`S6` 該当）
4. `tilt15_both_immediate_30deg_diag.lua`（旧 Tilt15 診断版・非可逆系：`S2`〜`S6` 該当）

## 注意事項
- **絶対に実機 SD カード（`APM/scripts/`）へコピーしないでください。**
- 現行実機の正本 Lua は親ディレクトリ [`src/lua/`](../) の `B_air_water_tilt15_472_v18.lua` 系です。

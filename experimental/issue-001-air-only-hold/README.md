# ISSUE-001 空中専用 Lua 隔離試作候補（`cand1`〜`cand5`）

> [!CAUTION]
> **実機搭載禁止・飛行保留（`HOLD`）**  
> 本ディレクトリの Lua スクリプトは純正 `ArduCopter 4.7.2 (fb773567)` 向けの隔離検証用試作候補です。  
> 純正 4.7.2 の 6 軸逐次書込み API（`SRV_Channels:set_output_pwm_chan_timeout`）に起因する **STOP 跨ぎ一時旧駆動 push** および **400 Hz 6 軸世代混在** は未解決であり、実機 Pixhawk 6C への搭載・飛行は禁止されています。`src/lua/` には配置していません。

## 収録候補とハッシュ

| 候補 | ファイル | サイズ | SHA-256 | CRC23 |
|---|---|---:|---|---:|
| `cand1` | `B_air_only_tilt15_472_v18_cand1.lua` | 35,790 B | `c61b2fc361b9c9c7561ebf37ed0fe195832e1d0964a43b995ef3da2d7dbee452` | `376531` |
| `cand2` | `B_air_only_tilt15_472_v18_cand2.lua` | 36,907 B | `15d4695847ecbad13cf21336795ecc0e4f3b45a845589737a33b5a60479e6b83` | `2017588` |
| `cand3` | `B_air_only_tilt15_472_v18_cand3.lua` | 37,604 B | `04435b328730b37e3ef67c39ac8c5ece6b26b9ec51ee6aed74ef287face8ce91` | `290412` |
| `cand4` | `B_air_only_tilt15_472_v18_cand4.lua` | 38,772 B | `b00d7c9efbfb3c47f0b0726871c753f39685f262185ac173430b39584fb931ea` | `224300` |
| `cand5` | `B_air_only_tilt15_472_v18_cand5.lua` | 39,298 B | `d3c9049fe87b5845014c7a61da6580dbc7957ca584b23ee45cc100397d45ea47` | `447978` |

詳細・生ログ（Google Drive）は [研究ノート](../../lab-notes/2026-12-20_ISSUE001_純正472空中専用Lua試作cand1-cand5と隔離検証まとめ.md) および [Rev3 監査レポート](../../reviews/2026-12-20_ISSUE001_cand3_audit_rev3.md) を参照してください。

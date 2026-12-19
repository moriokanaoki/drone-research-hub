# レビュー・監視レポート　2026-12-20 初回監査（ドラフト）

- **レビュー日**　2026-12-20（日本時間）
- **作成担当**　本人・Antigravity（移行記録）、Codex（監査ドラフト）
- **レビュー担当**　Codex。Antigravity による再確認待ち
- **対象**　取得した `origin/main` [`6c6af5ed89b632efb4e0fa480d4a61410e397e50`](https://github.com/moriokanaoki/drone-research-hub/commit/6c6af5ed89b632efb4e0fa480d4a61410e397e50)。以下のリポジトリ内の行番号はこの版に対応する。

## 1. 総合判定

- [ ] 問題なし（Approve）
- [ ] 軽微な修正あり
- [x] 要修正（再レビュー必要）

**実機への新規適用・飛行試験は保留を推奨する。** 通常 Hexa の2本は、標準の 6DoF 設定で単独起動すると、Stabilize で操縦者の傾斜要求が水平移動に反映されない。さらに、一方は可逆 ESC 用の信号を使う。Tilt15 の2本には、意図しない制御方式の切替と推力配分の偏りが起きる条件がある。搭載された版と配線は未確認であり、過去の飛行でこれらの事象が発生したかは判定できない。

データ目録の基本項目は19件とも一致した。復元性の面では、ローカル解放済みの **DS-019 の検証記録**を先に補いたい。

## 2. チェック項目

- [x] [目録](../CATALOG.md)・[CSV](../catalog.csv)・[マニフェスト](../docs/manifests/)・[受領表](../docs/UPLOAD_RECEIPT_2026-12-20.csv)・[ZIP 検査表](../docs/ZIP_CHECKSUMS_2026-12-20.csv) を全行照合した。
- [ ] Drive 実体の再照合、アーカイブの SHA-256 再計算、復元試験は未実施。以下の数値は Git 上の記録による。
- [x] [移行ノート](../lab-notes/2026-12-20_研究データ基盤構築とパターンA移行.md)・運用ルール・`src/` の構成と設定を確認した。
- [x] Lua 4本を静的に確認し、Lua 5.3 で機器接続のない模擬試験を実施した。ArduPilot の API は代替関数で模擬した。
- [ ] 対象ファームウェアでの SITL（ソフトウェアシミュレーション）、実機・ESC・配線・ログの確認は未実施。制御命令の送信も行っていない。
- [x] 監査時点の追跡131ファイルは最大202,197バイトで、NUL を含むファイルは0件。大容量の生データ混入は見当たらない。

## 3. 指摘事項・改善提案

### 3.1 実機安全性　重要度順

標準の [ArduCopter 4.7.0](https://github.com/ArduPilot/ardupilot/tree/1511f27194f1dcc3728270883047bdf022b3fd53)（Tilt15 のコメントにある `1511f271` と一致）で、`FRAME_CLASS=16` を前提に照合した。[4.7.2](https://github.com/ArduPilot/ardupilot/tree/fb773567896014da007bca58358704d4a0d8516f) でも、参照した 6DoF 姿勢制御のヘッダー・実装、ミキサー実装、推力変換、`RC_Channel.cpp` の内容は同一だった。機体固有のビルドや ZIP 内の別版 Lua は対象外。

| 略記 | 対象 | 主な違い |
|---|---|---|
| 通常版 | [normal_Hexa.lua](../src/lua/archive_deprecated/normal_Hexa.lua) | 6基とも可逆、水平係数ゼロ |
| 初回試験版 | [normal_Hexa_real_first_test.lua](../src/lua/archive_deprecated/normal_Hexa_real_first_test.lua) | 6基とも非可逆、水平係数ゼロ |
| 参照版 | [reference_both_immediate_30deg.lua](../src/lua/archive_deprecated/reference_both_immediate_30deg.lua) | 15°固定、傾斜制御（LEAN）と水平直接推力（LEVEL）を切替 |
| 診断版 | [tilt15_both_immediate_30deg_diag.lua](../src/lua/archive_deprecated/tilt15_both_immediate_30deg_diag.lua) | 参照版と同じ制御を実行し、T15D を追加記録 |

#### S1　最重要　通常版と初回試験版で水平操縦が効かない条件がある

通常版4–23行と初回試験版5–23行では、前後・左右係数を全基ゼロとし、直接推力を無効化しない。標準の [6DoF は両軸とも初期値が有効](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AC_AttitudeControl/AC_AttitudeControl_Multi_6DoF.h#L90-L114)。[Stabilize の操縦入力](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/ArduCopter/mode_stabilize.cpp#L59-L63) は、[姿勢制御](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AC_AttitudeControl/AC_AttitudeControl_Multi_6DoF.cpp#L83-L104)で水平推力要求に変換され、ロール・ピッチ目標はオフセットに置き換わる。単独起動して既定値のままだと、水平推力要求も係数ゼロで消える。風に流されてもスティックで戻せないおそれがある。角速度入力を使うモードでは処理経路が異なる。

**修正案**　通常機用は初期化時に水平基準を明示し、`set_forward_enable(false)` と `set_lateral_enable(false)` で両軸の直接推力を無効にする。SITL で正負の操舵に対し姿勢目標・実姿勢・移動方向を照合する。通常2本のロール・ピッチ・ヨー係数の絶対最大値は 1 / 0.866 / 1 で、[標準 Hexa の各軸 0.5 への正規化](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_MotorsMatrix.cpp#L1353-L1387)は 6DoF の `init` にない。既存のゲインで応答や飽和が同じとは仮定しない。

#### S2　最重要　可逆設定を取り違えると停止指令の意味が変わる

通常版4–9行の `reversible=true` は、[停止時の出力値ゼロ](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp#L28-L73)を[中立 1500 µs](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp#L271-L279)に割り当てる。初回試験版5–10行の `false` は、通常の非反転 PWM なら[最小値に対応](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/SRV_Channel/SRV_Channel.cpp#L186-L221)する。片方向 ESC が 1500 µs を駆動指令と解釈する構成では危険。逆の取り違えでも、可逆 ESC に逆転指令を与え得る。

[保管設定](../src/params/kakuninnsite.param) 217–219、665–668、959–979、1029行は `BRD_SAFETY_DEFLT=0`、`BRD_SAFETY_MASK=16383`、`MOT_SAFE_DISARM=0`。標準版の[安全スイッチ設定](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_BoardConfig/AP_BoardConfig.cpp#L182-L224)では起動時に安全状態を要求せず、安全スイッチの除外マスクは Motor1–6 の割当先 SERVO9–14 を含む。実機でこの設定を使用中か、実際に信号が出るかは未確認。185–190行の電池低下・危険時の動作値 0 は [Copter では警告のみ](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_BattMonitor/AP_BattMonitor_Params.cpp#L143-L165)。

**確認案**　機体ごとに ESC 方式・信号範囲・中立・方向・配線・安全装置を記録する。人間の監督下でプロペラを外し、まず ESC の動力を切り離して起動・非武装・停止時の出力を計測する。機体仕様と一致するまで動力試験を進めない。

#### S3　最重要　ミキサーの重複や出力の入替えを Ready 表示で識別できない

[有効なスクリプトディレクトリの Lua は自動読込される](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/lua_scripts.cpp#L260-L273)。[6DoF ミキサー](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp#L238-L321)は初期化済みなら後続の `add_motor` を無視し、`init(6)` は有効基数を確認する。初回試験版の後に Tilt15 を読み込む模擬試験では、前者の行列のまま後者が LEVEL を要求した。診断版も制御を書き込むので、参照版と併置しない。

Tilt15 両版11–21行は Motor1–6 の機能番号の個数を確認する。保管設定の SERVO9 と10を入れ替えても通過し、重複させると停止した。また51–61行でモーターを初期化した後、68–80行で RC 設定を検査する。RC9 の option 300 を外すと初期化後に停止した。通常2本には同等の非武装・フレーム・出力事前検査もない。初期化済みでも、[スクリプトの事前検査](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/AP_Scripting.cpp#L423-L467)がアームを拒否し得る。

**修正案**　対象機のミキサーを1本に限定し、他の必須 Lua も含めて配備一覧を固定する。全前提検査を登録前に済ませ、機能番号と物理出力の対応、回転方向、試験順も確認する。選択変更後は電源再投入から再検証する。

#### S4　高　Tilt15 は起動・飛行中・受信復帰時に1回の端位置読取りで切り替わる

参照版84–119行、診断版84–89・120–151行。初期化時の非武装検査はあるが、以降は100 ms 後の再実行を要求する。切替時には安定時間、操舵中立、姿勢、飛行モードを条件にしていない。[RC 全体の有効性](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/ArduCopter/RC_Channel_Copter.cpp#L45-L54)と[個別入力の有効性](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/RC_Channel/RC_Channel.cpp#L2030-L2059)は別で、個別の読取り失敗時には LOW が返る。LEVEL 中にスイッチだけが異常になると LEAN に移り得る。

| 模擬した入力の順序 | 参照版・診断版で確認した挙動 |
|---|---|
| 起動時 HIGH → アーム後に中間 → RC 全体が無効 | 即 LEVEL → LEVEL 保持 → LEVEL 保持 |
| 有効に復帰し LOW → HIGH → LOW | LEAN → LEVEL → LEAN。各1回で切替 |
| ディスアーム中に HIGH → 再アーム時に中間 | LEVEL → LEVEL 保持 |

表は Lua の切替状態を示す。機体側の RC フェイルセーフや緊急停止の無効化を意味しない。まず飛行中の切替を禁止した構成で確認する。空中切替を研究する場合は別途、個別信号の妥当性・安定時間・中立・姿勢・対象モード・受信復帰時の再確認を定義する。信号喪失時に一律 LEAN へ戻す設計も急変の危険がある。

#### S5　高　角度上限だけでは片方向モーターの推力余裕を保証できない

Tilt15 両版23–59行は `xy_gain = cot(15°) ≈ 3.732`、全基非可逆。例として機体水平、補償後の上下推力 0.4、姿勢補正項ゼロ、LEVEL でピッチ要求 +30° と仮定すると、前後項は `−sin(30°) × 0.4 = −0.2`。登録係数から M1・M2 は各 −0.346、M3–6 は各 +0.773 となる。[配分段の許容範囲は ±1](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp#L174-L203)だが、[非可逆の変換段は負値をゼロに制限](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Motors/AP_Motors_Thrust_Linearization.cpp#L104-L108)してから最小回転を適用する。要求した合力から外れ得る。

この試算は推力配分の境界条件を示す。保管設定の `LOIT_ANG_MAX=5`（596行）での飛行実測値は未確認。係数を機械的に変更せず、対象モードごとに正負・斜め入力、姿勢補正の重畳、切替前後の各出力・高度・追従誤差を SITL で比較し、許容範囲を決める。

#### S6　高　ログ例外で切替監視だけが終了し得る

参照版115–117行・診断版144–149行の `T15S` は保護されていない。模擬的に例外を発生させると、両版とも制御変更後に次回の関数を返せなかった。診断版102–116行の `T15D` 例外は捕捉され、次周期に `Err=1` を確認した。[ログ形式の登録失敗などは例外になり得る](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/lua_bindings.cpp#L355-L365)。[未捕捉なら当該スクリプトが除去される](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/lua_scripts.cpp#L347-L355)。通常のバッファ欠落と例外は区別する。記録処理を切替処理から分離し、記録異常の通知、監視停止の検出、停止後の制御状態を確認する。

**模擬試験の再現条件**　Lua 5.3（`texlua`）で対象ファイルを無改変で読み、`param:get` には `kakuninnsite.param` の値を返した。モーター登録、初期化後の追加無視、軸の有効状態、RC とログを模擬した。コールバックを入力ごとに1回呼び、軸の設定と戻り値を確認した。S3 の入替え・重複・未割当は各々独立した起動時に試し、S6 は該当ログ名だけで例外を発生させた。実際のスケジューラー、受信機、姿勢応答、出力波形は再現していない。

### 3.2 どの版を検証したか

- **配備の照合**　`kakuninnsite.param` 452–453、472、853、891–896行には 6DoF、RC9 の option 300、`SCR_LD_CHECKSUM` と `SCR_RUN_CHECKSUM` が共に `2503390` とある。Git 版を各1本だけ読み込む前提で、通常版・初回試験版・参照版・診断版の順に `3460492`、`5533311`、`3025705`、`3623576` となり一致しない。計算は[初期値0](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Filesystem/AP_Filesystem.cpp#L377-L405)の [CRC32](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Math/crc.cpp#L362-L368)を[ファイルごとに XOR](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/lua_scripts.cpp#L202-L213)し[下位23ビット](https://github.com/ArduPilot/ardupilot/blob/Copter-4.7.0/libraries/AP_Scripting/AP_Scripting.h#L175)を採用。改行や同時読込ファイルで変わるため、実機の不一致は未確定。検査を無効にせず、搭載一式を照合する。
- **設定の混同防止**　[home_mav.parm](../src/params/home_mav.parm) 347、363、799–824行は `FRAME_CLASS=1`、`FS_THR_ENABLE=0`、モーター4出力。今回の6発用設定として流用しない。`四角形2222.waypoints` 5行目には、`四角形.waypoints` にない速度変更命令（178）がある。実験ごとに使用ファイルとログを対応付ける。
- **過去の実験との違い**　[研究要約](../src/analysis/2026-06-10_hexa_tilt15/master_thesis_project_summary_20260826.md) 19、61–69、265–271行は未コミット拡張付き 4.6.3、別 Lua、アーム12秒後の切替、SERVO1–6 の SITL。即時切替版の実機安全性を裏付けない。Tilt15 両版2行目が指定する `EXPLANATION_ja.md` も Git に見当たらない。
- **空水機の別版**　[実験マニフェスト](../docs/manifests/02_desktop_experiments_desktop_experiments_MANIFEST.csv) 6・50–51行の DS-010／011 内の `air_water_tilt15_472_v04_readable.lua`、`A_native_472.lua`、`B_air_water_tilt15_472_v18.lua` は別ファイル。受領表14・16行の直置き2本が今回の Tilt15 と同名・同サイズ。内容一致や実機への搭載は未確認。

### 3.3 目録と移行証跡

**整合を確認した範囲**　DS-001〜019 の ID、件数、フォルダ URL、元サイズ（表示丸めを考慮）は両目録で一致した。マニフェスト6本のデータ行は計4,803行（2,198＋58＋328＋2,138＋27＋54）。同一 ZIP 内の相対パス重複は0件。ZIP 名で結合した14件で、マニフェストの件数・展開後容量と受領表の圧縮後容量が ZIP 検査表と一致した。容量はバイト合計を 1,048,576 で割り、小数第2位まで比較した。目録の「MB」表記は、計算に合わせて MiB に統一したい。受領表は82個の異なるファイル ID、計1,934,183,862バイト（1,844.58 MiB）。81件が `uploaded`、ルートの検査表1件が `already_exists`。

| 優先度 | 根拠と差分 | 対応案 |
|---|---|---|
| 高 | **DS-019**　目録53行・CSV 20行・移行ノート32–33行。解放済み TAR の 8,804,536,320 バイトは目録の 8,396.7 MiB と整合。パターンAの82件には含まれず、Git からはファイル ID と完全な SHA-256 を追跡できない。 | 別移行分の受領記録を追加する。元の完全ハッシュの有無を記録し、現存コピーの再計算値や隔離復元結果と区別する。後から元データとの一致を推定しない。 |
| 高 | **DS-001〜006**　移行ノート15行の Mission Planner ログ2,213件に対して、目録14–19行とマニフェストは2,198件。差は15件。 | 元の棚卸し範囲・日時、対象外ファイル、除外理由を照合する。消失とは断定しない。ノート23行のリンク5件は別の DS-014 に属する。 |
| 中 | **DS-015**　目録35行と ZIP 検査表14–15行は2 ZIP。CSV 16行は outputs のみで、work の `87329579effacab9` が欠ける。81件は27＋54。直置き7件は outputs 内に同名・同サイズのものがある。受領表47–55行の2 ZIP＋直置き7件は11,706,220バイト（11.164 MiB）。通常の小数1桁丸めなら11.2で、CSV は11.1。 | 2 ZIP を個別に紐付ける。複製候補を内容で確認し、論理件数と保管容量を分け、バイト合計から最後に丸める。 |
| 中 | **DS-014**　受領表の ZIP は計18件。うち36・39・41・42行の個別配布 ZIP 4件に、このリポジトリ内の対応マニフェスト・完全ハッシュがない。目録6行の「各ZIP」は範囲が広い。 | 14件の対象を明記し、残る4件は検証情報を追加するか例外として理由を記す。2,148件は work 内2,138件＋個別成果物10件で説明できる。 |
| 中 | **移行状態**　ノート7・26–27・31–35行に「元ファイルは未削除」と解放完了、push 未完が併存。 | 棚卸し時と完了時を分け、解放対象・残置対象・承認記録・実施日を明記する。GitHub への反映と今回の初回レビュー、Drive 実体確認を別々に記録する。 |

DS-011 の12件は ZIP 内10件と直置き Lua 2件で整合する。DS-007 はマニフェスト自体を件数に含む。件数の意味を列ごとに定義したい。マニフェストのゼロバイト41件は破損と断定せず、解析前に空ログ等を区別する。Git 版のマニフェスト6本・検査表と受領表のサイズ差は LF から CRLF への換算で全件説明できるが、バイト同一性の証明にはならない。

### 3.4 AGENTS.md と共同運用

[共通ルール](../AGENTS.md)の日本語、GitHub と Drive の分担、削除前の照合・本人確認、相互レビューは維持する。次の4点を追記したい。

1. **実機関連の承認**　28行の「大きめ」を具体化する。Lua、パラメータ、ミッション、制御命令送信、データ削除は小差分でも別ブランチで相互確認する。機体・ファームウェア・Lua 一式・出力対応表・ログ ID・中止条件・復旧方法を PR に添付し、実機適用の最終判断は本人が行う。監査開始時と引継ぎ時に `origin/main` と対象のコミットを記録し、並行変更があれば差分を再確認する。
2. **解析と操作の分離**　`src/analysis/` には経路誤差・軌跡・傾斜角の集計、ブイの GPS 選択・深度検証に加え、能動操作がある。[run_normal_hexa_3min.py](../src/analysis/2026-06-10_hexa_tilt15/run_normal_hexa_3min.py) 72–108・142–156行はローカル接続にアーム・離陸要求を送る。[run_tilt15_precision_auto_test.py](../src/analysis/2026-06-10_hexa_tilt15/run_tilt15_precision_auto_test.py) 85–106・187–224・299–313行は広範なプロセス終了、Lua 一括削除、既存ミッション消去を行い、最終受理応答を確認せず AUTO・アームへ進み得る。隔離した SITL と接続先を確認し、自分が起動したプロセスと専用ディレクトリだけを扱う。再現に必要な外部ファイルも明示する。例として [publish_gazebo_results.py](../src/analysis/2026-11-24_buoy_depth/publish_gazebo_results.py) 10–16行の `gazebo_validation/review_runs.py` は [DS-014 の一覧](../docs/manifests/2026-11-24_buoy_aircraft_depth_gazebo_work_MANIFEST.csv) 1883行にある。
3. **目録更新と照合**　18–20・31–32行に DS-ID の一意性・欠番・更新・廃止の扱いを加える。データセットに対し成果物1件1行でファイル名、Drive ファイル ID、バイト数、完全ハッシュ、マニフェスト、検証方法・日時、研究ノートを紐付ける。CSV を正本とし Markdown の生成・差分検査を自動化する。削除前はコピー先の実体を検証し、代替不能な原本では復元確認と承認を記録する。
4. **持ち出しと誤登録の防止**　[.gitignore](../.gitignore) 1–28行は Linux で `.TLOG`、`.STL`、`.png`、`.pdf` 等を除外しない。拡張子の大小・容量・機密情報をコミット前と CI で検査する。共有範囲変更は本人承認制とし、ウェイポイントの実座標、個人パス、アカウント名を外部共有前に点検する。

## 4. 対応結果

この変更は監査ドラフトのみ。飛行コード、設定、目録、研究ノート、Drive のデータは変更していない。以下を再レビューの条件として提案する。

- [ ] **本人・Antigravity**　実機に搭載したファームウェア、全 Lua、設定、配線と ESC 仕様を特定し、DS-ID と対応付ける。DS-019 の受領記録と15件差の調査結果を残す。
- [ ] **Antigravity**　S1〜S6 の対処を別 PR にまとめる。隔離 SITL で通常操舵、切替・受信異常、ログ例外、複合入力を再現し、出力・姿勢・高度・フェイルセーフの記録を添える。
- [ ] **Codex・本人**　差分と試験記録を再監査し、プロペラを外した安全確認の結果を本人が評価する。未解決の安全項目が残る間は飛行判断を保留する。

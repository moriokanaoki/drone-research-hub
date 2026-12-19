# 15度ティルト型HexaのGazebo/SITL環境構築およびLua/6DoF Scriptingによる飛行検証記録

作成日: 2026-08-26

本資料は，プロジェクト内およびWSL側に残っているソースコード，設定ファイル，README，Git履歴，ログ解析スクリプト，解析結果ファイルを確認し，修士論文の「システム構築」「実装方法」「実験方法」「シミュレーション環境」「制御系の構築」等に利用できるように整理した技術記録である．本文中の事実は，確認できたファイル・コード・ログを根拠として記述し，確認できない事項は確認不能として明記した．

## A．修士論文に利用できる本文

### 1．本節の目的

本プロジェクトでは，15度ティルト型6発マルチコプタを対象として，Gazebo上に通常Hexaおよび15度ティルトHexaのシミュレーションモデルを構築し，ArduPilot SITLおよびMission Plannerからウェイポイントミッションを実行できる環境を整備した．さらに，ArduPilotの `FRAME_CLASS=16: 6DoF Scripting` を利用し，Luaスクリプトにより各モータの配置と6自由度運動に対する寄与係数を登録することで，カスタムモータ配置を持つ15度ティルト型Hexaの飛行を検証した．

本節では，構築したGazebo/SITL環境，Luaスクリプトによるモータ配置定義，Mission Planner接続手順，ウェイポイント飛行実験，ログ解析方法，および通常Hexaと15度ティルトHexaの比較結果を整理する．

### 2．開発・実験環境

WSL側の実行環境はUbuntu 24.04.4 LTSであることを確認した．PythonはシステムPythonおよびArduPilot用仮想環境のいずれもPython 3.12.3であった．Gazeboは `gz sim --version` により 8.14.0 と確認した．CMakeは3.28.3，GCCは13.3.0であった．これらはWSL上で実行したコマンド出力に基づく．

ArduPilot本体は `/home/nokimo/ardupilot-Copter-4.6.3` に配置されている．Git履歴から，作業ツリーのベースは `92b0cd788e Copter: version to 4.6.3 official fix` であり，`git describe --tags --always --dirty` の結果は `ArduCopter-stable-dirty` であった．したがって，ArduPilot 4.6.3相当を基盤としているが，作業ツリーには未コミット変更が存在する．Gazeboプラグイン側は `/home/nokimo/gz_ws/src/ardupilot_gazebo` に配置され，Git履歴の最新確認コミットは `082a0fe Iris: improve collisions` であった．ただし，通常Hexaおよび15度ティルトHexaのモデル・worldファイルは同リポジトリ内の未追跡ファイルとして存在していた．

Mission Plannerの詳細バージョンは，プロジェクト内ファイルからは確認できない．ただし，会話中に添付されたMission Planner画面には `Mission Planner 1.3.83 build 1.3.9384.38258 ArduCopter V4.6.3` と表示されていた．この情報はスクリーンショット由来であり，設定ファイルやログから直接確認したものではないため，論文で用いる場合はMission Planner本体のバージョンを再確認する必要がある．

使用PCのCPU，GPU，メモリ，実機ハードウェア，Pixhawk 6C mini，ESC，モータ，プロペラ，バッテリ，センサ等の詳細仕様は，今回確認できたプロジェクト内ファイルからは特定できなかった．

### 3．システム全体構成

構築されたシステムは，Gazeboによる物理シミュレーション，ArduPilot SITLによる飛行制御，Mission Plannerによるミッション作成・送信，DataFlashログおよびPythonスクリプトによる解析から構成される．研究室で従来用いていた「Gazebo起動，SITL起動，Mission Planner接続，Mission Planner側でパラメータ調整・ウェイポイント設定・飛行，ログからデータ解析」という流れを維持するため，ArduPilot 4.6.3用の環境は `/home/nokimo/lab_hexa_env_463` に分離して作成されている．この分離方針は `/home/nokimo/lab_hexa_env_463/docs/README_ja.md` に明記されている．

入力はMission Planner上で作成されたAUTOミッションであり，SITLにMAVLink/TCP接続で送信される．SITLはArduPilot側の制御計算を行い，JSONモデルとしてGazeboプラグインへ入出力する．Gazebo側では `ArduPilotPlugin` が各ロータジョイントに対して制御出力を与え，物理シミュレーション上の機体運動を計算する．出力はGazebo GUI上の機体挙動，SITLログ，Mission PlannerのDataFlash `.bin` ログ，および解析スクリプトにより生成されたCSV・SVG・PNGである．

Mission Plannerからの接続方式は `/home/nokimo/lab_hexa_env_463/docs/README_ja.md` によりTCP，ホスト `127.0.0.1`，ポート `5760` とされている．SITL起動スクリプトにも同じ接続情報が表示される．

### 4．ディレクトリ構成

主要ディレクトリと役割を以下に示す．

| パス | 役割 | 根拠 |
|---|---|---|
| `/home/nokimo/ardupilot-Copter-4.6.3` | ArduPilot 4.6.3相当の作業ツリー．SITL実行，Luaプロファイル，ArduPilot側ソース変更を含む． | `git log`, `git status`, `lua_profiles/` |
| `/home/nokimo/gz_ws/src/ardupilot_gazebo` | Gazebo用ArduPilotプラグインおよび機体モデル・worldを格納する作業ツリー． | `models/hex_x_with_ardupilot/model.sdf`, `models/hex_x_tilt15_with_ardupilot/model.sdf` |
| `/home/nokimo/lab_hexa_env_463` | 研究室フロー向けに整理した4.6.3用起動環境．通常HexaとティルトHexaの起動スクリプト，パラメータ，ログを格納する． | `docs/README_ja.md`, `normal/*.sh`, `tilt15/*.sh`, `params/*.parm` |
| `C:\Users\naoki\Documents\Codex\2026-06-10\txt` | 解析スクリプト，解析結果CSV，図表，ポスター用素材を格納する作業領域．Git管理外． | `make_*.py`, `binlog_*`, `normal_tilt_overlay_3lap`, `poster_ppt_assets` |
| `C:\Users\naoki\OneDrive\ドキュメント\Mission Planner\logs\HEXAROTOR\1` | Mission Plannerで取得されたDataFlash `.bin` ログの保存先． | 解析スクリプト内の `LOG_DIR`，例 `2026-06-29 14-12-09.bin` |

### 5．Gazeboモデルおよびworldの実装

通常Hexaモデルは `/home/nokimo/gz_ws/src/ardupilot_gazebo/models/hex_x_with_ardupilot/model.sdf` に定義されている．6個のロータリンク `rotor_0` から `rotor_5` が存在し，各ロータジョイントの回転軸は `<axis><xyz>0 0 1</xyz>` として定義されている．したがって，通常モデルではロータ軸は機体座標系の鉛直方向に一致する．同モデルには重心付近の座標軸表示用visualも含まれており，`cg_axis_x`，`cg_axis_y`，`cg_axis_z` 等のvisualが確認できる．

15度ティルトHexaモデルは `/home/nokimo/gz_ws/src/ardupilot_gazebo/models/hex_x_tilt15_with_ardupilot/model.sdf` に定義されている．ロータリンクの姿勢は通常モデルと異なり，例えば `rotor_0` と `rotor_1` は `<pose>0.0000 -0.4200 0.1000 0.000000 0.261955 0.000000</pose>` および `<pose>0.0000 0.4200 0.1000 0.000000 0.261955 0.000000</pose>` と記述されている．`0.261955 rad` は約15度に相当する．また，各ロータジョイントの軸は `rotor_0_joint` および `rotor_1_joint` で `0.258969 0.000000 0.965886`，`rotor_2_joint` および `rotor_3_joint` で `-0.129485 0.224277 0.965886`，`rotor_4_joint` および `rotor_5_joint` で `-0.129485 -0.224277 0.965886` と設定されている．これは15度ティルトにより鉛直方向成分と水平成分を持つロータ軸を表す．

Gazebo worldは通常Hexa用に `/home/nokimo/gz_ws/src/ardupilot_gazebo/worlds/hex_x_runway.sdf`，15度ティルトHexa用に `/home/nokimo/gz_ws/src/ardupilot_gazebo/worlds/hex_x_tilt15_runway.sdf` が用意されている．両worldは `max_step_size=0.001`，`real_time_factor=1.0` の物理設定を持つ．緯度・経度は `latitude_deg=-35.363262`，`longitude_deg=149.165237`，`elevation=584` と設定されている．通常worldは `model://hex_x_with_ardupilot` をヨー0度で配置し，ティルトworldは `model://hex_x_tilt15_with_ardupilot` をヨー77度で配置する．

両モデルには `ArduPilotPlugin` が設定され，`fdm_addr=127.0.0.1`，`fdm_port_in=9002` が用いられている．各モータ出力は `control channel="0"` から `control channel="5"` に対応し，`servo_min=1100`，`servo_max=1900`，`type=VELOCITY`，`cmd_max=2.5`，`cmd_min=-2.5` が設定されている．モータ回転方向は `multiplier` の正負で設定され，チャンネル0，2，5が `-838`，チャンネル1，3，4が `838` である．

### 6．ArduPilot 6DoF ScriptingおよびLuaによるモータ配置定義

ArduPilot側では `FRAME_CLASS=16` が `6DoF Scripting` に対応する．これは `/home/nokimo/ardupilot-Copter-4.6.3/ArduCopter/Parameters.cpp` の `FRAME_CLASS` 説明で確認できる．また，`/home/nokimo/ardupilot-Copter-4.6.3/ArduCopter/system.cpp` では，`MOTOR_FRAME_6DOF_SCRIPTING` の場合に `AP_MotorsMatrix_6DoF_Scripting` と `AC_AttitudeControl_Multi_6DoF` が生成される．

Luaから利用するAPIは `/home/nokimo/ardupilot-Copter-4.6.3/libraries/AP_Scripting/generator/description/bindings.desc` に定義されている．ここでは `AP_MotorsMatrix_6DoF_Scripting` が `Motors_6DoF` としてLuaに公開され，`init`，`add_motor`，`set_lateral`，`set_forward`，`set_lateral_offset`，`set_forward_offset` がバインドされている．`add_motor` の実体は `/home/nokimo/ardupilot-Copter-4.6.3/libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp` にあり，引数は `motor_num, roll_factor, pitch_factor, yaw_factor, throttle_factor, forward_factor, right_factor, reversible, testing_order` である．この関数は各モータに対してロール，ピッチ，ヨー，上下推力，前後推力，左右推力への寄与係数を登録する．

通常Hexa用Luaは `/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua` に保存されている．このスクリプトは6個のモータを `Motors_6DoF:add_motor()` で登録し，`forward_factor` と `right_factor` をすべて0に設定している．また，`attitude_control:set_forward_enable(false)` と `attitude_control:set_lateral_enable(false)` を呼び出しており，通常Hexaでは専用の前後・左右推力を使わず，通常マルチコプタと同様に機体を傾けて水平移動する設定であることが分かる．

15度ティルトHexa用Luaは `/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua` に保存されている．このスクリプトでは `SIN15=0.259`，`COS15=0.966`，`HGAIN=5.5` が定義され，各モータの `roll_factor`，`pitch_factor`，`yaw_factor`，`throttle_factor`，`forward_factor`，`right_factor` に15度ティルトを反映した係数が与えられている．例えば `rotor_0` と `rotor_1` には `HGAIN*SIN15` の前方向成分が与えられ，斜め配置のモータには `-0.5*HGAIN*SIN15` と `±0.866*HGAIN*SIN15` の水平成分が割り当てられている．同スクリプトは起動直後には `attitude_control:set_forward_enable(false)`，`attitude_control:set_lateral_enable(false)` としておき，Arm後 `ENABLE_6DOF_AFTER_MS=12000` ms が経過した時点で `set_forward_enable(true)` と `set_lateral_enable(true)` を呼び出し，水平推力を用いた6DoF制御を有効化する．

重要な点として，本プロジェクトではLuaが姿勢制御則そのものを直接記述しているわけではない．Luaは各モータの6自由度運動への寄与係数を登録し，ArduPilot側の既存の6DoF制御処理に対してカスタムモータ配置を与える役割を担う．一方で，ArduPilot本体には未コミット差分が存在し，`set_forward_offset` および `set_lateral_offset` をLuaから利用可能にする拡張が加えられている．具体的には，`AP_MotorsMatrix_6DoF_Scripting.h` に `_forward_offset` と `_lateral_offset` およびsetterが追加され，`AP_MotorsMatrix_6DoF_Scripting.cpp` の `output_armed_stabilizing()` では `get_forward() + _forward_offset`，`get_lateral() + _lateral_offset` を `constrain_float()` した値が水平推力として用いられる．したがって，「ArduPilot本体のソースコードを完全に変更していない」とは記述できず，「ArduPilotの大規模な制御則変更は行わず，6DoF Scripting機構と小規模なLuaバインディング拡張を用いて実装した」と記述するのが事実に即している．

### 7．パラメータ設定

通常Hexaおよび15度ティルトHexaのSITL起動時には，それぞれ `/home/nokimo/lab_hexa_env_463/params/normal_hexa_mission_planner.parm` と `/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm` が読み込まれる．両方とも `FRAME_CLASS 16`，`FRAME_TYPE 1`，`SCR_ENABLE 1`，`SCR_HEAP_SIZE 100000`，`AUTO_OPTIONS 3`，`GUID_OPTIONS 64`，`SERVO1_FUNCTION 33` から `SERVO6_FUNCTION 38` を含む．`AUTO_OPTIONS 3` はAUTOミッションのArmおよびスロットル操作なしのAUTO離陸を可能にするために設定されたことがREADMEおよび設定コメントから確認できる．

通常Hexaのウェイポイント航法設定は `WPNAV_SPEED 200`，`WPNAV_ACCEL 80`，`WPNAV_ACCEL_C 80`，`WPNAV_RADIUS 150`，`WPNAV_SPEED_UP 80`，`WPNAV_SPEED_DN 60`，`WPNAV_ACCEL_Z 50` である．設定ファイル内コメントにより，`WPNAV_SPEED` や `WPNAV_RADIUS` はm単位ではなくcmまたはcm/s系の値であることが明記されている．すなわち `WPNAV_SPEED 200` は2 m/s，`WPNAV_RADIUS 150` は1.5 mに相当する．

15度ティルトHexaの現在のウェイポイント精度優先設定は，`2026-06-29 tilt15 waypoint-precision tuning v2` として設定ファイルに残っている．主要値は `WPNAV_SPEED 80`，`WPNAV_ACCEL 35`，`WPNAV_ACCEL_C 20`，`WPNAV_RADIUS 20`，`WPNAV_SPEED_UP 70`，`WPNAV_SPEED_DN 50`，`WPNAV_ACCEL_Z 40`，`LOIT_SPEED 70`，`LOIT_ACC_MAX 70`，`LOIT_BRK_ACC 130`，`LOIT_BRK_DELAY 0.00`，`LOIT_BRK_JERK 900`，`PSC_POSXY_P 0.70`，`PSC_VELXY_P 1.05`，`PSC_VELXY_I 0.04`，`PSC_VELXY_D 0.40`，`PSC_VELXY_IMAX 0.15`，`PSC_VELXY_FLTE 5.0`，`PSC_VELXY_FLTD 5.0` である．過去には `PSC_NE_*` 系の名前が試されたが，ArduPilot 4.6.3では有効なXY位置制御パラメータ名として `PSC_POSXY_P` や `PSC_VELXY_*` が採用されていることが，`tune_tilt15_fair_compare_v3_valid_psc.py` および最終パラメータファイルから確認できる．

### 8．実行方法

通常Hexaを起動する場合は，3つのターミナルで以下を実行する．

```bash
/home/nokimo/lab_hexa_env_463/normal/1_start_gazebo_server.sh
/home/nokimo/lab_hexa_env_463/normal/2_start_gazebo_gui.sh
/home/nokimo/lab_hexa_env_463/normal/3_start_sitl_for_mission_planner.sh
```

15度ティルトHexaを起動する場合は，3つのターミナルで以下を実行する．

```bash
/home/nokimo/lab_hexa_env_463/tilt15/1_start_gazebo_server.sh
/home/nokimo/lab_hexa_env_463/tilt15/2_start_gazebo_gui.sh
/home/nokimo/lab_hexa_env_463/tilt15/3_start_sitl_for_mission_planner.sh
```

Gazebo server起動スクリプトでは `GZ_SIM_RESOURCE_PATH` と `GZ_SIM_SYSTEM_PLUGIN_PATH` を設定し，通常Hexaでは `hex_x_runway.sdf`，15度ティルトHexaでは `hex_x_tilt15_runway.sdf` を `gz sim -v3 -s -r` で起動する．GUI起動スクリプトは `gz sim -v3 -g` を実行する．SITL起動スクリプトはArduPilotディレクトリに移動し，`scripts/*.lua` を削除してから，対象機体のLuaプロファイルを `scripts/` にコピーし，`Tools/autotest/sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --no-mavproxy --no-rebuild -w --add-param-file=...` を実行する．

Mission PlannerではTCP接続，Host `127.0.0.1`，Port `5760` で接続する．PLAN画面でTAKEOFF，WAYPOINT，必要に応じて `DO_CHANGE_SPEED`，LANDを設定し，`Write WPs` によりSITLへ送信する．速度を全体パラメータとして設定する場合は `WPNAV_SPEED` を用いる．ミッション中に速度変更を行う場合は `DO_CHANGE_SPEED` をミッション項目として配置する．ただし，`DO_CHANGE_SPEED` の挿入位置やMission Planner上の具体的入力欄は，最終的なミッションファイルとして保存されたものを本調査では確認できなかった．

環境を停止する場合は以下を実行する．

```bash
/home/nokimo/lab_hexa_env_463/stop_all.sh
```

状態確認は以下で行う．

```bash
/home/nokimo/lab_hexa_env_463/status.sh
```

### 9．実験・シミュレーション方法

本プロジェクトでは複数の段階で検証が行われている．初期段階ではpymavlinkによりAUTOミッションを直接書き込み，10 m四方の5周ルートを追従するシミュレーションを実施している．`hexa_auto_mission_square10m/auto_mission_square10m_stable_v2_method_and_tuning.md` によれば，ミッション内容はHOME，TAKEOFF，10 m正方形ウェイポイント5周，LANDである．ただし，SITLでAUTO TAKEOFFが安定しない問題を避けるため，pymavlinkでGUIDED離陸を先に行い，その後AUTOミッションのsequence 2へ移行したと記録されている．この検証では，通常Hexaおよび15度ティルトHexaの両方で20個の経路ウェイポイント通過が確認され，平均WP誤差は通常Hexaで0.290 m，15度ティルトHexaで0.033 m，最大ロール・ピッチ角は通常Hexaで2.889 deg，15度ティルトHexaで0.133 degであった．

その後，研究室の実運用に合わせ，Mission PlannerからAUTOミッションを送信してGazebo/SITL上で飛行させ，Mission Plannerのログから解析する流れに移行した．最新の比較として，`2026-06-29 14-47-32.bin` を通常Hexa，`2026-06-29 14-12-09.bin` を15度ティルトHexaとして使用し，ウェイポイントミッションの軌跡および姿勢角を比較する解析が実施されている．この処理は `make_20260629_wp6_9_normal_tilt_overlay.py`，`make_20260629_wp6_start_60s_normal_tilt_two_figures.py`，`make_20260629_normal_tilt_trajectory_overlay.py` に実装されている．

姿勢角比較では，ログ内の最後に実行された3周ミッションの2周目に相当する `Mission: 6 WP` から `Mission: 10 WP` までを `WP6→WP7→WP8→WP9` 区間として切り出した．`ATT.Roll` と `ATT.Pitch` をDataFlashログから読み出し，機体傾斜角を `sqrt(roll_deg^2 + pitch_deg^2)` として算出した．この定義は小角近似として水平姿勢からの合成傾斜量を表す指標である．`binlog_20260629_wp6_9_overlay/wp6_9_tilt_angle_stats.csv` によれば，通常HexaのWP6-WP9区間は47.95 s，平均傾斜角3.984 deg，最大傾斜角9.397 degであった．15度ティルトHexaは同区間が68.37 s，平均傾斜角0.037 deg，最大傾斜角0.110 degであった．

さらに表示条件を揃えるため，`WP6` 開始から60秒間の実ログデータを切り出した解析も実施された．`binlog_20260629_wp6_9_overlay/wp6_start_60s_tilt_angle_stats.csv` によれば，60秒区間の通常Hexaは平均傾斜角3.822 deg，最大傾斜角9.397 deg，15度ティルトHexaは平均傾斜角0.039 deg，最大傾斜角0.110 degであった．ただし，通常Hexaは `Mission: 10 WP` に47.95 sで到達しているため，60秒区間にはWP6-WP9以降の実ログが含まれる．15度ティルトHexaは `Mission: 10 WP` 到達が68.37 sであり，60秒時点ではまだ同区間内である．このため，60秒比較は表示時間をそろえるための比較であり，厳密な同一WP区間比較としては `wp6_9_tilt_angle_stats.csv` の値を用いる必要がある．

軌跡比較では，`make_20260629_normal_tilt_trajectory_overlay.py` により，DataFlashログの `POS` メッセージから緯度・経度を抽出し，基準緯度・経度から局所XY座標へ変換した．変換は `x=(lat-lat0)*111320`，`y=(lon-lon0)*111320*cos(lat0)` である．同スクリプトは `CMD` メッセージからミッションウェイポイントを取得し，`MAV_CMD_NAV_WAYPOINT` 相当の `cid=16` およびLANDの `cid=21` を経路表示に用いている．`binlog_20260629_wp6_9_overlay/normal_tilt_20260629_trajectory_overlay_summary.csv` によれば，通常Hexaはログ時刻12.095 sから152.427 sまで，15度ティルトHexaは588.240 sから791.827 sまでの完了済みミッション全体を軌跡として使用している．

### 10．データ取得・保存・解析方法

DataFlash `.bin` ログはMission Plannerのログフォルダ `C:\Users\naoki\OneDrive\ドキュメント\Mission Planner\logs\HEXAROTOR\1` に保存されている．解析スクリプトでは `pymavlink.mavutil.mavlink_connection()` を用いて `.bin` ログを読み込み，`MSG`，`ATT`，`POS`，`CMD` などのメッセージを抽出している．`MSG` はミッションイベント時刻の特定，`ATT` はロール・ピッチ角および傾斜角算出，`POS` は軌跡作成，`CMD` はウェイポイントルート復元に用いられる．

解析結果はCSVおよびSVG/PNGとして `C:\Users\naoki\Documents\Codex\2026-06-10\txt` 以下に保存されている．最新の姿勢角比較結果は `binlog_20260629_wp6_9_overlay` に保存され，主なファイルは `normal_hexa_wp6_9_attitude.csv`，`tilt15_omni_wp6_9_attitude.csv`，`wp6_9_tilt_angle_stats.csv`，`normal_tilt_wp6_9_body_tilt_angle_overlay.svg`，`normal_tilt_wp6_start_60s_body_tilt_angle_overlay.svg`，`tilt15_omni_wp6_start_60s_body_tilt_angle_zoom.svg` である．最新の軌跡比較結果は同じフォルダの `normal_tilt_20260629_trajectory_overlay.svg`，`normal_20260629_144732_trajectory.csv`，`tilt_20260629_141209_trajectory.csv`，`waypoint_route_20260629_overlay.csv` に保存されている．

### 11．開発過程における問題と変更

開発初期には，通常Hexaおよび15度ティルトHexaのGazeboモデルとSITLを起動し，基本的な離陸，ホバリング，水平移動，着陸を確認することが行われた．その後，Mission Plannerから手動操縦やウェイポイント飛行を行うため，研究室で従来使用していた「Gazebo起動，SITL起動，Mission Planner接続，Mission Planner側で飛行操作」という流れに合わせて `/home/nokimo/lab_hexa_env_463` が整理された．

通常Hexaでは，離陸だけで円を描く挙動やウェイポイント飛行時のふらつきが問題となった．READMEには，修正前に `WPNAV_SPD`，`WPNAV_ACC`，`WPNAV_RADIUS_M` などの名前が含まれていたが，ArduPilot 4.6.3のCopterで有効な `WPNAV_SPEED`，`WPNAV_ACCEL`，`WPNAV_ACCEL_C`，`WPNAV_RADIUS` などへ整理したことが記録されている．これにより，Mission PlannerのAUTOウェイポイント飛行に対して4.6.3で有効なWP/Loiter系パラメータが読み込まれるようになった．

15度ティルトHexaでは，ウェイポイント角部でのオーバーシュートが問題となった．`tilt15_no_overshoot_tuning_note.md` には，対象ログ `2026-06-28 21-09-39.bin` に対して最大WP経路逸脱3.08 m，平均WP経路逸脱0.94 m，最大ロール・ピッチ0.61 deg，開始終了位置ずれ2.13 m が記録されている．同メモでは，姿勢が大きく乱れているわけではなく，水平移動時の減速・制動不足が主な問題であると考察されている．これに対し，`HGAIN` 低減，`WPNAV_SPEED` 低減，`WPNAV_ACCEL` および `WPNAV_ACCEL_C` 低減，`WPNAV_RADIUS` 縮小，水平位置制御ゲインの減衰寄り調整が試された．その後，最終的な精度優先設定として `WPNAV_SPEED 80`，`WPNAV_RADIUS 20`，`PSC_POSXY_P 0.70`，`PSC_VELXY_D 0.40` などが採用されている．

また，15度ティルトHexaの飛行では，機体を傾けずに水平移動することを狙うため，Lua側ではArm後12秒までは6DoF前後・左右制御を無効化し，その後に有効化する段階的処理が導入されている．これは `tilt15_hexa_tuned_square10m.lua` の `ENABLE_6DOF_AFTER_MS=12000` および `sixdof_enabled` の処理で確認できる．

### 12．最終構成

現時点で確認できる最終構成は以下である．

通常HexaはGazeboモデル `hex_x_with_ardupilot`，world `hex_x_runway.sdf`，Lua `normal_hexa_tuned_square10m.lua`，パラメータ `normal_hexa_mission_planner.parm` を使用する．通常HexaのLuaでは前後・左右推力係数を0とし，ArduPilotの6DoF Scriptingフレーム内で通常の傾斜移動を行う比較対象として構成されている．

15度ティルトHexaはGazeboモデル `hex_x_tilt15_with_ardupilot`，world `hex_x_tilt15_runway.sdf`，Lua `tilt15_hexa_tuned_square10m.lua`，パラメータ `tilt15_hexa_mission_planner.parm` を使用する．Gazeboモデルではロータリンクとジョイント軸を15度傾け，Luaでは `SIN15`，`COS15`，`HGAIN` を用いて各モータの上下・水平推力成分を登録する．Mission Plannerでのウェイポイント飛行では，ティルト機の精度優先設定として `WPNAV_SPEED 80`，`WPNAV_RADIUS 20` などが採用されている．

最新ログ比較では，通常Hexaと15度ティルトHexaを同一形式のMission Plannerウェイポイント飛行ログとして解析し，15度ティルトHexaが通常Hexaに比べて機体傾斜角を大幅に抑えられることを確認している．ただし，通常Hexaと15度ティルトHexaではミッション所要時間が異なっており，速度条件を完全に同一とした比較かどうかは，ミッションファイルおよび `DO_CHANGE_SPEED` 設定の保存記録からは確認できない．

## B．再現手順

### 1．前提

以下のパスに環境が存在することを前提とする．新規PCで完全に再構築する場合，ArduPilot 4.6.3の取得，Gazebo Harmonicまたは対応するGazebo Sim，`ardupilot_gazebo` のビルド，Python仮想環境の作成が必要であるが，それらを初回インストールした正確なコマンドはプロジェクト内に確認できない．

```bash
/home/nokimo/ardupilot-Copter-4.6.3
/home/nokimo/gz_ws/src/ardupilot_gazebo
/home/nokimo/lab_hexa_env_463
/home/nokimo/venv-ardupilot/bin/python
```

### 2．通常Hexaの起動

ターミナルを3つ開き，順に以下を実行する．

```bash
/home/nokimo/lab_hexa_env_463/normal/1_start_gazebo_server.sh
```

```bash
/home/nokimo/lab_hexa_env_463/normal/2_start_gazebo_gui.sh
```

```bash
/home/nokimo/lab_hexa_env_463/normal/3_start_sitl_for_mission_planner.sh
```

3つ目のスクリプトは，ArduPilotの `scripts/` 内のLuaを削除し，通常Hexa用Luaをコピーした上で，`normal_hexa_mission_planner.parm` を指定してSITLを起動する．

### 3．15度ティルトHexaの起動

同様に，ターミナルを3つ開き，順に以下を実行する．

```bash
/home/nokimo/lab_hexa_env_463/tilt15/1_start_gazebo_server.sh
```

```bash
/home/nokimo/lab_hexa_env_463/tilt15/2_start_gazebo_gui.sh
```

```bash
/home/nokimo/lab_hexa_env_463/tilt15/3_start_sitl_for_mission_planner.sh
```

3つ目のスクリプトは，15度ティルトHexa用LuaをArduPilotの `scripts/` にコピーし，`tilt15_hexa_mission_planner.parm` を読み込んでSITLを起動する．

### 4．Mission Planner接続とミッション実行

Mission PlannerでTCP接続を選択し，Hostを `127.0.0.1`，Portを `5760` とする．PLAN画面でTAKEOFF，WAYPOINT，必要に応じて `DO_CHANGE_SPEED`，LANDを配置し，`Write WPs` でSITLへ送信する．その後，Flight Data画面でAUTOへ切り替え，Armしてミッションを開始する．緯度・経度が0のままでは意図したWP飛行にならないため，地図上でウェイポイントを置き，Lat/Longが入力されていることを確認する．

速度をパラメータで設定する場合は `WPNAV_SPEED` を用いる．ミッション中の速度変更を明示したい場合は `DO_CHANGE_SPEED` をTAKEOFF後，最初のWP以降に配置する．ただし，本プロジェクト内にMission Plannerのミッションファイルそのものは確認できなかったため，論文では実際に使用したWPリストを別途保存して添付することが望ましい．

### 5．停止

```bash
/home/nokimo/lab_hexa_env_463/stop_all.sh
```

状態確認は以下で行う．

```bash
/home/nokimo/lab_hexa_env_463/status.sh
```

### 6．ログ解析

Mission Plannerの `.bin` ログを `C:\Users\naoki\OneDrive\ドキュメント\Mission Planner\logs\HEXAROTOR\1` に保存した状態で，解析スクリプトを実行する．最新の姿勢角比較は以下で作成できる．

```bash
cd /mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt
/home/nokimo/venv-ardupilot/bin/python make_20260629_wp6_9_normal_tilt_overlay.py
/home/nokimo/venv-ardupilot/bin/python make_20260629_wp6_start_60s_normal_tilt_two_figures.py
```

最新の軌跡比較は以下で作成できる．

```bash
cd /mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt
/home/nokimo/venv-ardupilot/bin/python make_20260629_normal_tilt_trajectory_overlay.py
```

出力先は `C:\Users\naoki\Documents\Codex\2026-06-10\txt\binlog_20260629_wp6_9_overlay` である．

## C．根拠・トレーサビリティ一覧

| 記述内容 | 根拠 | ファイル | 関数・設定項目等 | 確度 |
|---|---|---|---|---|
| ArduPilot 4.6.3用環境は既存環境と分離されている | README | `/home/nokimo/lab_hexa_env_463/docs/README_ja.md` | `/home/nokimo/lab_hexa_env_463` | 高 |
| 通常HexaとティルトHexaは3つの起動スクリプトで起動する | shell script | `/home/nokimo/lab_hexa_env_463/normal/*.sh`, `/home/nokimo/lab_hexa_env_463/tilt15/*.sh` | `gz sim`, `sim_vehicle.py` | 高 |
| Mission Planner接続はTCP 127.0.0.1:5760 | READMEおよび起動スクリプト | `README_ja.md`, `3_start_sitl_for_mission_planner.sh` | TCP host/port表示 | 高 |
| Gazebo通常Hexaモデルは鉛直ロータ軸 | SDF | `/home/nokimo/gz_ws/src/ardupilot_gazebo/models/hex_x_with_ardupilot/model.sdf` | `rotor_*_joint` `<axis><xyz>0 0 1</xyz>` | 高 |
| Gazeboティルトモデルは15度相当のロータ姿勢・軸を持つ | SDF | `/home/nokimo/gz_ws/src/ardupilot_gazebo/models/hex_x_tilt15_with_ardupilot/model.sdf` | `rotor_*` pose, `rotor_*_joint` axis | 高 |
| worldの物理ステップは0.001 s | SDF | `hex_x_runway.sdf`, `hex_x_tilt15_runway.sdf` | `max_step_size=0.001` | 高 |
| ArduPilotの `FRAME_CLASS=16` は6DoF Scripting | ArduPilot source | `/home/nokimo/ardupilot-Copter-4.6.3/ArduCopter/Parameters.cpp` | `FRAME_CLASS` values | 高 |
| `FRAME_CLASS=16` では `AP_MotorsMatrix_6DoF_Scripting` と `AC_AttitudeControl_Multi_6DoF` が使われる | ArduPilot source | `/home/nokimo/ardupilot-Copter-4.6.3/ArduCopter/system.cpp` | `MOTOR_FRAME_6DOF_SCRIPTING` | 高 |
| Lua API `Motors_6DoF:add_motor()` が公開されている | Lua bindings | `/home/nokimo/ardupilot-Copter-4.6.3/libraries/AP_Scripting/generator/description/bindings.desc` | `Motors_6DoF` | 高 |
| `add_motor()` はroll/pitch/yaw/throttle/forward/right factorを登録する | C++ source | `libraries/AP_Motors/AP_MotorsMatrix_6DoF_Scripting.cpp` | `add_motor()` | 高 |
| Luaからforward/lateral offsetを扱う拡張がある | Git diff | `AP_MotorsMatrix_6DoF_Scripting.h/.cpp`, `bindings.desc`, `docs.lua` | `set_forward_offset`, `set_lateral_offset` | 高 |
| 通常Hexa Luaは水平推力係数を0にする | Lua | `lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua` | `Motors_6DoF:add_motor`, `set_forward_enable(false)` | 高 |
| ティルトHexa Luaは `SIN15`, `COS15`, `HGAIN=5.5` を用いる | Lua | `lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua` | `SIN15`, `COS15`, `HGAIN` | 高 |
| ティルトHexaはArm後12秒で6DoF水平制御を有効化する | Lua | 同上 | `ENABLE_6DOF_AFTER_MS=12000`, `sixdof_enabled` | 高 |
| 通常HexaのWP設定は `WPNAV_SPEED 200` 等 | parameter file | `/home/nokimo/lab_hexa_env_463/params/normal_hexa_mission_planner.parm` | `WPNAV_*`, `LOIT_*` | 高 |
| ティルトHexaの最終WP精度優先設定は `WPNAV_SPEED 80`, `WPNAV_RADIUS 20` 等 | parameter file | `/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm` | `2026-06-29 tilt15 waypoint-precision tuning v2` | 高 |
| 旧 `PSC_NE_*` ではなく4.6.3有効名 `PSC_POSXY_P`, `PSC_VELXY_*` を採用 | tuning script/parameter | `tune_tilt15_fair_compare_v3_valid_psc.py`, `tilt15_hexa_mission_planner.parm` | `PSC_POSXY_P`, `PSC_VELXY_*` | 高 |
| 10 m正方形5周のpymavlink AUTO比較を実施 | method/result file | `hexa_auto_mission_square10m/auto_mission_square10m_stable_v2_method_and_tuning.md` | Method, Results | 高 |
| 3分ホバリング比較で最大姿勢差が記録されている | CSV | `hexa_comparison_data/comparison_summary.csv` | `max_abs_roll_pitch_deg` | 高 |
| 最新WP6-WP9姿勢比較の統計 | CSV/script | `binlog_20260629_wp6_9_overlay/wp6_9_tilt_angle_stats.csv`, `make_20260629_wp6_9_normal_tilt_overlay.py` | `ATT.Roll`, `ATT.Pitch`, `sqrt()` | 高 |
| 最新軌跡比較は2つのMission Plannerログから作成 | CSV/script | `normal_tilt_20260629_trajectory_overlay_summary.csv`, `make_20260629_normal_tilt_trajectory_overlay.py` | `POS`, `CMD` | 高 |
| Mission Plannerの詳細バージョン | 添付スクリーンショットのみ | 会話添付画像 | `Mission Planner 1.3.83...` | 低 |
| 実機ハードウェア仕様 | プロジェクト内で直接確認できず | なし | Pixhawk等 | 不明 |

## D．不足情報・今後確認すべき事項・推奨図表

### 不足情報

1. 実機ハードウェア仕様が確認できない．Pixhawk 6C miniの使用予定は会話上では確認できるが，プロジェクト内ファイルにはFC，ESC，モータ，プロペラ，バッテリ，機体重量，慣性，ティルト機構の実測寸法等が記録されていない．実機実験を論文に含める場合は，ハードウェア仕様表を作成する必要がある．

2. Mission Plannerで実際に使用したウェイポイントミッションファイルが確認できない．DataFlashログからWPイベントとCMDは復元できるが，Mission Planner上で設定した `DO_CHANGE_SPEED`，WP半径，デフォルト高度，速度指令値の入力操作を完全に再現するには，`.waypoints` またはミッション保存ファイルを残す必要がある．

3. ArduPilot本体の変更が未コミットである．`AP_MotorsMatrix_6DoF_Scripting` に対する水平推力オフセット拡張はGit diffで確認できるが，commit hashとして固定されていない．論文執筆時には，この差分をコミット化するか，パッチファイルとして保存し，どのコードを用いたかを明確にする必要がある．

4. Gazeboモデル・worldファイルが `ardupilot_gazebo` リポジトリ内で未追跡である．`models/hex_x_with_ardupilot`，`models/hex_x_tilt15_with_ardupilot`，`worlds/hex_x_runway.sdf`，`worlds/hex_x_tilt15_runway.sdf` はGit未追跡であった．再現性を高めるため，これらをGit管理下に置くか，論文添付用のアーカイブを作成する必要がある．

5. GazeboおよびArduPilotのインストール初期手順が完全には残っていない．現在の環境で起動するためのスクリプトは存在するが，クリーンPCにGazebo，依存ライブラリ，ArduPilot，ardupilot_gazebo，Python仮想環境を導入したコマンド列は確認できない．

6. ノーマルHexaとティルトHexaの速度条件が完全に同一であるかは，最終ログだけでは断定できない．最新ログではWP6-WP9区間の所要時間が通常Hexaで47.95 s，ティルトHexaで68.37 sであり，速度条件・到達判定・機体応答が異なる可能性がある．公平比較を強調する場合は，同一 `DO_CHANGE_SPEED` と同一 `WPNAV_*` 条件で再取得したログを保存することが望ましい．

### 今後確認すべき事項

- 実機へ適用するLuaスクリプトで `FRAME_CLASS=16` と `SCR_ENABLE=1` を用いるか，実機FC上でLua APIとメモリ容量が十分かを確認する．
- 実機のモータ回転方向，SERVO出力割当，ESCプロトコル，安全設定，フェイルセーフ，Arm条件をSITL設定とは別に整理する．
- 15度ティルト角の実測値，機体座標系に対するモータ軸方向，重心位置を計測し，GazeboモデルとLua係数の対応を検証する．
- Mission Plannerで使用したウェイポイントミッションを `.waypoints` として保存し，ログ・図・表と対応付ける．
- ArduPilotの未コミット差分をcommitまたはpatchとして固定する．
- 解析スクリプトの入力ログ，切り出し区間，出力ファイルをREADME化する．

### 論文用の図表候補

| 図表 | 内容 | 配置すべき節 | 作成根拠 |
|---|---|---|---|
| システム構成図 | Mission Planner，ArduPilot SITL，Gazebo，Lua，DataFlashログ，Python解析の関係 | システム構成 | `README_ja.md`, 起動スクリプト |
| ソフトウェア構成表 | Ubuntu，Gazebo，ArduPilot，Python，pymavlink等のバージョン | 開発環境 | コマンド出力，Git履歴 |
| Gazeboモデル比較図 | 通常Hexaと15度ティルトHexaのロータ軸・SDF構成 | シミュレーション環境 | `hex_x_with_ardupilot/model.sdf`, `hex_x_tilt15_with_ardupilot/model.sdf` |
| Lua/6DoF Scripting処理図 | `FRAME_CLASS=16`，`Motors_6DoF:add_motor()`，寄与係数，ArduPilot 6DoF制御の関係 | 実装方法 | Luaファイル，ArduPilot source |
| パラメータ一覧表 | 通常HexaとティルトHexaの `WPNAV_*`, `PSC_*`, `LOIT_*` 比較 | 主要設定 | `params/*.parm` |
| ウェイポイント軌跡比較図 | 黒線WPルート，赤線通常Hexa，青線ティルトHexa | 実験結果 | `normal_tilt_20260629_trajectory_overlay.svg` |
| 機体傾斜角比較図 | WP6-WP9またはWP6開始60秒の傾斜角比較 | 実験結果 | `normal_tilt_wp6_9_body_tilt_angle_overlay.svg`, `normal_tilt_wp6_start_60s_body_tilt_angle_overlay.svg` |
| ティルト機拡大傾斜図 | ティルトHexaの0.1 deg程度の姿勢変化を拡大 | 実験結果 | `tilt15_omni_wp6_start_60s_body_tilt_angle_zoom.svg` |
| 技術的変遷表 | ふらつき，オーバーシュート，パラメータ名修正，精度優先設定への移行 | 開発過程 | `README_ja.md`, `tilt15_no_overshoot_tuning_note.md`, backup parm files |

### 本節のまとめ

本プロジェクトでは，ArduPilot 4.6.3とGazeboを用いて，通常Hexaおよび15度ティルトHexaをMission Plannerから操作・評価できるSITL環境を構築した．15度ティルトHexaでは，Gazeboモデル上でロータ軸を15度傾斜させ，ArduPilotの `6DoF Scripting` とLuaスクリプトにより各モータの6自由度運動への寄与係数を登録した．この構成により，通常Hexaと15度ティルトHexaのウェイポイント飛行ログを取得し，軌跡および機体傾斜角を比較できる環境が整備された．最新のWP6-WP9区間比較では，通常Hexaの平均傾斜角3.984 deg，最大傾斜角9.397 degに対し，15度ティルトHexaは平均0.037 deg，最大0.110 degであり，機体をほぼ水平に保ったままウェイポイント飛行できることが示された．ただし，ArduPilot本体には小規模な未コミット拡張が存在し，Gazeboモデルも未追跡ファイルであるため，論文提出前にはこれらを固定し，再現性を高める必要がある．

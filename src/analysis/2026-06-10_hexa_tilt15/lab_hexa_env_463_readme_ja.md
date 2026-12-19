# ArduPilot 4.6.3 Mission Planner用 Hexa Gazebo/SITL環境

この環境は、研究室の従来フローである

1. Gazebo起動
2. SITL起動
3. Mission Planner接続
4. Mission Planner側でパラメータ調整、ウェイポイント設定、飛行
5. ログからグラフ化、評価

をArduPilot 4.6.3で実行するための整理済み環境です。

既存の `/home/nokimo/lab_hexa_env` は変更していません。4.6.3用は `/home/nokimo/lab_hexa_env_463` に分離しています。

## 使用するArduPilot

- ArduPilot本体: `/home/nokimo/ardupilot-Copter-4.6.3`
- ベースタグ: `Copter-4.6.3`
- SITL実行ファイル: `/home/nokimo/ardupilot-Copter-4.6.3/build/sitl/bin/arducopter`

この4.6.3には、Luaから6DoFモータ配分へ前後・左右オフセットを渡すための拡張を移植しています。

## ノーマルHexaの起動

ターミナル1:

```bash
/home/nokimo/lab_hexa_env_463/normal/1_start_gazebo_server.sh
```

ターミナル2:

```bash
/home/nokimo/lab_hexa_env_463/normal/2_start_gazebo_gui.sh
```

ターミナル3:

```bash
/home/nokimo/lab_hexa_env_463/normal/3_start_sitl_for_mission_planner.sh
```

## 15度ティルトHexaの起動

ターミナル1:

```bash
/home/nokimo/lab_hexa_env_463/tilt15/1_start_gazebo_server.sh
```

ターミナル2:

```bash
/home/nokimo/lab_hexa_env_463/tilt15/2_start_gazebo_gui.sh
```

ターミナル3:

```bash
/home/nokimo/lab_hexa_env_463/tilt15/3_start_sitl_for_mission_planner.sh
```

## Mission Planner接続

Mission Planner側では以下で接続します。

- 接続方式: TCP
- Host: `127.0.0.1`
- Port: `5760`

接続後、Mission PlannerのPLAN画面でウェイポイントを作成し、`Write WPs` でSITLへ書き込みます。

離陸、待機、着陸だけを試す場合は、Mission Plannerのミッションを次のようにします。

1. TAKEOFF, Alt = 10 m
2. DELAY, Time = 10 s
3. LAND

重要: Mission Plannerの表でLat/Longが0のままだと、現在位置を使うコマンド以外では意図した場所へ飛びません。正方形などを飛ばす場合は、地図上でウェイポイントを置いて緯度経度が入った状態で `Write WPs` してください。

## ルート飛行の基本

Mission Plannerで10 m四方ルートを飛ばす場合の考え方:

1. GazeboとSITLを起動する
2. Mission PlannerでTCP接続する
3. PLAN画面でTAKEOFFを置く
4. 地図上にWAYPOINTを置く
5. 必要なら最後にLANDを置く
6. `Write WPs` を押す
7. Flight Data画面でAUTOへ変更
8. Armしてミッション開始

この環境ではAUTOミッションがMission Plannerから使えるよう、以下のパラメータを起動時に読み込みます。

- `AUTO_OPTIONS = 3`
- `SCR_ENABLE = 1`
- `SCR_HEAP_SIZE = 100000`
- `WPNAV_SPD = 2.0`
- `WPNAV_ACC = 2.5`
- `WPNAV_ACC_CNR = 2.5`
- `WPNAV_RADIUS_M = 1.5`

## ログ

起動ログは以下に出ます。

```bash
/home/nokimo/lab_hexa_env_463/logs
```

ArduPilotのDataFlashログはSITLの実行ディレクトリ側に保存されます。

```bash
/home/nokimo/ardupilot-Copter-4.6.3/logs
```

## 停止

```bash
/home/nokimo/lab_hexa_env_463/stop_all.sh
```

状態確認:

```bash
/home/nokimo/lab_hexa_env_463/status.sh
```

## この環境で整理したこと

- ArduPilot 4.6.3を既存環境と別worktreeに分離
- 既存のノーマルHexa、15度ティルトHexaのGazeboモデルを再利用
- Lua制御プロファイルを4.6.3側へ移植
- Mission PlannerからAUTOミッションを書き込めるよう、SITL起動時のパラメータを整理
- ノーマルとティルトを同じ起動手順で比較できるよう、スクリプト名とディレクトリ構成を統一

## 注意点

Mission Plannerでウェイポイント飛行できない場合は、まず以下を確認してください。

- Mission PlannerがTCP `127.0.0.1:5760` に接続できているか
- `Write WPs` 後にMission Plannerでミッション項目が読めるか
- AUTOに入れる前にArmできているか
- TAKEOFFの高度が0になっていないか
- 地図上に置いたWAYPOINTのLat/Longが0のままになっていないか
- Gazebo側の機体とSITLが同じモデルを見ているか

## 2026-06-28 追記: WP飛行のふらつき対策

ノーマルHexaで、離陸後に円を描く、またはウェイポイント飛行中にふらふらする症状が出たため、ArduPilot 4.6.3で有効なパラメータ名へ整理しました。

修正前は `WPNAV_SPD`、`WPNAV_ACC`、`WPNAV_RADIUS_M` などの名前が含まれていましたが、ArduPilot 4.6.3のCopterでは主に以下の名前を使います。

```text
WPNAV_SPEED
WPNAV_ACCEL
WPNAV_ACCEL_C
WPNAV_RADIUS
WPNAV_SPEED_UP
WPNAV_SPEED_DN
WPNAV_ACCEL_Z
```

Mission PlannerからのAUTOウェイポイント飛行では、以下の安定優先設定にしています。

```text
WPNAV_SPEED 200
WPNAV_ACCEL 80
WPNAV_ACCEL_C 80
WPNAV_RADIUS 150
WPNAV_SPEED_UP 80
WPNAV_SPEED_DN 60
WPNAV_ACCEL_Z 50
LOIT_SPEED 100
LOIT_ACC_MAX 100
LOIT_BRK_ACC 70
LOIT_BRK_DELAY 0.20
LOIT_BRK_JERK 300
PILOT_SPEED_UP 80
PILOT_SPEED_DN 60
PILOT_ACCEL_Z 50
```

単位に注意してください。`WPNAV_SPEED 200` は 200 m/s ではなく 200 cm/s、つまり 2 m/s です。`WPNAV_RADIUS 150` は 150 cm、つまり 1.5 m です。

この修正は以下の2つに反映済みです。

```bash
/home/nokimo/lab_hexa_env_463/params/normal_hexa_mission_planner.parm
/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm
```

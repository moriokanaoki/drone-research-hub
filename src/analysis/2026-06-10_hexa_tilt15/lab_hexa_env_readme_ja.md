# 研究室用 Hexa Gazebo/SITL/Mission Planner 環境

この環境は、研究室で使う標準フローに合わせて整理したものです。

```text
Gazebo起動
↓
ArduPilot SITL起動
↓
Mission Planner接続
↓
Mission Plannerでパラメータ調整・ウェイポイント設定
↓
AUTO飛行
↓
ログからグラフ化・評価
```

## 置き場所

WSL Ubuntu-2 側:

```bash
/home/nokimo/lab_hexa_env
```

主な構成:

```text
/home/nokimo/lab_hexa_env
├── normal
│   ├── 1_start_gazebo_server.sh
│   ├── 2_start_gazebo_gui.sh
│   └── 3_start_sitl_for_mission_planner.sh
├── tilt15
│   ├── 1_start_gazebo_server.sh
│   ├── 2_start_gazebo_gui.sh
│   └── 3_start_sitl_for_mission_planner.sh
├── params
│   ├── normal_hexa_mission_planner.parm
│   └── tilt15_hexa_mission_planner.parm
├── logs
├── status.sh
└── stop_all.sh
```

## ノーマルHexaの起動

ターミナル1:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/normal/1_start_gazebo_server.sh"
```

ターミナル2:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/normal/2_start_gazebo_gui.sh"
```

ターミナル3:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/normal/3_start_sitl_for_mission_planner.sh"
```

## 15度ティルトHexaの起動

ターミナル1:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/tilt15/1_start_gazebo_server.sh"
```

ターミナル2:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/tilt15/2_start_gazebo_gui.sh"
```

ターミナル3:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/tilt15/3_start_sitl_for_mission_planner.sh"
```

## Mission Planner接続

Mission Planner側:

```text
接続方式: TCP
Host: 127.0.0.1
Port: 5760
Baud: TCPなので任意
```

接続後、Mission PlannerのFlight Plan画面でウェイポイントを作成し、`Write WPs` でSITLへ書き込みます。

## AUTOミッションを飛ばすときの注意

この環境では、Mission PlannerからAUTOミッションを実行しやすいように以下のパラメータを入れています。

```text
AUTO_OPTIONS 3
WPNAV_SPD 2.0
WPNAV_ACC 2.5
WPNAV_ACC_CNR 2.5
WPNAV_RADIUS_M 1.5
SCR_ENABLE 1
SCR_HEAP_SIZE 100000
```

意味:

```text
AUTO_OPTIONS 3
  AUTOでのARMと、RCスロットルを上げないAUTO離陸を許可

WPNAV_SPD / WPNAV_ACC / WPNAV_ACC_CNR
  AUTOウェイポイント飛行時の速度・加速度・角通過の調整

WPNAV_RADIUS_M
  ウェイポイント到達判定半径

SCR_ENABLE / SCR_HEAP_SIZE
  Luaスクリプトを有効化
```

## Mission Plannerでの基本操作

1. Gazebo serverを起動
2. Gazebo GUIを起動
3. SITLを起動
4. Mission Plannerで `TCP 127.0.0.1:5760` に接続
5. Flight Planでウェイポイントを設定
6. `Write WPs` を押す
7. 必要に応じてパラメータ調整
8. ARM
9. AUTOへ変更
10. Gazebo上で飛行を確認

もしAUTO TAKEOFFが進まない場合:

```text
GUIDEDで離陸
↓
AUTOへ切り替え
```

でも運用できます。

## ログ

起動ログは以下に保存されます。

```bash
/home/nokimo/lab_hexa_env/logs
```

ArduPilotのBINログは通常、以下に保存されます。

```bash
/home/nokimo/ardupilot/logs
```

Mission Planner側でもDataFlash Logを取得できます。

## 停止

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/stop_all.sh"
```

状態確認:

```bash
wsl.exe -d Ubuntu-2 -- bash -lc "/home/nokimo/lab_hexa_env/status.sh"
```

## 研究としての整理

この環境では、Codexが自動でミッションを実行するのではなく、研究室の従来運用に合わせてMission Plannerを中心にします。

```text
機体モデル: Gazebo
制御: ArduPilot SITL
ミッション作成・パラメータ調整: Mission Planner
特殊Hexaミキサ: Lua
評価: ログからPython等でグラフ化
```

ノーマルHexaと15度ティルトHexaの違い:

```text
ノーマルHexa:
  Luaで通常Hexa Xミキサを定義
  水平移動は機体を傾けて行う

15度ティルトHexa:
  Luaで15度ティルト6DoFミキサを定義
  プロペラ傾斜による水平推力成分を利用
```


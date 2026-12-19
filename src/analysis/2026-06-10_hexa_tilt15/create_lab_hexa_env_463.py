from pathlib import Path
import os
import shutil

BASE = Path("/home/nokimo/lab_hexa_env_463")
ARDU = Path("/home/nokimo/ardupilot-Copter-4.6.3")
GAZEBO = Path("/home/nokimo/gz_ws/src/ardupilot_gazebo")
PYTHON = Path("/home/nokimo/venv-ardupilot/bin/python")

FILES = {}

FILES["normal/1_start_gazebo_server.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GAZEBO}/models:{GAZEBO}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GAZEBO}/build
mkdir -p {BASE}/logs
cd {GAZEBO}/worlds
echo '[1/3] Starting Gazebo server for ArduPilot 4.6.3: normal Hexa'
echo 'World: hex_x_runway.sdf'
gz sim -v3 -s -r hex_x_runway.sdf 2>&1 | tee {BASE}/logs/normal_hexa_gazebo_server.log
"""

FILES["normal/2_start_gazebo_gui.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GAZEBO}/models:{GAZEBO}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GAZEBO}/build
mkdir -p {BASE}/logs
echo '[2/3] Starting Gazebo GUI for ArduPilot 4.6.3: normal Hexa'
gz sim -v3 -g 2>&1 | tee {BASE}/logs/normal_hexa_gazebo_gui.log
"""

FILES["normal/3_start_sitl_for_mission_planner.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
mkdir -p {BASE}/logs
cd {ARDU}
mkdir -p scripts
rm -f scripts/*.lua
cp {ARDU}/lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua scripts/
echo '[3/3] Starting ArduPilot 4.6.3 SITL for Mission Planner: normal Hexa'
echo 'Mission Planner connection: TCP, host 127.0.0.1, port 5760'
echo 'Use Mission Planner: PLAN -> Write WPs -> ACTIONS/Flight Data -> AUTO -> Arm/Takeoff/Start mission'
{PYTHON} Tools/autotest/sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --no-mavproxy --no-rebuild -w --add-param-file={BASE}/params/normal_hexa_mission_planner.parm 2>&1 | tee {BASE}/logs/normal_hexa_sitl.log
"""

FILES["tilt15/1_start_gazebo_server.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GAZEBO}/models:{GAZEBO}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GAZEBO}/build
mkdir -p {BASE}/logs
cd {GAZEBO}/worlds
echo '[1/3] Starting Gazebo server for ArduPilot 4.6.3: 15 deg tilt Hexa'
echo 'World: hex_x_tilt15_runway.sdf'
gz sim -v3 -s -r hex_x_tilt15_runway.sdf 2>&1 | tee {BASE}/logs/tilt15_hexa_gazebo_server.log
"""

FILES["tilt15/2_start_gazebo_gui.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GAZEBO}/models:{GAZEBO}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GAZEBO}/build
mkdir -p {BASE}/logs
echo '[2/3] Starting Gazebo GUI for ArduPilot 4.6.3: 15 deg tilt Hexa'
gz sim -v3 -g 2>&1 | tee {BASE}/logs/tilt15_hexa_gazebo_gui.log
"""

FILES["tilt15/3_start_sitl_for_mission_planner.sh"] = f"""#!/usr/bin/env bash
set -euo pipefail
mkdir -p {BASE}/logs
cd {ARDU}
mkdir -p scripts
rm -f scripts/*.lua
cp {ARDU}/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua scripts/
echo '[3/3] Starting ArduPilot 4.6.3 SITL for Mission Planner: 15 deg tilt Hexa'
echo 'Mission Planner connection: TCP, host 127.0.0.1, port 5760'
echo 'Use Mission Planner: PLAN -> Write WPs -> ACTIONS/Flight Data -> AUTO -> Arm/Takeoff/Start mission'
{PYTHON} Tools/autotest/sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --no-mavproxy --no-rebuild -w --add-param-file={BASE}/params/tilt15_hexa_mission_planner.parm 2>&1 | tee {BASE}/logs/tilt15_hexa_sitl.log
"""

FILES["status.sh"] = """#!/usr/bin/env bash
set -euo pipefail
echo '=== Gazebo / SITL processes ==='
pgrep -af 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || echo 'No Gazebo/SITL related processes found.'
echo
echo '=== Listening MAVLink ports ==='
ss -ltnp 2>/dev/null | grep -E ':(5760|5762|5763|14550|14551)\\b' || echo 'No common MAVLink TCP ports found.'
"""

FILES["stop_all.sh"] = """#!/usr/bin/env bash
set -euo pipefail
pids=$(pgrep -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true)
if [ -z "$pids" ]; then
  echo 'No Gazebo/SITL related processes found.'
  exit 0
fi
echo "Stopping: $pids"
kill $pids 2>/dev/null || true
sleep 2
left=$(pgrep -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true)
if [ -n "$left" ]; then
  echo "Force stopping: $left"
  kill -9 $left 2>/dev/null || true
fi
"""

FILES["docs/README_ja.md"] = """# ArduPilot 4.6.3 Mission Planner用 Hexa Gazebo/SITL環境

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

"""

for rel, content in FILES.items():
    path = BASE / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if path.suffix == ".sh":
        path.chmod(path.stat().st_mode | 0o755)

(BASE / "params").mkdir(parents=True, exist_ok=True)
shutil.copyfile(
    ARDU / "Tools/autotest/default_params/gazebo-hexa-x-lua-mission-planner.parm",
    BASE / "params/normal_hexa_mission_planner.parm",
)
shutil.copyfile(
    ARDU / "Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm",
    BASE / "params/tilt15_hexa_mission_planner.parm",
)

print(f"Created {BASE}")

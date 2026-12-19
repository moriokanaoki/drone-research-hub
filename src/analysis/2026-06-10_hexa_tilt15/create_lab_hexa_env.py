from pathlib import Path


ROOT = Path("/home/nokimo/lab_hexa_env")
ARDU = Path("/home/nokimo/ardupilot")
GZ = Path("/home/nokimo/gz_ws/src/ardupilot_gazebo")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def make_vehicle_scripts(vehicle_dir: Path, name: str, world: str, lua_src: str, param: str) -> None:
    write(
        vehicle_dir / "1_start_gazebo_server.sh",
        f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GZ}/models:{GZ}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GZ}/build
mkdir -p {ROOT}/logs
cd {GZ}/worlds
echo '[1/3] Starting Gazebo server: {world}'
gz sim -v3 -s -r {world} 2>&1 | tee {ROOT}/logs/{name}_gazebo_server.log
""",
    )
    write(
        vehicle_dir / "2_start_gazebo_gui.sh",
        f"""#!/usr/bin/env bash
set -euo pipefail
export GZ_SIM_RESOURCE_PATH={GZ}/models:{GZ}/worlds
export GZ_SIM_SYSTEM_PLUGIN_PATH={GZ}/build
mkdir -p {ROOT}/logs
echo '[2/3] Starting Gazebo GUI'
gz sim -v3 -g 2>&1 | tee {ROOT}/logs/{name}_gazebo_gui.log
""",
    )
    write(
        vehicle_dir / "3_start_sitl_for_mission_planner.sh",
        f"""#!/usr/bin/env bash
set -euo pipefail
mkdir -p {ROOT}/logs
cd {ARDU}
rm -f scripts/*.lua
cp {lua_src} scripts/$(basename {lua_src})
echo '[3/3] Starting ArduPilot SITL for Mission Planner: {name}'
echo 'Mission Planner connection: TCP, host 127.0.0.1, port 5760'
python3 Tools/autotest/sim_vehicle.py -v ArduCopter -f gazebo-iris --model JSON --no-mavproxy --no-rebuild -w --add-param-file={param} 2>&1 | tee {ROOT}/logs/{name}_sitl.log
""",
    )


def main() -> None:
    for d in ["normal", "tilt15", "logs", "docs", "params"]:
        (ROOT / d).mkdir(parents=True, exist_ok=True)

    make_vehicle_scripts(
        ROOT / "normal",
        "normal_hexa",
        "hex_x_runway.sdf",
        "/home/nokimo/ardupilot/lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua",
        f"{ROOT}/params/normal_hexa_mission_planner.parm",
    )
    make_vehicle_scripts(
        ROOT / "tilt15",
        "tilt15_hexa",
        "hex_x_tilt15_runway.sdf",
        "/home/nokimo/ardupilot/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua",
        f"{ROOT}/params/tilt15_hexa_mission_planner.parm",
    )

    write(
        ROOT / "stop_all.sh",
        """#!/usr/bin/env bash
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
""",
    )
    write(
        ROOT / "status.sh",
        """#!/usr/bin/env bash
set -euo pipefail
pgrep -af 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || echo 'No Gazebo/SITL related processes found.'
""",
    )


if __name__ == "__main__":
    main()

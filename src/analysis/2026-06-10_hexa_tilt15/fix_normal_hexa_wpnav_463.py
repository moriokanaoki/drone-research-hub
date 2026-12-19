from datetime import datetime
from pathlib import Path
import shutil

PARAMS = [
    Path("/home/nokimo/lab_hexa_env_463/params/normal_hexa_mission_planner.parm"),
    Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm"),
]

remove_prefixes = {
    "WP_SPD",
    "WP_ACC",
    "WP_RADIUS_M",
    "WP_SPD_UP",
    "WP_SPD_DN",
    "WP_ACC_Z",
    "WP_ACC_CNR",
    "WPNAV_SPD",
    "WPNAV_ACC",
    "WPNAV_ACC_CNR",
    "WPNAV_RADIUS_M",
    "LOIT_SPEED_MS",
    "LOIT_ACC_MAX_M",
    "LOIT_BRK_ACC_M",
    "LOIT_BRK_JRK_M",
    "PILOT_SPD_UP",
    "PILOT_SPD_DN",
    "PILOT_ACC_Z",
    "WPNAV_SPEED",
    "WPNAV_ACCEL",
    "WPNAV_ACCEL_C",
    "WPNAV_RADIUS",
    "WPNAV_SPEED_UP",
    "WPNAV_SPEED_DN",
    "WPNAV_ACCEL_Z",
    "LOIT_SPEED",
    "LOIT_ACC_MAX",
    "LOIT_BRK_ACC",
    "LOIT_BRK_DELAY",
    "LOIT_BRK_JERK",
    "PILOT_SPEED_UP",
    "PILOT_SPEED_DN",
    "PILOT_ACCEL_Z",
}

stable_block = """

# ArduPilot 4.6.3 valid WP/Loiter tuning for stable Mission Planner AUTO tests
# Units: WPNAV_SPEED/RADIUS are cm or cm/s, not meters.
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
"""

for param in PARAMS:
    backup = param.with_suffix(param.suffix + f".before_wpnav_fix_{datetime.now():%Y%m%d_%H%M%S}")
    shutil.copyfile(param, backup)

    lines = []
    for line in param.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        key = line.split(None, 1)[0] if stripped and not line.lstrip().startswith("#") else ""
        if key in remove_prefixes:
            continue
        if "ArduPilot 4.6.3 valid WP/Loiter tuning" in line:
            continue
        if "Units: WPNAV_SPEED/RADIUS are cm or cm/s" in line:
            continue
        lines.append(line)

    param.write_text("\n".join(lines).rstrip() + stable_block, encoding="utf-8")
    print(f"updated={param}")
    print(f"backup={backup}")

from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for path in [PARAM, AP_PARAM]:
    shutil.copyfile(path, path.with_suffix(path.suffix + f".before_wp_precision_v2_{ts}"))

keys = {
    "WPNAV_SPEED", "WPNAV_ACCEL", "WPNAV_ACCEL_C", "WPNAV_RADIUS",
    "WPNAV_SPEED_UP", "WPNAV_SPEED_DN", "WPNAV_ACCEL_Z",
    "LOIT_SPEED", "LOIT_ACC_MAX", "LOIT_BRK_ACC", "LOIT_BRK_DELAY", "LOIT_BRK_JERK",
    "PSC_POSXY_P", "PSC_VELXY_P", "PSC_VELXY_I", "PSC_VELXY_D",
    "PSC_VELXY_IMAX", "PSC_VELXY_FLTE", "PSC_VELXY_FLTD",
}

block = """

# 2026-06-29 tilt15 waypoint-precision tuning v2
# Slightly slower than v1, with tighter waypoint radius.
WPNAV_SPEED 80
WPNAV_ACCEL 35
WPNAV_ACCEL_C 20
WPNAV_RADIUS 20
WPNAV_SPEED_UP 70
WPNAV_SPEED_DN 50
WPNAV_ACCEL_Z 40
LOIT_SPEED 70
LOIT_ACC_MAX 70
LOIT_BRK_ACC 130
LOIT_BRK_DELAY 0.00
LOIT_BRK_JERK 900
PSC_POSXY_P 0.70
PSC_VELXY_P 1.05
PSC_VELXY_I 0.04
PSC_VELXY_D 0.40
PSC_VELXY_IMAX 0.15
PSC_VELXY_FLTE 5.0
PSC_VELXY_FLTD 5.0
"""

lines = []
for line in PARAM.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
    if key in keys:
        continue
    if "tilt15 waypoint-precision" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)
print("tilt15 waypoint precision v2 settings applied")

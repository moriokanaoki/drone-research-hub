from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for path in [PARAM, AP_PARAM, LUA]:
    shutil.copyfile(path, path.with_suffix(path.suffix + f".before_wp_precision_{ts}"))

keys = {
    "WPNAV_SPEED", "WPNAV_ACCEL", "WPNAV_ACCEL_C", "WPNAV_RADIUS",
    "WPNAV_SPEED_UP", "WPNAV_SPEED_DN", "WPNAV_ACCEL_Z",
    "LOIT_SPEED", "LOIT_ACC_MAX", "LOIT_BRK_ACC", "LOIT_BRK_DELAY", "LOIT_BRK_JERK",
    "PILOT_SPEED_UP", "PILOT_SPEED_DN", "PILOT_ACCEL_Z",
    "PSC_NE_POS_P", "PSC_NE_VEL_P", "PSC_NE_VEL_I", "PSC_NE_VEL_D",
    "PSC_NE_VEL_IMAX", "PSC_NE_VEL_FLTE", "PSC_NE_VEL_FLTD", "PSC_NE_VEL_FF",
    "PSC_POSXY_P", "PSC_VELXY_P", "PSC_VELXY_I", "PSC_VELXY_D",
    "PSC_VELXY_IMAX", "PSC_VELXY_FLTE", "PSC_VELXY_FLTD",
    "GUID_OPTIONS",
}

block = """

# 2026-06-29 tilt15 waypoint-precision tuning
# Prioritizes passing each waypoint over equal-speed comparison.
GUID_OPTIONS 64
WPNAV_SPEED 100
WPNAV_ACCEL 40
WPNAV_ACCEL_C 25
WPNAV_RADIUS 30
WPNAV_SPEED_UP 70
WPNAV_SPEED_DN 50
WPNAV_ACCEL_Z 40
LOIT_SPEED 80
LOIT_ACC_MAX 80
LOIT_BRK_ACC 120
LOIT_BRK_DELAY 0.00
LOIT_BRK_JERK 800
PILOT_SPEED_UP 80
PILOT_SPEED_DN 60
PILOT_ACCEL_Z 50

# Valid Copter 4.6.3 XY controller params.
PSC_POSXY_P 0.65
PSC_VELXY_P 1.00
PSC_VELXY_I 0.05
PSC_VELXY_D 0.35
PSC_VELXY_IMAX 0.20
PSC_VELXY_FLTE 5.0
PSC_VELXY_FLTD 5.0
"""

lines = []
for line in PARAM.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
    if key in keys:
        continue
    if "tilt15 fair-comparison" in line or "tilt15 precision tuning" in line or "tilt15 no-overshoot tuning" in line:
        continue
    if "tilt15 waypoint-precision" in line or "Valid Copter 4.6.3 XY" in line:
        continue
    if "PSC_* names are valid" in line or "Lower I avoids" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)

text = LUA.read_text(encoding="utf-8")
for old in [
    "local HGAIN = 2.0",
    "local HGAIN = 3.0",
    "local HGAIN = 3.2",
    "local HGAIN = 4.0",
    "local HGAIN = 5.0",
    "local HGAIN = 5.5",
]:
    text = text.replace(old, "local HGAIN = 5.5")
text = text.replace("Lua Hexa X Tilt15 fair compare v3", "Lua Hexa X Tilt15 WP precision")
text = text.replace("Lua Hexa X Tilt15 fair compare v2", "Lua Hexa X Tilt15 WP precision")
text = text.replace("Lua Hexa X Tilt15 fair compare", "Lua Hexa X Tilt15 WP precision")
text = text.replace("6DoF Tilt15: Fair Compare v3 Ready", "6DoF Tilt15: WP Precision Ready")
text = text.replace("6DoF Tilt15: Fair Compare v2 Ready", "6DoF Tilt15: WP Precision Ready")
text = text.replace("6DoF Tilt15: Fair Compare Ready", "6DoF Tilt15: WP Precision Ready")
LUA.write_text(text, encoding="utf-8")

print("tilt15 waypoint precision settings applied")

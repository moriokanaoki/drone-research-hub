from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for p in [PARAM, AP_PARAM, LUA]:
    shutil.copyfile(p, p.with_suffix(p.suffix + f".before_fair_compare_v3_{ts}"))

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

# 2026-06-28 tilt15 fair-comparison tuning v3
# WPNAV command conditions match normal Hexa.  PSC_* names are valid in Copter 4.6.3.
GUID_OPTIONS 64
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

# Valid Copter 4.6.3 XY position controller params.
# Lower I avoids slow integral overshoot; D adds braking/damping at corners.
PSC_POSXY_P 0.70
PSC_VELXY_P 1.05
PSC_VELXY_I 0.08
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
    if "PSC_* names are valid" in line or "Valid Copter" in line or "Lower I avoids" in line:
        continue
    if "Tilt-specific damping" in line or "Faster tilted-thrust" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)

text = LUA.read_text(encoding="utf-8")
for old in ["local HGAIN = 2.0", "local HGAIN = 3.0", "local HGAIN = 3.2", "local HGAIN = 4.0", "local HGAIN = 5.0", "local HGAIN = 5.5"]:
    text = text.replace(old, "local HGAIN = 5.5")
text = text.replace("Lua Hexa X Tilt15 fair compare v2", "Lua Hexa X Tilt15 fair compare v3")
text = text.replace("Lua Hexa X Tilt15 fair compare", "Lua Hexa X Tilt15 fair compare v3")
text = text.replace("6DoF Tilt15: Fair Compare v2 Ready", "6DoF Tilt15: Fair Compare v3 Ready")
text = text.replace("6DoF Tilt15: Fair Compare Ready", "6DoF Tilt15: Fair Compare v3 Ready")
LUA.write_text(text, encoding="utf-8")

print("tilt15 fair-comparison v3 valid PSC applied")

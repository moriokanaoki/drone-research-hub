from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for p in [PARAM, AP_PARAM, LUA]:
    shutil.copyfile(p, p.with_suffix(p.suffix + f".before_fair_compare_{ts}"))

keys = {
    "WPNAV_SPEED", "WPNAV_ACCEL", "WPNAV_ACCEL_C", "WPNAV_RADIUS",
    "WPNAV_SPEED_UP", "WPNAV_SPEED_DN", "WPNAV_ACCEL_Z",
    "LOIT_SPEED", "LOIT_ACC_MAX", "LOIT_BRK_ACC", "LOIT_BRK_DELAY", "LOIT_BRK_JERK",
    "PILOT_SPEED_UP", "PILOT_SPEED_DN", "PILOT_ACCEL_Z",
    "PSC_NE_POS_P", "PSC_NE_VEL_P", "PSC_NE_VEL_I", "PSC_NE_VEL_D",
    "PSC_NE_VEL_IMAX", "PSC_NE_VEL_FLTE", "PSC_NE_VEL_FLTD", "PSC_NE_VEL_FF",
    "GUID_OPTIONS",
}

block = """

# 2026-06-28 tilt15 fair-comparison tuning
# AUTO/WPNAV command conditions match normal Hexa for comparable waypoint tests.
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

# Tilt-specific damping only.  These are controller gains, not mission commands.
PSC_NE_POS_P 0.45
PSC_NE_VEL_P 0.62
PSC_NE_VEL_I 0.00
PSC_NE_VEL_D 0.10
PSC_NE_VEL_IMAX 0.20
PSC_NE_VEL_FLTE 4.0
PSC_NE_VEL_FLTD 4.0
PSC_NE_VEL_FF 0.00
"""

lines = []
for line in PARAM.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
    if key in keys:
        continue
    if "tilt15 precision tuning" in line or "tilt15 no-overshoot tuning" in line or "tilt15 fair-comparison" in line:
        continue
    if "Strong" in line or "Damped" in line or "Remove slow integral" in line or "Tilt-specific damping" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)

text = LUA.read_text(encoding="utf-8")
for old in ["local HGAIN = 2.0", "local HGAIN = 3.0", "local HGAIN = 3.2", "local HGAIN = 5.0"]:
    text = text.replace(old, "local HGAIN = 4.0")
text = text.replace("local ENABLE_6DOF_AFTER_MS = 16000", "local ENABLE_6DOF_AFTER_MS = 12000")
text = text.replace("Lua Hexa X Tilt15 precision v2", "Lua Hexa X Tilt15 fair compare")
text = text.replace("Lua Hexa X Tilt15 precision", "Lua Hexa X Tilt15 fair compare")
text = text.replace("Lua Hexa X Tilt15 no-overshoot", "Lua Hexa X Tilt15 fair compare")
text = text.replace("6DoF Tilt15: Precision v2 Ready", "6DoF Tilt15: Fair Compare Ready")
text = text.replace("6DoF Tilt15: Precision Tuned Ready", "6DoF Tilt15: Fair Compare Ready")
text = text.replace("6DoF Tilt15: No-overshoot Tuned Ready", "6DoF Tilt15: Fair Compare Ready")
LUA.write_text(text, encoding="utf-8")

print("tilt15 fair-comparison settings applied")

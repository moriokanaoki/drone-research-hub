from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for p in [PARAM, AP_PARAM, LUA]:
    shutil.copyfile(p, p.with_suffix(p.suffix + f".before_precision_v2_{ts}"))

keys = {
    "WPNAV_SPEED", "WPNAV_ACCEL", "WPNAV_ACCEL_C", "WPNAV_RADIUS",
    "WPNAV_SPEED_UP", "WPNAV_SPEED_DN", "WPNAV_ACCEL_Z",
    "LOIT_SPEED", "LOIT_ACC_MAX", "LOIT_BRK_ACC", "LOIT_BRK_DELAY", "LOIT_BRK_JERK",
    "PSC_NE_POS_P", "PSC_NE_VEL_P", "PSC_NE_VEL_I", "PSC_NE_VEL_D",
    "PSC_NE_VEL_IMAX", "PSC_NE_VEL_FLTE", "PSC_NE_VEL_FLTD", "PSC_NE_VEL_FF",
    "GUID_OPTIONS",
}

block = """

# 2026-06-28 tilt15 precision tuning v2 for 10 m square AUTO/WP mission
# Very low speed, smaller corner accel, and stronger damping.
GUID_OPTIONS 64
WPNAV_SPEED 40
WPNAV_ACCEL 15
WPNAV_ACCEL_C 10
WPNAV_RADIUS 25
WPNAV_SPEED_UP 45
WPNAV_SPEED_DN 35
WPNAV_ACCEL_Z 30
LOIT_SPEED 40
LOIT_ACC_MAX 35
LOIT_BRK_ACC 120
LOIT_BRK_DELAY 0.00
LOIT_BRK_JERK 900

# Remove slow integral chase and damp lateral oscillation.
PSC_NE_POS_P 0.25
PSC_NE_VEL_P 0.35
PSC_NE_VEL_I 0.00
PSC_NE_VEL_D 0.14
PSC_NE_VEL_IMAX 0.10
PSC_NE_VEL_FLTE 2.5
PSC_NE_VEL_FLTD 2.5
PSC_NE_VEL_FF 0.00
"""

lines = []
for line in PARAM.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
    if key in keys:
        continue
    if "tilt15 precision tuning" in line or "tilt15 no-overshoot tuning" in line:
        continue
    if "Strong" in line or "Damped" in line or "Remove slow integral" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)

text = LUA.read_text(encoding="utf-8")
for old in ["local HGAIN = 2.0", "local HGAIN = 3.0", "local HGAIN = 5.0"]:
    text = text.replace(old, "local HGAIN = 3.2")
text = text.replace("local ENABLE_6DOF_AFTER_MS = 12000", "local ENABLE_6DOF_AFTER_MS = 16000")
text = text.replace("Lua Hexa X Tilt15 precision", "Lua Hexa X Tilt15 precision v2")
text = text.replace("6DoF Tilt15: Precision Tuned Ready", "6DoF Tilt15: Precision v2 Ready")
LUA.write_text(text, encoding="utf-8")

print("precision v2 applied")

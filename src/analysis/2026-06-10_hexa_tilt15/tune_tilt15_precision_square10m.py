from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
for path in [PARAM, AP_PARAM, LUA]:
    shutil.copyfile(path, path.with_suffix(path.suffix + f".before_precision_{ts}"))

keys = {
    "WPNAV_SPEED", "WPNAV_ACCEL", "WPNAV_ACCEL_C", "WPNAV_RADIUS",
    "WPNAV_SPEED_UP", "WPNAV_SPEED_DN", "WPNAV_ACCEL_Z",
    "LOIT_SPEED", "LOIT_ACC_MAX", "LOIT_BRK_ACC", "LOIT_BRK_DELAY", "LOIT_BRK_JERK",
    "PSC_NE_POS_P", "PSC_NE_VEL_P", "PSC_NE_VEL_I", "PSC_NE_VEL_D",
    "PSC_NE_VEL_IMAX", "PSC_NE_VEL_FLTE", "PSC_NE_VEL_FLTD", "PSC_NE_VEL_FF",
    "GUID_OPTIONS",
}

block = """

# 2026-06-28 tilt15 precision tuning for 10 m square AUTO/WP mission
# Units: cm/s, cm/s/s, cm.  Prioritizes path accuracy over speed.
GUID_OPTIONS 64
WPNAV_SPEED 60
WPNAV_ACCEL 25
WPNAV_ACCEL_C 15
WPNAV_RADIUS 30
WPNAV_SPEED_UP 50
WPNAV_SPEED_DN 40
WPNAV_ACCEL_Z 35
LOIT_SPEED 50
LOIT_ACC_MAX 45
LOIT_BRK_ACC 100
LOIT_BRK_DELAY 0.00
LOIT_BRK_JERK 700

# Stronger damping for tilted-thrust horizontal translation.
PSC_NE_POS_P 0.32
PSC_NE_VEL_P 0.42
PSC_NE_VEL_I 0.03
PSC_NE_VEL_D 0.09
PSC_NE_VEL_IMAX 0.15
PSC_NE_VEL_FLTE 3.0
PSC_NE_VEL_FLTD 3.0
PSC_NE_VEL_FF 0.00
"""

lines = []
for line in PARAM.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
    if key in keys:
        continue
    if "tilt15 no-overshoot tuning" in line or "tilt15 precision tuning" in line:
        continue
    if "Damped horizontal position control" in line or "Stronger damping" in line:
        continue
    lines.append(line)

PARAM.write_text("\n".join(lines).rstrip() + block, encoding="utf-8")
shutil.copyfile(PARAM, AP_PARAM)

text = LUA.read_text(encoding="utf-8")
text = text.replace("local HGAIN = 5.0", "local HGAIN = 2.0")
text = text.replace("local HGAIN = 3.0", "local HGAIN = 2.0")
text = text.replace("local ENABLE_6DOF_AFTER_MS = 12000", "local ENABLE_6DOF_AFTER_MS = 16000")
text = text.replace("Lua Hexa X Tilt15 no-overshoot", "Lua Hexa X Tilt15 precision")
text = text.replace("Lua Hexa X Tilt15 square10m tuned", "Lua Hexa X Tilt15 precision")
text = text.replace("6DoF Tilt15: No-overshoot Tuned Ready", "6DoF Tilt15: Precision Tuned Ready")
text = text.replace("6DoF Tilt15: Square10m Tuned Ready", "6DoF Tilt15: Precision Tuned Ready")
LUA.write_text(text, encoding="utf-8")

print("precision tuning applied")
print(PARAM)
print(LUA)

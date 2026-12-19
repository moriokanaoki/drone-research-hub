from pathlib import Path
from datetime import datetime
import shutil

PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
AP_PARAM = Path("/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm")
LUA = Path("/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua")

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
for p in (PARAM, AP_PARAM, LUA):
    shutil.copyfile(p, p.with_suffix(p.suffix + f".before_no_overshoot_{timestamp}"))

param_keys = {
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
    "PSC_NE_POS_P",
    "PSC_NE_VEL_P",
    "PSC_NE_VEL_I",
    "PSC_NE_VEL_D",
    "PSC_NE_VEL_IMAX",
    "PSC_NE_VEL_FLTE",
    "PSC_NE_VEL_FLTD",
    "PSC_NE_VEL_FF",
}

stable_block = """

# 2026-06-28 tilt15 no-overshoot tuning for 10 m square AUTO mission
# Units: cm/s, cm/s/s, cm.  Designed for Mission Planner WP tests.
WPNAV_SPEED 100
WPNAV_ACCEL 40
WPNAV_ACCEL_C 25
WPNAV_RADIUS 50
WPNAV_SPEED_UP 60
WPNAV_SPEED_DN 50
WPNAV_ACCEL_Z 40
LOIT_SPEED 70
LOIT_ACC_MAX 60
LOIT_BRK_ACC 90
LOIT_BRK_DELAY 0.00
LOIT_BRK_JERK 500

# Damped horizontal position control for direct tilted-thrust movement.
PSC_NE_POS_P 0.40
PSC_NE_VEL_P 0.55
PSC_NE_VEL_I 0.06
PSC_NE_VEL_D 0.06
PSC_NE_VEL_IMAX 0.25
PSC_NE_VEL_FLTE 4.0
PSC_NE_VEL_FLTD 4.0
PSC_NE_VEL_FF 0.00
"""

def clean_param(path: Path):
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        key = stripped.split(None, 1)[0] if stripped and not stripped.startswith("#") else ""
        if key in param_keys:
            continue
        if "tilt15 no-overshoot tuning" in line:
            continue
        if "Damped horizontal position control" in line:
            continue
        lines.append(line)
    path.write_text("\n".join(lines).rstrip() + stable_block, encoding="utf-8")

clean_param(PARAM)
shutil.copyfile(PARAM, AP_PARAM)

lua_text = LUA.read_text(encoding="utf-8")
lua_text = lua_text.replace("local HGAIN = 5.0", "local HGAIN = 3.0")
lua_text = lua_text.replace(
    'motors:set_frame_string("Lua Hexa X Tilt15 square10m tuned")',
    'motors:set_frame_string("Lua Hexa X Tilt15 no-overshoot")',
)
lua_text = lua_text.replace(
    'gcs:send_text(6, "6DoF Tilt15: Square10m Tuned Ready")',
    'gcs:send_text(6, "6DoF Tilt15: No-overshoot Tuned Ready")',
)
LUA.write_text(lua_text, encoding="utf-8")

print(f"updated_param={PARAM}")
print(f"synced_param={AP_PARAM}")
print(f"updated_lua={LUA}")

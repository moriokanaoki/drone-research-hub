from __future__ import annotations

from pathlib import Path


ARDUPILOT = Path("/home/nokimo/ardupilot")
NORMAL_BASE = ARDUPILOT / "Tools/autotest/default_params/gazebo-hexa-x-lua.parm"
TILT_BASE = ARDUPILOT / "Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua.parm"
NORMAL_TUNED = ARDUPILOT / "Tools/autotest/default_params/gazebo-hexa-x-lua-square10m-tuned.parm"
TILT_TUNED = ARDUPILOT / "Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-square10m-tuned.parm"
TILT_LUA_BASE = ARDUPILOT / "lua_profiles/tilt15_hexa/tilt15_hexa.lua"
TILT_LUA_TUNED = ARDUPILOT / "lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua"
NORMAL_LUA_BASE = ARDUPILOT / "lua_profiles/normal_hexa/normal_hexa.lua"
NORMAL_LUA_TUNED = ARDUPILOT / "lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua"


NORMAL_OVERRIDES = {
    # The 10 m square requires more acceleration and stronger horizontal position hold
    # than the very gentle visual-demo setup.
    "ATC_ANGLE_MAX": "18",
    "ANGLE_MAX": "1800",
    "LOIT_SPEED_MS": "1.00",
    "LOIT_ACC_MAX_M": "2.00",
    "LOIT_BRK_ACC_M": "1.00",
    "PSC_NE_POS_P": "0.55",
    "PSC_NE_VEL_P": "0.70",
    "PSC_NE_VEL_I": "0.12",
    "PSC_NE_VEL_D": "0.03",
    "PSC_NE_VEL_IMAX": "0.40",
    "PSC_NE_VEL_FLTD": "5.0",
    "PSC_NE_VEL_FLTE": "5.0",
}


TILT_OVERRIDES = {
    # Keep the body nearly level, but let the position controller demand stronger
    # horizontal 6DoF thrust for the 10 m square.
    "ATC_ANGLE_MAX": "10",
    "ANGLE_MAX": "1000",
    "LOIT_SPEED_MS": "0.80",
    "LOIT_ACC_MAX_M": "1.50",
    "LOIT_BRK_ACC_M": "1.00",
    "PSC_NE_POS_P": "0.55",
    "PSC_NE_VEL_P": "0.80",
    "PSC_NE_VEL_I": "0.14",
    "PSC_NE_VEL_D": "0.02",
    "PSC_NE_VEL_IMAX": "0.50",
    "PSC_NE_VEL_FLTD": "5.0",
    "PSC_NE_VEL_FLTE": "5.0",
}


def write_overridden_params(src: Path, dst: Path, overrides: dict[str, str]) -> None:
    seen = set()
    lines = []
    for line in src.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            lines.append(line)
            continue
        parts = stripped.split()
        name = parts[0]
        if name in overrides:
            lines.append(f"{name} {overrides[name]}")
            seen.add(name)
        else:
            lines.append(line)
    lines.append("")
    lines.append("# square10m tuned overrides")
    for name, value in overrides.items():
        if name not in seen:
            lines.append(f"{name} {value}")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    NORMAL_LUA_TUNED.parent.mkdir(parents=True, exist_ok=True)
    TILT_LUA_TUNED.parent.mkdir(parents=True, exist_ok=True)
    NORMAL_LUA_TUNED.write_text(NORMAL_LUA_BASE.read_text(encoding="utf-8"), encoding="utf-8")

    tilt_lua = TILT_LUA_BASE.read_text(encoding="utf-8")
    tilt_lua = tilt_lua.replace("local HGAIN = 3.0", "local HGAIN = 5.0")
    tilt_lua = tilt_lua.replace("local ENABLE_6DOF_AFTER_MS = 20000", "local ENABLE_6DOF_AFTER_MS = 12000")
    tilt_lua = tilt_lua.replace(
        'motors:set_frame_string("Lua Hexa X Tilt15 staged no-tilt")',
        'motors:set_frame_string("Lua Hexa X Tilt15 square10m tuned")',
    )
    tilt_lua = tilt_lua.replace(
        'gcs:send_text(6, "6DoF Tilt15: Staged No-Tilt Ready")',
        'gcs:send_text(6, "6DoF Tilt15: Square10m Tuned Ready")',
    )
    TILT_LUA_TUNED.write_text(tilt_lua, encoding="utf-8")

    write_overridden_params(NORMAL_BASE, NORMAL_TUNED, NORMAL_OVERRIDES)
    write_overridden_params(TILT_BASE, TILT_TUNED, TILT_OVERRIDES)

    report = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_square5_compare/square10m_tuning_changes.md")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        """# 10 m Square Tracking Tuning Changes

## Files added

- Normal tuned params: `/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-lua-square10m-tuned.parm`
- Tilt tuned params: `/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-square10m-tuned.parm`
- Normal tuned Lua copy: `/home/nokimo/ardupilot/lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua`
- Tilt tuned Lua: `/home/nokimo/ardupilot/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua`

## Normal Hexa changes

- `ATC_ANGLE_MAX`: 12 -> 18 deg, `ANGLE_MAX`: 1200 -> 1800
  - Reason: the original setup limited horizontal acceleration too strongly for a 10 m square.
- `PSC_NE_POS_P`: added/set to 0.55
  - Reason: increase horizontal position error correction.
- `PSC_NE_VEL_P/I/D`: set to 0.70 / 0.12 / 0.03
  - Reason: improve braking and reduce corner lag.
- `LOIT_SPEED_MS`, `LOIT_ACC_MAX_M`, `LOIT_BRK_ACC_M`: raised to 1.00 / 2.00 / 1.00
  - Reason: allow the position controller to request stronger horizontal motion.

## 15 deg Tilt Hexa changes

- Lua `HGAIN`: 3.0 -> 5.0
  - Reason: increase horizontal thrust authority from the 15 deg tilted rotor components.
- Lua `ENABLE_6DOF_AFTER_MS`: 20000 -> 12000
  - Reason: enable no-tilt horizontal control earlier after takeoff.
- `PSC_NE_POS_P`: 0.25 -> 0.55
  - Reason: reduce slow following of the moving square target.
- `PSC_NE_VEL_P/I/D`: 0.35 / 0.08 / 0.00 -> 0.80 / 0.14 / 0.02
  - Reason: increase horizontal velocity correction and corner braking.
- `LOIT_SPEED_MS`, `LOIT_ACC_MAX_M`, `LOIT_BRK_ACC_M`: raised to 0.80 / 1.50 / 1.00
  - Reason: allow stronger horizontal 6DoF motion while keeping body tilt small.

Original normal/tilt profiles were not overwritten.
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

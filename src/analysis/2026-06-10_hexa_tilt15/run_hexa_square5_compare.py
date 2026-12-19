from __future__ import annotations

import csv
import math
import os
import signal
import subprocess
import time
from pathlib import Path

from pymavlink import mavutil


ARDUPILOT = Path("/home/nokimo/ardupilot")
GZ_WS = Path("/home/nokimo/gz_ws/src/ardupilot_gazebo")
OUT_DIR = Path("/home/nokimo/hexa_square5_compare")
WIN_OUT_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_square5_compare")

ALT_M = 1.3
SIDE_M = float(os.environ.get("SIDE_M", "1.0"))
SEGMENT_S = float(os.environ.get("SEGMENT_S", "7.0"))
LAPS = int(os.environ.get("LAPS", "5"))
TAKEOFF_HOLD_S = 22.0
FINAL_HOLD_S = 8.0
RUN_LABEL = f"square5_{SIDE_M:g}m"
RUN_TAG = os.environ.get("RUN_TAG", "")
if RUN_TAG:
    RUN_LABEL = f"{RUN_LABEL}_{RUN_TAG}"
SAFETY_TARGET_ERR_M = max(12.0, SIDE_M * 2.5)


last_hb = 0.0


def now() -> float:
    return time.monotonic()


def heartbeat(master):
    global last_hb
    if now() - last_hb > 0.5:
        master.mav.heartbeat_send(
            mavutil.mavlink.MAV_TYPE_GCS,
            mavutil.mavlink.MAV_AUTOPILOT_INVALID,
            0,
            0,
            0,
        )
        last_hb = now()


def recv(master, types=None, timeout=0.05):
    heartbeat(master)
    return master.recv_match(type=types, blocking=True, timeout=timeout)


def request_streams(master):
    for msg_id, interval_us in [
        (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_STATUSTEXT, 100000),
    ]:
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
            0,
            msg_id,
            interval_us,
            0,
            0,
            0,
            0,
            0,
        )


def wait_ready(master, seconds=35):
    print("wait EKF/GPS")
    end = now() + seconds
    while now() < end:
        msg = recv(master, ["STATUSTEXT", "HEARTBEAT"], 0.2)
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)


def arm_guided(master):
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4)
    for _ in range(20):
        recv(master, ["HEARTBEAT", "STATUSTEXT"], 0.1)

    for attempt in range(12):
        print("arm attempt", attempt + 1)
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0,
            1,
            0,
            0,
            0,
            0,
            0,
            0,
        )
        end = now() + 5
        while now() < end:
            msg = recv(master, ["COMMAND_ACK", "STATUSTEXT", "HEARTBEAT"], 0.1)
            if msg and msg.get_type() == "COMMAND_ACK":
                print("ACK", msg.command, msg.result)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            if msg and msg.get_type() == "HEARTBEAT":
                if msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                    print("armed True")
                    return
    raise RuntimeError("arm failed")


def send_target(master, t_s, target, velocity):
    mask = (
        mavutil.mavlink.POSITION_TARGET_TYPEMASK_VZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AX_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AY_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_RATE_IGNORE
    )
    master.mav.set_position_target_local_ned_send(
        int(t_s * 1000),
        1,
        1,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED,
        mask,
        target[0],
        target[1],
        target[2],
        velocity[0],
        velocity[1],
        0,
        0,
        0,
        0,
        0,
        0,
    )


def target_for_elapsed(elapsed, home):
    z = -ALT_M
    if elapsed < TAKEOFF_HOLD_S:
        return "takeoff_hold", (home[0], home[1], z), (0.0, 0.0), 0, 0

    mission_t = elapsed - TAKEOFF_HOLD_S
    total_square_s = LAPS * 4 * SEGMENT_S
    if mission_t >= total_square_s:
        return "final_home_hold", (home[0], home[1], z), (0.0, 0.0), LAPS, 0

    seg_index = int(mission_t // SEGMENT_S)
    frac = (mission_t % SEGMENT_S) / SEGMENT_S
    lap = seg_index // 4 + 1
    side = seg_index % 4
    corners = [
        (0.0, 0.0),
        (SIDE_M, 0.0),
        (SIDE_M, SIDE_M),
        (0.0, SIDE_M),
        (0.0, 0.0),
    ]
    ax, ay = corners[side]
    bx, by = corners[side + 1]
    x = ax + (bx - ax) * frac
    y = ay + (by - ay) * frac
    vx = (bx - ax) / SEGMENT_S
    vy = (by - ay) / SEGMENT_S
    return f"square_lap_{lap}_side_{side + 1}", (home[0] + x, home[1] + y, z), (vx, vy), lap, side + 1


def kill_process_tree(proc):
    if proc and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except ProcessLookupError:
            return
        time.sleep(3)
        if proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass


def start_process(cmd, cwd, log_path, env=None):
    fp = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=fp,
        stderr=subprocess.STDOUT,
        env=env,
        preexec_fn=os.setsid,
    )
    proc._log_fp = fp
    return proc


def close_process(proc):
    try:
        kill_process_tree(proc)
    finally:
        fp = getattr(proc, "_log_fp", None)
        if fp:
            fp.close()


def launch_stack(config):
    env = os.environ.copy()
    env["GZ_SIM_RESOURCE_PATH"] = f"{GZ_WS / 'models'}:{GZ_WS / 'worlds'}"
    env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = str(GZ_WS / "build")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    subprocess.run(["bash", "-lc", "pkill -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true"], check=False)
    time.sleep(3)
    subprocess.run(["bash", "-lc", "rm -f scripts/*.lua"], cwd=ARDUPILOT, check=True)
    subprocess.run(["cp", config["lua"], "scripts/" + Path(config["lua"]).name], cwd=ARDUPILOT, check=True)

    gz = start_process(
        ["gz", "sim", "-v3", "-s", "-r", config["world"]],
        GZ_WS / "worlds",
        OUT_DIR / f"{config['name']}_gz_server.log",
        env,
    )
    time.sleep(8)
    sitl = start_process(
        [
            "python3",
            "Tools/autotest/sim_vehicle.py",
            "-v",
            "ArduCopter",
            "-f",
            "gazebo-iris",
            "--model",
            "JSON",
            "--no-mavproxy",
            "--no-rebuild",
            "-w",
            f"--add-param-file={config['params']}",
        ],
        ARDUPILOT,
        OUT_DIR / f"{config['name']}_sitl.log",
        env,
    )
    time.sleep(12)
    return gz, sitl


def fly_square(config):
    global last_hb
    last_hb = 0.0
    print(f"=== {config['name']} ===")
    gz = sitl = None
    rows = []
    aborted = False
    abort_reason = ""
    try:
        gz, sitl = launch_stack(config)
        master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", source_system=255, source_component=0)
        master.wait_heartbeat(timeout=45)
        request_streams(master)
        wait_ready(master)
        arm_guided(master)

        print("takeoff")
        master.mav.command_long_send(
            1, 1, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, ALT_M
        )
        for _ in range(30):
            recv(master, ["COMMAND_ACK", "STATUSTEXT"], 0.1)

        home = None
        last_pos = None
        last_att = None
        last_servo = None
        start = now()
        last_target_send = 0.0
        mission_duration = TAKEOFF_HOLD_S + LAPS * 4 * SEGMENT_S + FINAL_HOLD_S

        while now() - start < mission_duration:
            msg = recv(master, ["LOCAL_POSITION_NED", "ATTITUDE", "SERVO_OUTPUT_RAW", "STATUSTEXT"], 0.04)
            t = now() - start
            if msg:
                msg_type = msg.get_type()
                if msg_type == "LOCAL_POSITION_NED":
                    last_pos = msg
                    if home is None and -msg.z > 0.25:
                        home = (msg.x, msg.y)
                elif msg_type == "ATTITUDE":
                    last_att = msg
                elif msg_type == "SERVO_OUTPUT_RAW":
                    last_servo = msg
                elif msg_type == "STATUSTEXT":
                    text = getattr(msg, "text", "")
                    if "PreArm" in text or "6DoF" in text or "EKF" in text:
                        print("TEXT", text)
            if not (home and last_pos and last_att):
                continue

            phase, target, velocity, lap, side = target_for_elapsed(t, home)
            if now() - last_target_send > 0.20:
                send_target(master, t, target, velocity)
                last_target_send = now()

            alt = -last_pos.z
            roll = math.degrees(last_att.roll)
            pitch = math.degrees(last_att.pitch)
            yaw = math.degrees(last_att.yaw)
            home_err = math.hypot(last_pos.x - home[0], last_pos.y - home[1])
            target_err = math.hypot(last_pos.x - target[0], last_pos.y - target[1])
            rp = max(abs(roll), abs(pitch))
            if rp > 45 or alt > 5.0 or target_err > SAFETY_TARGET_ERR_M:
                aborted = True
                abort_reason = f"safety rp={rp:.1f} alt={alt:.1f} target_err={target_err:.1f}"
                print("ABORT", abort_reason)
                break

            servo = [None] * 6
            if last_servo:
                servo = [
                    last_servo.servo1_raw,
                    last_servo.servo2_raw,
                    last_servo.servo3_raw,
                    last_servo.servo4_raw,
                    last_servo.servo5_raw,
                    last_servo.servo6_raw,
                ]

            rows.append(
                [
                    round(t, 2),
                    phase,
                    lap,
                    side,
                    last_pos.x,
                    last_pos.y,
                    alt,
                    target[0],
                    target[1],
                    -target[2],
                    velocity[0],
                    velocity[1],
                    roll,
                    pitch,
                    yaw,
                    home_err,
                    target_err,
                    max(abs(roll), abs(pitch)),
                ]
                + servo
            )
            if len(rows) % 250 == 0:
                print(
                    f"t={t:6.1f}s {phase:18s} "
                    f"pos=({last_pos.x:+.2f},{last_pos.y:+.2f},{alt:+.2f}) "
                    f"target=({target[0]:+.2f},{target[1]:+.2f}) err={target_err:.2f} rp={rp:.2f}"
                )

        print("land")
        master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 9)
        land_start = now()
        while now() - land_start < 35:
            msg = recv(master, "LOCAL_POSITION_NED", 0.1)
            if msg and -msg.z < 0.15:
                break
        master.mav.command_long_send(
            1, 1, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 0, 0, 0, 0, 0, 0, 0
        )
    finally:
        if sitl:
            close_process(sitl)
        if gz:
            close_process(gz)

    csv_path = OUT_DIR / f"{config['name']}_{RUN_LABEL}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(
            [
                "t",
                "phase",
                "lap",
                "side",
                "x",
                "y",
                "alt",
                "target_x",
                "target_y",
                "target_alt",
                "target_vx",
                "target_vy",
                "roll_deg",
                "pitch_deg",
                "yaw_deg",
                "home_err",
                "target_err",
                "abs_roll_pitch_deg",
                "servo1",
                "servo2",
                "servo3",
                "servo4",
                "servo5",
                "servo6",
            ]
        )
        writer.writerows(rows)

    target_errs = [r[16] for r in rows] or [float("nan")]
    rp_vals = [r[17] for r in rows] or [float("nan")]
    summary_path = OUT_DIR / f"{config['name']}_{RUN_LABEL}_summary.txt"
    with summary_path.open("w", encoding="utf-8") as fp:
        fp.write(f"name={config['name']}\n")
        fp.write(f"aborted={aborted}\n")
        fp.write(f"abort_reason={abort_reason}\n")
        fp.write(f"rows={len(rows)}\n")
        fp.write(f"side_m={SIDE_M}\n")
        fp.write(f"laps={LAPS}\n")
        fp.write(f"max_target_err_m={max(target_errs):.6f}\n")
        fp.write(f"mean_target_err_m={sum(target_errs) / len(target_errs):.6f}\n")
        fp.write(f"max_abs_roll_pitch_deg={max(rp_vals):.6f}\n")
        fp.write(f"final_home_err_m={rows[-1][15] if rows else float('nan'):.6f}\n")
    return csv_path


def main():
    configs = [
        {
            "name": "normal_hexa",
            "world": "hex_x_runway.sdf",
            "lua": os.environ.get("NORMAL_LUA", "/home/nokimo/ardupilot/lua_profiles/normal_hexa/normal_hexa.lua"),
            "params": os.environ.get("NORMAL_PARAMS", "/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-lua.parm"),
        },
        {
            "name": "tilt15_hexa",
            "world": "hex_x_tilt15_runway.sdf",
            "lua": os.environ.get("TILT_LUA", "/home/nokimo/ardupilot/lua_profiles/tilt15_hexa/tilt15_hexa.lua"),
            "params": os.environ.get("TILT_PARAMS", "/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua.parm"),
        },
    ]
    outputs = []
    for config in configs:
        outputs.append(fly_square(config))

    WIN_OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in OUT_DIR.glob(f"*{RUN_LABEL}*.csv"):
        subprocess.run(["cp", str(path), str(WIN_OUT_DIR / path.name)], check=True)
    for path in OUT_DIR.glob(f"*{RUN_LABEL}_summary.txt"):
        subprocess.run(["cp", str(path), str(WIN_OUT_DIR / path.name)], check=True)
    print("outputs:")
    for path in outputs:
        print(path)


if __name__ == "__main__":
    main()

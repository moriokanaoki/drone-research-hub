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
SIDE_M = 10.0
LAPS = int(os.environ.get("LAPS", "5"))
REACH_RADIUS_M = float(os.environ.get("REACH_RADIUS_M", "0.8"))
CORNER_TIMEOUT_S = float(os.environ.get("CORNER_TIMEOUT_S", "55"))
RUN_LABEL = os.environ.get("RUN_LABEL", "square10m_waypoint_tuned")

last_hb = 0.0


def now():
    return time.monotonic()


def heartbeat(master):
    global last_hb
    if now() - last_hb > 0.5:
        master.mav.heartbeat_send(mavutil.mavlink.MAV_TYPE_GCS, mavutil.mavlink.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        last_hb = now()


def recv(master, types=None, timeout=0.05):
    heartbeat(master)
    return master.recv_match(type=types, blocking=True, timeout=timeout)


def request_streams(master):
    for msg_id, interval_us in [
        (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_STATUSTEXT, 100000),
    ]:
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, msg_id, interval_us, 0, 0, 0, 0, 0)


def send_pos(master, t_s, target):
    mask = (
        mavutil.mavlink.POSITION_TARGET_TYPEMASK_VX_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_VY_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_VZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AX_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AY_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_RATE_IGNORE
    )
    master.mav.set_position_target_local_ned_send(
        int(t_s * 1000), 1, 1, mavutil.mavlink.MAV_FRAME_LOCAL_NED, mask,
        target[0], target[1], target[2],
        0, 0, 0, 0, 0, 0, 0, 0,
    )


def kill_tree(proc):
    if proc and proc.poll() is None:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        time.sleep(3)
        if proc.poll() is None:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)


def start_process(cmd, cwd, log_path, env):
    fp = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=str(cwd), stdout=fp, stderr=subprocess.STDOUT, env=env, preexec_fn=os.setsid)
    proc._log_fp = fp
    return proc


def close_process(proc):
    try:
        kill_tree(proc)
    finally:
        fp = getattr(proc, "_log_fp", None)
        if fp:
            fp.close()


def launch(config):
    env = os.environ.copy()
    env["GZ_SIM_RESOURCE_PATH"] = f"{GZ_WS / 'models'}:{GZ_WS / 'worlds'}"
    env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = str(GZ_WS / "build")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["bash", "-lc", "pkill -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true"], check=False)
    time.sleep(3)
    subprocess.run(["bash", "-lc", "rm -f scripts/*.lua"], cwd=ARDUPILOT, check=True)
    subprocess.run(["cp", config["lua"], "scripts/" + Path(config["lua"]).name], cwd=ARDUPILOT, check=True)
    gz = start_process(["gz", "sim", "-v3", "-s", "-r", config["world"]], GZ_WS / "worlds", OUT_DIR / f"{config['name']}_{RUN_LABEL}_gz.log", env)
    time.sleep(8)
    sitl = start_process(
        [
            "python3", "Tools/autotest/sim_vehicle.py", "-v", "ArduCopter", "-f", "gazebo-iris",
            "--model", "JSON", "--no-mavproxy", "--no-rebuild", "-w",
            f"--add-param-file={config['params']}",
        ],
        ARDUPILOT,
        OUT_DIR / f"{config['name']}_{RUN_LABEL}_sitl.log",
        env,
    )
    time.sleep(12)
    return gz, sitl


def arm_guided(master):
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4)
    for _ in range(20):
        recv(master, ["HEARTBEAT", "STATUSTEXT"], 0.1)
    for attempt in range(12):
        print("arm attempt", attempt + 1)
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)
        end = now() + 5
        while now() < end:
            msg = recv(master, ["HEARTBEAT", "STATUSTEXT", "COMMAND_ACK"], 0.1)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            if msg and msg.get_type() == "HEARTBEAT" and (msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED):
                print("armed True")
                return
    raise RuntimeError("arm failed")


def corner_sequence(home):
    corners = [(0, 0), (SIDE_M, 0), (SIDE_M, SIDE_M), (0, SIDE_M), (0, 0)]
    seq = []
    for lap in range(1, LAPS + 1):
        for side, xy in enumerate(corners[1:], start=1):
            seq.append((lap, side, (home[0] + xy[0], home[1] + xy[1], -ALT_M)))
    return seq


def fly(config):
    global last_hb
    last_hb = 0.0
    print(f"=== {config['name']} ===")
    rows = []
    reached = 0
    aborted = False
    abort_reason = ""
    gz = sitl = None
    try:
        gz, sitl = launch(config)
        master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", source_system=255, source_component=0)
        master.wait_heartbeat(timeout=45)
        request_streams(master)
        print("wait EKF/GPS")
        end = now() + 35
        while now() < end:
            msg = recv(master, ["STATUSTEXT", "HEARTBEAT"], 0.2)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
        arm_guided(master)
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, ALT_M)

        home = None
        last_pos = None
        last_att = None
        start = now()
        while now() - start < 28:
            msg = recv(master, ["LOCAL_POSITION_NED", "ATTITUDE", "STATUSTEXT"], 0.05)
            if msg and msg.get_type() == "LOCAL_POSITION_NED":
                last_pos = msg
                if home is None and -msg.z > 0.25:
                    home = (msg.x, msg.y)
            elif msg and msg.get_type() == "ATTITUDE":
                last_att = msg
            elif msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            if home:
                send_pos(master, now() - start, (home[0], home[1], -ALT_M))

        if home is None:
            raise RuntimeError("home not established")
        seq = corner_sequence(home)
        mission_start = now()
        for idx, (lap, side, target) in enumerate(seq, start=1):
            corner_start = now()
            stable_count = 0
            send_pos(master, now() - mission_start, target)
            while True:
                t = now() - mission_start
                msg = recv(master, ["LOCAL_POSITION_NED", "ATTITUDE", "STATUSTEXT"], 0.05)
                if msg and msg.get_type() == "LOCAL_POSITION_NED":
                    last_pos = msg
                elif msg and msg.get_type() == "ATTITUDE":
                    last_att = msg
                elif msg and msg.get_type() == "STATUSTEXT" and "6DoF" in getattr(msg, "text", ""):
                    print("TEXT", msg.text)
                if not (last_pos and last_att):
                    continue
                alt = -last_pos.z
                roll = math.degrees(last_att.roll)
                pitch = math.degrees(last_att.pitch)
                yaw = math.degrees(last_att.yaw)
                home_err = math.hypot(last_pos.x - home[0], last_pos.y - home[1])
                target_err = math.hypot(last_pos.x - target[0], last_pos.y - target[1])
                rp = max(abs(roll), abs(pitch))
                rows.append([
                    round(t, 2), f"lap_{lap}_corner_{side}", lap, side,
                    last_pos.x, last_pos.y, alt, target[0], target[1], -target[2],
                    0.0, 0.0, roll, pitch, yaw, home_err, target_err, rp,
                ])
                if len(rows) % 250 == 0:
                    print(f"t={t:6.1f}s lap={lap} corner={side} pos=({last_pos.x:+.1f},{last_pos.y:+.1f}) target=({target[0]:+.1f},{target[1]:+.1f}) err={target_err:.2f} rp={rp:.2f}")
                if rp > 45 or alt > 5.0:
                    aborted = True
                    abort_reason = f"safety rp={rp:.1f} alt={alt:.1f}"
                    break
                if target_err < REACH_RADIUS_M:
                    stable_count += 1
                else:
                    stable_count = 0
                if stable_count >= 8:
                    reached += 1
                    print(f"reached lap={lap} corner={side} err={target_err:.2f}")
                    break
                if now() - corner_start > CORNER_TIMEOUT_S:
                    print(f"timeout lap={lap} corner={side} err={target_err:.2f}")
                    break
            if aborted:
                break

        print("land")
        master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 9)
        land_start = now()
        while now() - land_start < 35:
            msg = recv(master, "LOCAL_POSITION_NED", 0.1)
            if msg and -msg.z < 0.15:
                break
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 0, 0, 0, 0, 0, 0, 0)
    finally:
        if sitl:
            close_process(sitl)
        if gz:
            close_process(gz)

    csv_path = OUT_DIR / f"{config['name']}_{RUN_LABEL}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["t", "phase", "lap", "side", "x", "y", "alt", "target_x", "target_y", "target_alt", "target_vx", "target_vy", "roll_deg", "pitch_deg", "yaw_deg", "home_err", "target_err", "abs_roll_pitch_deg"])
        writer.writerows(rows)
    errs = [r[16] for r in rows] or [float("nan")]
    rps = [r[17] for r in rows] or [float("nan")]
    with (OUT_DIR / f"{config['name']}_{RUN_LABEL}_summary.txt").open("w", encoding="utf-8") as fp:
        fp.write(f"name={config['name']}\n")
        fp.write(f"aborted={aborted}\nabort_reason={abort_reason}\n")
        fp.write(f"rows={len(rows)}\nside_m={SIDE_M}\nlaps={LAPS}\n")
        fp.write(f"corners_reached={reached}/{LAPS*4}\n")
        fp.write(f"max_target_err_m={max(errs):.6f}\nmean_target_err_m={sum(errs)/len(errs):.6f}\n")
        fp.write(f"max_abs_roll_pitch_deg={max(rps):.6f}\nfinal_home_err_m={rows[-1][15] if rows else float('nan'):.6f}\n")
    return csv_path


def main():
    configs = [
        {
            "name": "normal_hexa",
            "world": "hex_x_runway.sdf",
            "lua": "/home/nokimo/ardupilot/lua_profiles/normal_hexa_tuned_square10m/normal_hexa_tuned_square10m.lua",
            "params": "/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-lua-square10m-tuned.parm",
        },
        {
            "name": "tilt15_hexa",
            "world": "hex_x_tilt15_runway.sdf",
            "lua": "/home/nokimo/ardupilot/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua",
            "params": "/home/nokimo/ardupilot/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-square10m-tuned.parm",
        },
    ]
    outputs = [fly(c) for c in configs]
    WIN_OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in OUT_DIR.glob(f"*{RUN_LABEL}*.csv"):
        subprocess.run(["cp", str(path), str(WIN_OUT_DIR / path.name)], check=True)
    for path in OUT_DIR.glob(f"*{RUN_LABEL}_summary.txt"):
        subprocess.run(["cp", str(path), str(WIN_OUT_DIR / path.name)], check=True)
    print("outputs:")
    for p in outputs:
        print(p)


if __name__ == "__main__":
    main()

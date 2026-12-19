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
OUT_DIR = Path("/home/nokimo/hexa_auto_mission_square10m")
WIN_OUT_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_auto_mission_square10m")

SIDE_M = 10.0
LAPS = 5
ALT_M = 3.0
RUN_LABEL = os.environ.get("RUN_LABEL", "auto_mission_square10m_stable")
MISSION_ACCEPT_RADIUS_M = float(os.environ.get("MISSION_ACCEPT_RADIUS_M", "1.5"))
MAX_AUTO_TIME_S = float(os.environ.get("MAX_AUTO_TIME_S", "1200"))
EARTH_RADIUS_M = 6378137.0

last_hb = 0.0


def now() -> float:
    return time.monotonic()


def heartbeat(master) -> None:
    global last_hb
    if now() - last_hb > 0.5:
        master.mav.heartbeat_send(mavutil.mavlink.MAV_TYPE_GCS, mavutil.mavlink.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        last_hb = now()


def recv(master, types=None, timeout=0.05):
    heartbeat(master)
    return master.recv_match(type=types, blocking=True, timeout=timeout)


def request_streams(master) -> None:
    for msg_id, interval_us in [
        (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_MISSION_CURRENT, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_STATUSTEXT, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_HEARTBEAT, 200000),
    ]:
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, msg_id, interval_us, 0, 0, 0, 0, 0)


def kill_tree(proc) -> None:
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


def start_process(cmd, cwd, log_path, env):
    fp = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=str(cwd), stdout=fp, stderr=subprocess.STDOUT, env=env, preexec_fn=os.setsid)
    proc._log_fp = fp
    return proc


def close_process(proc) -> None:
    try:
        kill_tree(proc)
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


def wait_ready(master):
    print("wait EKF/GPS")
    end = now() + 45
    while now() < end:
        msg = recv(master, ["STATUSTEXT", "HEARTBEAT", "GLOBAL_POSITION_INT"], 0.2)
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)


def get_home_global(master):
    lat = lon = None
    end = now() + 20
    while now() < end:
        msg = recv(master, "GLOBAL_POSITION_INT", 0.2)
        if msg and abs(msg.lat) > 100 and abs(msg.lon) > 100:
            lat = msg.lat / 1e7
            lon = msg.lon / 1e7
            break
    if lat is None or lon is None:
        raise RuntimeError("GLOBAL_POSITION_INT not available")
    return lat, lon


def offset_latlon(lat_deg, lon_deg, north_m, east_m):
    lat_rad = math.radians(lat_deg)
    dlat = north_m / EARTH_RADIUS_M
    dlon = east_m / (EARTH_RADIUS_M * math.cos(lat_rad))
    return lat_deg + math.degrees(dlat), lon_deg + math.degrees(dlon)


def build_mission(home_lat, home_lon):
    local_points = [(0.0, 0.0)]
    corners = [(SIDE_M, 0.0), (SIDE_M, SIDE_M), (0.0, SIDE_M), (0.0, 0.0)]
    for _ in range(LAPS):
        local_points.extend(corners)
    mission = []
    mission.append(("HOME", mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0.0, 0.0, 0.0))
    mission.append(("TAKEOFF", mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0.0, 0.0, ALT_M))
    for idx, (north, east) in enumerate(local_points[1:], start=1):
        mission.append((f"WP{idx}", mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, north, east, ALT_M))
    mission.append(("LAND", mavutil.mavlink.MAV_CMD_NAV_LAND, 0.0, 0.0, 0.0))

    items = []
    for seq, (label, command, north, east, alt) in enumerate(mission):
        lat, lon = offset_latlon(home_lat, home_lon, north, east)
        items.append({
            "seq": seq,
            "label": label,
            "command": command,
            "north_m": north,
            "east_m": east,
            "lat_int": int(round(lat * 1e7)),
            "lon_int": int(round(lon * 1e7)),
            "alt": alt,
        })
    return items


def upload_mission(master, items):
    master.mav.mission_clear_all_send(1, 1)
    end = now() + 5
    while now() < end:
        msg = recv(master, ["MISSION_ACK", "STATUSTEXT"], 0.2)
        if msg and msg.get_type() == "MISSION_ACK":
            break
    master.mav.mission_count_send(1, 1, len(items), mavutil.mavlink.MAV_MISSION_TYPE_MISSION)
    sent = set()
    deadline = now() + 60
    while len(sent) < len(items) and now() < deadline:
        msg = recv(master, ["MISSION_REQUEST_INT", "MISSION_REQUEST", "MISSION_ACK", "STATUSTEXT"], 0.5)
        if not msg:
            continue
        if msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)
            continue
        if msg.get_type() == "MISSION_ACK" and len(sent) == len(items):
            break
        if msg.get_type() not in ("MISSION_REQUEST_INT", "MISSION_REQUEST"):
            continue
        seq = int(msg.seq)
        item = items[seq]
        master.mav.mission_item_int_send(
            1, 1, item["seq"],
            mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
            item["command"],
            0,
            1,
            0.0, MISSION_ACCEPT_RADIUS_M, 0.0, 0.0,
            item["lat_int"],
            item["lon_int"],
            item["alt"],
            mavutil.mavlink.MAV_MISSION_TYPE_MISSION,
        )
        sent.add(seq)
    if len(sent) != len(items):
        raise RuntimeError(f"mission upload incomplete: {len(sent)}/{len(items)}")
    end = now() + 10
    while now() < end:
        msg = recv(master, ["MISSION_ACK", "STATUSTEXT"], 0.2)
        if msg and msg.get_type() == "MISSION_ACK":
            print("mission ack", msg.type)
            return
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)
    print("mission ack timeout after all items; continuing")


def set_mode(master, mode_name):
    mode_id = master.mode_mapping()[mode_name]
    for attempt in range(5):
        print("set_mode", mode_name, "attempt", attempt + 1)
        master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mode_id)
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_DO_SET_MODE,
            0,
            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
            mode_id,
            0,
            0,
            0,
            0,
            0,
        )
        end = now() + 5
        while now() < end:
            msg = recv(master, ["HEARTBEAT", "STATUSTEXT", "COMMAND_ACK"], 0.2)
            if not msg:
                continue
            if msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            elif msg.get_type() == "COMMAND_ACK":
                print("ACK", msg.command, msg.result)
            elif msg.get_type() == "HEARTBEAT" and msg.custom_mode == mode_id:
                return
    raise RuntimeError(f"mode {mode_name} not reached")


def arm(master):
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


def guided_takeoff(master, alt_m):
    set_mode(master, "GUIDED")
    arm(master)
    master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, alt_m)
    reached = False
    end = now() + 70
    while now() < end:
        msg = recv(master, ["LOCAL_POSITION_NED", "STATUSTEXT", "COMMAND_ACK"], 0.1)
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)
        if msg and msg.get_type() == "LOCAL_POSITION_NED":
            alt = -msg.z
            if alt > alt_m * 0.85:
                reached = True
                break
    if not reached:
        raise RuntimeError("guided takeoff did not reach target altitude")


def write_mission_csv(config_name, items):
    with (OUT_DIR / f"{config_name}_{RUN_LABEL}_mission.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=["seq", "label", "command", "north_m", "east_m", "lat_int", "lon_int", "alt"])
        writer.writeheader()
        writer.writerows(items)


def fly(config):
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
        home_lat, home_lon = get_home_global(master)
        items = build_mission(home_lat, home_lon)
        write_mission_csv(config["name"], items)
        upload_mission(master, items)
        master.mav.mission_set_current_send(1, 1, 0)
        guided_takeoff(master, ALT_M)
        time.sleep(2)
        master.mav.mission_set_current_send(1, 1, 2)
        set_mode(master, "AUTO")
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_MISSION_START,
            0,
            2,
            len(items) - 1,
            0,
            0,
            0,
            0,
            0,
        )

        start = now()
        last_pos = None
        last_att = None
        mission_seq = -1
        armed_state = True
        while now() - start < MAX_AUTO_TIME_S:
            msg = recv(master, ["LOCAL_POSITION_NED", "ATTITUDE", "MISSION_CURRENT", "HEARTBEAT", "STATUSTEXT"], 0.05)
            t = now() - start
            if msg:
                typ = msg.get_type()
                if typ == "LOCAL_POSITION_NED":
                    last_pos = msg
                elif typ == "ATTITUDE":
                    last_att = msg
                elif typ == "MISSION_CURRENT":
                    mission_seq = int(msg.seq)
                elif typ == "HEARTBEAT":
                    armed_state = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
                elif typ == "STATUSTEXT":
                    text = getattr(msg, "text", "")
                    if "Mission" in text or "6DoF" in text or "Land" in text:
                        print("TEXT", text)
            if last_pos and last_att:
                alt = -last_pos.z
                roll = math.degrees(last_att.roll)
                pitch = math.degrees(last_att.pitch)
                yaw = math.degrees(last_att.yaw)
                target = items[min(max(mission_seq, 0), len(items) - 1)] if mission_seq >= 0 else items[0]
                target_err = math.hypot(last_pos.x - target["north_m"], last_pos.y - target["east_m"])
                rows.append([
                    round(t, 2), mission_seq, last_pos.x, last_pos.y, alt,
                    target["north_m"], target["east_m"], target["alt"], target_err,
                    roll, pitch, yaw, max(abs(roll), abs(pitch)),
                ])
                if len(rows) % 300 == 0:
                    print(f"t={t:6.1f}s seq={mission_seq:2d} pos=({last_pos.x:+.1f},{last_pos.y:+.1f},{alt:+.1f}) err={target_err:.2f} rp={max(abs(roll),abs(pitch)):.2f}")
                if max(abs(roll), abs(pitch)) > 45 or alt > 12.0:
                    aborted = True
                    abort_reason = f"safety alt={alt:.1f} rp={max(abs(roll), abs(pitch)):.1f}"
                    print("ABORT", abort_reason)
                    break
            if t > 60 and not armed_state:
                break
        if rows and armed_state:
            master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, master.mode_mapping()["LAND"])
            time.sleep(5)
    finally:
        if sitl:
            close_process(sitl)
        if gz:
            close_process(gz)

    csv_path = OUT_DIR / f"{config['name']}_{RUN_LABEL}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["t", "mission_seq", "x", "y", "alt", "target_x", "target_y", "target_alt", "target_err", "roll_deg", "pitch_deg", "yaw_deg", "abs_roll_pitch_deg"])
        writer.writerows(rows)
    seqs = sorted({r[1] for r in rows})
    rps = [r[12] for r in rows] or [float("nan")]
    alts = [r[4] for r in rows] or [float("nan")]
    with (OUT_DIR / f"{config['name']}_{RUN_LABEL}_summary.txt").open("w", encoding="utf-8") as fp:
        fp.write(f"name={config['name']}\n")
        fp.write(f"aborted={aborted}\nabort_reason={abort_reason}\n")
        fp.write(f"rows={len(rows)}\n")
        fp.write(f"mission_sequences_seen={' '.join(map(str, seqs))}\n")
        fp.write(f"max_abs_roll_pitch_deg={max(rps):.6f}\n")
        fp.write(f"alt_min_m={min(alts):.6f}\nalt_max_m={max(alts):.6f}\n")
        fp.write(f"final_x_m={rows[-1][2] if rows else float('nan'):.6f}\n")
        fp.write(f"final_y_m={rows[-1][3] if rows else float('nan'):.6f}\n")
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
    only_vehicle = os.environ.get("VEHICLE", "")
    if only_vehicle:
        configs = [c for c in configs if c["name"] == only_vehicle]
    outputs = [fly(c) for c in configs]
    WIN_OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in OUT_DIR.glob(f"*{RUN_LABEL}*"):
        if path.is_file():
            subprocess.run(["cp", str(path), str(WIN_OUT_DIR / path.name)], check=True)
    print("outputs:")
    for path in outputs:
        print(path)


if __name__ == "__main__":
    main()

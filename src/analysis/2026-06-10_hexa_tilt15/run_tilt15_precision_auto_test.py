from __future__ import annotations

import csv
import math
import os
import signal
import subprocess
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

ARDU = Path("/home/nokimo/ardupilot-Copter-4.6.3")
PY = Path("/home/nokimo/venv-ardupilot/bin/python")
GZ = Path("/home/nokimo/gz_ws/src/ardupilot_gazebo")
OUT = Path(os.environ.get(
    "TILT15_TEST_OUT",
    "/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/tilt15_precision_auto_test",
))
PARAM = Path("/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm")
LUA = ARDU / "lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua"

SIDE_M = 10.0
LAPS = 3
ALT_M = 5.0
ACCEPT_RADIUS_M = float(os.environ.get("ACCEPT_RADIUS_M", "1.5"))
EARTH_RADIUS_M = 6378137.0

last_hb = 0.0


def now():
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


def recv(master, types=None, timeout=0.1):
    heartbeat(master)
    return master.recv_match(type=types, blocking=True, timeout=timeout)


def start_process(cmd, cwd, log_path, env):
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


def kill_proc(proc):
    if proc and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            time.sleep(3)
            if proc.poll() is None:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    fp = getattr(proc, "_log_fp", None)
    if fp:
        fp.close()


def cleanup_existing():
    subprocess.run(
        [
            "bash",
            "-lc",
            "pids=$(pgrep -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true); "
            "if [ -n \"$pids\" ]; then kill $pids 2>/dev/null || true; sleep 3; fi; "
            "pids=$(pgrep -f 'gz sim|arducopter|sim_vehicle.py|MAVProxy|xterm' || true); "
            "if [ -n \"$pids\" ]; then kill -9 $pids 2>/dev/null || true; fi",
        ],
        check=False,
    )


def launch_stack():
    OUT.mkdir(parents=True, exist_ok=True)
    cleanup_existing()
    env = os.environ.copy()
    env["GZ_SIM_RESOURCE_PATH"] = f"{GZ / 'models'}:{GZ / 'worlds'}"
    env["GZ_SIM_SYSTEM_PLUGIN_PATH"] = str(GZ / "build")
    subprocess.run(["bash", "-lc", "mkdir -p scripts && rm -f scripts/*.lua"], cwd=ARDU, check=True)
    subprocess.run(["cp", str(LUA), "scripts/"], cwd=ARDU, check=True)

    gz = start_process(
        ["gz", "sim", "-v3", "-s", "-r", "hex_x_tilt15_runway.sdf"],
        GZ / "worlds",
        OUT / "gazebo_server.log",
        env,
    )
    time.sleep(8)
    sitl = start_process(
        [
            str(PY),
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
            f"--add-param-file={PARAM}",
        ],
        ARDU,
        OUT / "sitl.log",
        env,
    )
    time.sleep(14)
    return gz, sitl


def set_msg_intervals(master):
    for msg_id, us in [
        (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_MISSION_CURRENT, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_STATUSTEXT, 100000),
    ]:
        master.mav.command_long_send(
            1, 1, mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, msg_id, us, 0, 0, 0, 0, 0
        )


def wait_global(master):
    end = now() + 60
    while now() < end:
        msg = recv(master, ["GLOBAL_POSITION_INT", "STATUSTEXT"], 0.2)
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)
        if msg and msg.get_type() == "GLOBAL_POSITION_INT" and abs(msg.lat) > 100 and abs(msg.lon) > 100:
            return msg.lat / 1e7, msg.lon / 1e7
    raise RuntimeError("GLOBAL_POSITION_INT timeout")


def offset_latlon(lat, lon, north, east):
    lat_rad = math.radians(lat)
    return (
        lat + math.degrees(north / EARTH_RADIUS_M),
        lon + math.degrees(east / (EARTH_RADIUS_M * math.cos(lat_rad))),
    )


def build_mission(home_lat, home_lon):
    mission = []
    mission.append(("HOME", mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0.0, 0.0, 0.0))
    mission.append(("TAKEOFF", mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0.0, 0.0, ALT_M))
    corners = [(SIDE_M, 0), (SIDE_M, SIDE_M), (0, SIDE_M), (0, 0)]
    for _ in range(LAPS):
        for north, east in corners:
            mission.append(("WP", mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, north, east, ALT_M))
    mission.append(("LAND", mavutil.mavlink.MAV_CMD_NAV_LAND, 0.0, 0.0, 0.0))

    items = []
    for seq, (_, cmd, north, east, alt) in enumerate(mission):
        lat, lon = offset_latlon(home_lat, home_lon, north, east)
        items.append((seq, cmd, north, east, int(round(lat * 1e7)), int(round(lon * 1e7)), alt))
    return items


def upload_mission(master, items):
    master.mav.mission_clear_all_send(1, 1)
    time.sleep(1)
    master.mav.mission_count_send(1, 1, len(items), mavutil.mavlink.MAV_MISSION_TYPE_MISSION)
    sent = set()
    deadline = now() + 90
    while len(sent) < len(items) and now() < deadline:
        msg = recv(master, ["MISSION_REQUEST_INT", "MISSION_REQUEST", "MISSION_ACK", "STATUSTEXT"], 0.5)
        if not msg:
            continue
        if msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)
            continue
        if msg.get_type() not in {"MISSION_REQUEST_INT", "MISSION_REQUEST"}:
            continue
        seq = int(msg.seq)
        item = items[seq]
        master.mav.mission_item_int_send(
            1,
            1,
            item[0],
            mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
            item[1],
            0,
            1,
            0.0,
            ACCEPT_RADIUS_M,
            0.0,
            0.0,
            item[4],
            item[5],
            item[6],
            mavutil.mavlink.MAV_MISSION_TYPE_MISSION,
        )
        sent.add(seq)
    if len(sent) != len(items):
        raise RuntimeError(f"mission upload incomplete {len(sent)}/{len(items)}")
    print("mission uploaded", len(items))


def mode(master, name):
    mode_id = master.mode_mapping()[name]
    for _ in range(5):
        master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mode_id)
        end = now() + 4
        while now() < end:
            msg = recv(master, ["HEARTBEAT", "STATUSTEXT"], 0.2)
            if msg and msg.get_type() == "HEARTBEAT" and master.flightmode == name:
                print("mode", name)
                return
    raise RuntimeError(f"mode {name} failed")


def arm(master):
    for attempt in range(20):
        master.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)
        end = now() + 5
        while now() < end:
            msg = recv(master, ["HEARTBEAT", "COMMAND_ACK", "STATUSTEXT"], 0.2)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            if msg and msg.get_type() == "HEARTBEAT" and msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                print("armed")
                return
        print("arm retry", attempt + 1)
    raise RuntimeError("arm failed")


def dist_to_segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    vv = vx * vx + vy * vy
    if vv < 1e-9:
        return math.hypot(px - ax, py - ay)
    u = max(0.0, min(1.0, (wx * vx + wy * vy) / vv))
    return math.hypot(px - (ax + u * vx), py - (ay + u * vy))


def evaluate(rows, route):
    segs = list(zip(route, route[1:]))
    dists = []
    for r in rows:
        dists.append(min(dist_to_segment(r["x"], r["y"], a[0], a[1], b[0], b[1]) for a, b in segs))
    return dists


def plot(rows, route, dists):
    xs = [r["x"] for r in rows]
    ys = [r["y"] for r in rows]
    max_i = max(range(len(dists)), key=lambda i: dists[i])
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.plot([p[0] for p in route], [p[1] for p in route], color="#ef4444", lw=2.4, label="Commanded route")
    ax.plot(xs, ys, color="#2563eb", lw=1.2, label="Flight trajectory")
    ax.scatter([xs[0]], [ys[0]], color="#16a34a", s=60, label="Start")
    ax.scatter([xs[-1]], [ys[-1]], color="#dc2626", s=60, label="End")
    ax.scatter([xs[max_i]], [ys[max_i]], color="#f59e0b", s=80, label="Max error")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.3)
    ax.set_xlabel("North / local x [m]")
    ax.set_ylabel("East / local y [m]")
    ax.set_title("Tilt15 Precision AUTO Test")
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(OUT / "trajectory_with_commanded_route.png", dpi=220)
    fig.savefig(OUT / "trajectory_with_commanded_route.svg")
    plt.close(fig)


def main():
    gz = sitl = None
    rows = []
    try:
        gz, sitl = launch_stack()
        master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", source_system=255, source_component=0)
        master.wait_heartbeat(timeout=45)
        set_msg_intervals(master)
        home_lat, home_lon = wait_global(master)
        print("wait position estimate settle")
        settle_end = now() + 35
        while now() < settle_end:
            msg = recv(master, ["STATUSTEXT", "GLOBAL_POSITION_INT", "HEARTBEAT"], 0.2)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
        items = build_mission(home_lat, home_lon)
        upload_mission(master, items)
        mode(master, "AUTO")
        arm(master)
        start = now()
        last_pos = None
        last_att = None
        last_seq = -1
        while now() - start < 650:
            msg = recv(master, ["LOCAL_POSITION_NED", "ATTITUDE", "MISSION_CURRENT", "STATUSTEXT", "HEARTBEAT"], 0.1)
            if not msg:
                continue
            typ = msg.get_type()
            if typ == "LOCAL_POSITION_NED":
                last_pos = msg
            elif typ == "ATTITUDE":
                last_att = msg
            elif typ == "MISSION_CURRENT":
                last_seq = int(msg.seq)
            elif typ == "STATUSTEXT":
                print("TEXT", msg.text)
            elif typ == "HEARTBEAT" and start and not (msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED) and now() - start > 60:
                print("disarmed; mission likely complete")
                break
            if last_pos and last_att:
                rows.append({
                    "time_s": now() - start,
                    "seq": last_seq,
                    "x": last_pos.x,
                    "y": last_pos.y,
                    "z": -last_pos.z,
                    "roll_deg": math.degrees(last_att.roll),
                    "pitch_deg": math.degrees(last_att.pitch),
                    "yaw_deg": math.degrees(last_att.yaw),
                })
        route = [(0, 0), (SIDE_M, 0), (SIDE_M, SIDE_M), (0, SIDE_M), (0, 0)] * LAPS
        # Avoid artificial diagonal between laps by expanding route properly.
        route = [(0, 0)]
        for _ in range(LAPS):
            route.extend([(SIDE_M, 0), (SIDE_M, SIDE_M), (0, SIDE_M), (0, 0)])
        dists = evaluate(rows, route)
        with (OUT / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        with (OUT / "stats.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["metric", "value"])
            writer.writerow(["samples", len(rows)])
            writer.writerow(["duration_s", rows[-1]["time_s"] if rows else 0])
            writer.writerow(["max_route_error_m", max(dists) if dists else 0])
            writer.writerow(["mean_route_error_m", sum(dists) / len(dists) if dists else 0])
            writer.writerow(["max_abs_roll_pitch_deg", max(max(abs(r["roll_deg"]), abs(r["pitch_deg"])) for r in rows)])
            writer.writerow(["final_position_error_to_home_m", math.hypot(rows[-1]["x"], rows[-1]["y"]) if rows else 0])
        plot(rows, route, dists)
        print(OUT)
        print(f"max_error={max(dists):.3f} mean_error={sum(dists)/len(dists):.3f} samples={len(rows)}")
    finally:
        kill_proc(sitl)
        kill_proc(gz)
        cleanup_existing()


if __name__ == "__main__":
    main()

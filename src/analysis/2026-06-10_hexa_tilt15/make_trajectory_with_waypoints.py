from pathlib import Path
from math import cos, radians
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

LOG_PATH = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-28 17-09-39.bin")
OUT_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_trajectory_20260628_170939")
TRAJ_CSV = OUT_DIR / "trajectory_local_xy.csv"

# MAV_CMD ids
NAV_WAYPOINT = 16
NAV_LAND = 21
NAV_TAKEOFF = 22


def read_trajectory():
    with TRAJ_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows


def extract_cmd_waypoints():
    mlog = mavutil.mavlink_connection(str(LOG_PATH), dialect="ardupilotmega", robust_parsing=True)
    cmds = []
    while True:
        msg = mlog.recv_match(type=["CMD"])
        if msg is None:
            break
        d = msg.to_dict()
        cid = int(d.get("CId", d.get("Command", d.get("Id", -1))))
        lat = d.get("Lat", None)
        lng = d.get("Lng", d.get("Lon", None))
        alt = d.get("Alt", None)
        num = d.get("Num", d.get("Seq", len(cmds)))
        if cid in {NAV_WAYPOINT, NAV_LAND, NAV_TAKEOFF} and lat is not None and lng is not None:
            if abs(float(lat)) > 1e-9 and abs(float(lng)) > 1e-9:
                cmds.append({
                    "num": int(num) if isinstance(num, (int, float)) else len(cmds),
                    "cmd": cid,
                    "lat": float(lat),
                    "lon": float(lng),
                    "alt": float(alt) if alt is not None else None,
                })
    # Some CMD messages are repeated while the vehicle reaches each command
    # or after a mission upload/download. Keep first occurrence per mission
    # item number, then use only the first block up to LAND.
    unique = {}
    for c in cmds:
        unique.setdefault(c["num"], c)
    ordered = [unique[k] for k in sorted(unique)]
    first_block = []
    for c in ordered:
        # Ignore HOME-like entries that are recorded as NAV_WAYPOINT with
        # the absolute home altitude instead of the commanded mission altitude.
        if c["cmd"] == NAV_WAYPOINT and c["alt"] is not None and c["alt"] > 100:
            continue
        first_block.append(c)
        if c["cmd"] == NAV_LAND:
            break
    return first_block


def main():
    rows = read_trajectory()
    north = [float(r["north_m"]) for r in rows]
    east = [float(r["east_m"]) for r in rows]
    lat0 = float(rows[0]["lat_deg"])
    lon0 = float(rows[0]["lon_deg"])
    meters_per_deg_lat = 111_320.0
    meters_per_deg_lon = 111_320.0 * cos(radians(lat0))

    cmds = extract_cmd_waypoints()
    wp_rows = []
    for c in cmds:
        c["north_m"] = (c["lat"] - lat0) * meters_per_deg_lat
        c["east_m"] = (c["lon"] - lon0) * meters_per_deg_lon
        wp_rows.append(c)

    wp_csv = OUT_DIR / "mission_waypoints_local_xy.csv"
    with wp_csv.open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["num", "cmd", "lat", "lon", "alt", "north_m", "east_m"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(wp_rows)

    x = north
    y = east
    xpad = max(0.8, (max(x) - min(x)) * 0.08)
    ypad = max(0.8, (max(y) - min(y)) * 0.08)
    xlim = (min(x) - xpad, max(x) + xpad)
    ylim = (min(y) - ypad, max(y) + ypad)

    fig, ax = plt.subplots(figsize=(8, 8))
    if wp_rows:
        wx = [r["north_m"] for r in wp_rows]
        wy = [r["east_m"] for r in wp_rows]
        ax.plot(wx, wy, color="#ef4444", linewidth=2.4, alpha=0.95, label="Commanded waypoint route", zorder=2)
        ax.scatter(wx, wy, c="#ef4444", s=36, zorder=3)

    ax.plot(x, y, color="#2563eb", linewidth=1.25, alpha=0.90, label="Flight trajectory", zorder=4)
    ax.scatter([x[0]], [y[0]], c="#16a34a", s=65, label="Start", zorder=5)
    ax.scatter([x[-1]], [y[-1]], c="#dc2626", s=65, label="End", zorder=5)
    ax.set_title("Flight Trajectory and Commanded Waypoint Route")
    ax.set_xlabel("North / local x [m]")
    ax.set_ylabel("East / local y [m]")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.28)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "trajectory_with_waypoint_route.svg")
    fig.savefig(OUT_DIR / "trajectory_with_waypoint_route.png", dpi=220)
    plt.close(fig)

    print(f"waypoints={len(wp_rows)}")
    print(OUT_DIR / "trajectory_with_waypoint_route.png")
    print(wp_csv)


if __name__ == "__main__":
    main()

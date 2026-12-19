from pathlib import Path
from math import cos, radians
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

LOG_DIR = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1")
NORMAL_LOG = LOG_DIR / "2026-06-29 14-47-32.bin"
TILT_LOG = LOG_DIR / "2026-06-29 14-12-09.bin"
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_20260629_wp6_9_overlay")
OUT.mkdir(parents=True, exist_ok=True)


def local_xy(lat0, lon0, lat, lon):
    x = (lat - lat0) * 111_320.0
    y = (lon - lon0) * 111_320.0 * cos(radians(lat0))
    return x, y


def read_log(log_path):
    mlog = mavutil.mavlink_connection(str(log_path), dialect="ardupilotmega", robust_parsing=True)
    t0 = None
    events = []
    positions = []
    cmds = []

    while True:
        msg = mlog.recv_match()
        if msg is None:
            break
        d = msg.to_dict()
        if t0 is None and d.get("TimeUS") is not None:
            t0 = float(d["TimeUS"])
        if t0 is None or d.get("TimeUS") is None:
            continue
        t = (float(d["TimeUS"]) - t0) * 1e-6
        typ = msg.get_type()
        if typ == "MSG":
            text = d.get("Message", "")
            if "Mission:" in text:
                events.append((t, text))
        elif typ == "POS":
            lat = d.get("Lat")
            lon = d.get("Lng")
            if lat is not None and lon is not None and abs(lat) > 1e-9 and abs(lon) > 1e-9:
                positions.append((t, float(lat), float(lon), d.get("Alt"), d.get("RelHomeAlt")))
        elif typ == "CMD":
            cid = int(d.get("CId", d.get("Command", d.get("Id", -1))))
            lat = d.get("Lat")
            lon = d.get("Lng", d.get("Lon"))
            alt = d.get("Alt")
            if cid in (16, 21, 22, 178) and lat is not None and lon is not None:
                cmds.append((cid, float(lat), float(lon), float(alt) if alt is not None else None))

    # Use the last completed mission: the last Land event with a prior WP2.
    wp2_times = [t for t, text in events if "Mission: 2 WP" in text]
    land_times = [t for t, text in events if "Land" in text]
    takeoff_times = [t for t, text in events if "Mission: 1 Takeoff" in text]
    if not wp2_times or not land_times:
        raise RuntimeError(f"Mission WP/LAND events not found in {log_path}")

    completed = []
    for wp_t in wp2_times:
        land_after = next((lt for lt in land_times if lt > wp_t), None)
        if land_after is not None:
            takeoff_before = [tt for tt in takeoff_times if tt <= wp_t]
            start_t = takeoff_before[-1] if takeoff_before else wp_t
            completed.append((start_t, wp_t, land_after))
    if not completed:
        raise RuntimeError(f"No completed mission found in {log_path}")
    start_t, wp_start_t, land_t = completed[-1]

    segment_positions = [p for p in positions if start_t <= p[0] <= land_t]

    route_cmds = []
    for cid, lat, lon, alt in cmds:
        # Keep WP commands with real coordinates. Ignore DO_CHANGE_SPEED.
        if cid == 16 and alt is not None and 0.5 <= alt <= 30 and abs(lat) > 1e-9 and abs(lon) > 1e-9:
            route_cmds.append((cid, lat, lon, alt))
        elif cid == 21 and route_cmds and abs(lat) > 1e-9 and abs(lon) > 1e-9:
            route_cmds.append((cid, lat, lon, alt))
            break

    return {
        "log": str(log_path),
        "start_t": start_t,
        "wp_start_t": wp_start_t,
        "land_t": land_t,
        "positions": segment_positions,
        "route_cmds": route_cmds,
    }


normal = read_log(NORMAL_LOG)
tilt = read_log(TILT_LOG)
route_cmds = tilt["route_cmds"] or normal["route_cmds"]
if not route_cmds:
    raise RuntimeError("No mission route commands found")

# Use the lower-left route corner as plotting origin, matching previous figures.
route_raw = [(lat, lon) for cid, lat, lon, alt in route_cmds if cid == 16]
lat_ref = route_raw[0][0]
lon_ref = route_raw[0][1]
route_local_raw = [local_xy(lat_ref, lon_ref, lat, lon) for lat, lon in route_raw]
min_x = min(x for x, y in route_local_raw)
min_y = min(y for x, y in route_local_raw)


def convert_positions(data):
    rows = []
    for t, lat, lon, alt, rel in data["positions"]:
        x, y = local_xy(lat_ref, lon_ref, lat, lon)
        rows.append({
            "time_s_from_log": t,
            "time_s_from_mission_start": t - data["start_t"],
            "plot_x_m": x - min_x,
            "plot_y_m": y - min_y,
            "lat": lat,
            "lon": lon,
            "alt": alt,
            "rel_alt": rel,
        })
    return rows


def convert_route():
    rows = []
    for cid, lat, lon, alt in route_cmds:
        if cid not in (16, 21):
            continue
        x, y = local_xy(lat_ref, lon_ref, lat, lon)
        rows.append({
            "cmd": cid,
            "plot_x_m": x - min_x,
            "plot_y_m": y - min_y,
            "lat": lat,
            "lon": lon,
            "alt": alt,
        })
    return rows


normal_rows = convert_positions(normal)
tilt_rows = convert_positions(tilt)
route_rows = convert_route()

for name, rows in [
    ("normal_20260629_144732_trajectory.csv", normal_rows),
    ("tilt_20260629_141209_trajectory.csv", tilt_rows),
    ("waypoint_route_20260629_overlay.csv", route_rows),
]:
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

plt.rcParams.update({
    "font.size": 13,
    "axes.labelsize": 16,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
})

fig, ax = plt.subplots(figsize=(7.8, 7.8))
ax.plot([r["plot_x_m"] for r in route_rows], [r["plot_y_m"] for r in route_rows],
        color="#111827", lw=3.2, label="Waypoint route", zorder=2)
ax.plot([r["plot_x_m"] for r in normal_rows], [r["plot_y_m"] for r in normal_rows],
        color="#dc2626", lw=1.7, label="Normal Hexa", zorder=3)
ax.plot([r["plot_x_m"] for r in tilt_rows], [r["plot_y_m"] for r in tilt_rows],
        color="#2563eb", lw=1.7, label="Omni / 15 deg Tilt Hexa", zorder=4)

for rows, color, prefix in [
    (normal_rows, "#dc2626", "Normal"),
    (tilt_rows, "#2563eb", "Tilt"),
]:
    ax.scatter([rows[0]["plot_x_m"]], [rows[0]["plot_y_m"]],
               s=105, marker="o", facecolor="white", edgecolor=color, linewidth=3.0,
               label=f"{prefix} start", zorder=6)
    ax.scatter([rows[-1]["plot_x_m"]], [rows[-1]["plot_y_m"]],
               s=115, marker="s", facecolor=color, edgecolor="white", linewidth=1.8,
               label=f"{prefix} end", zorder=6)

ax.set_xlabel("local x [m]")
ax.set_ylabel("local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)
ax.legend(loc="center", bbox_to_anchor=(0.58, 0.50), framealpha=0.88,
          borderpad=0.45, labelspacing=0.38, handlelength=2.3)

fig.text(0.5, 0.035, "Waypoint Trajectory Comparison", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.985, bottom=0.16)
fig.savefig(OUT / "normal_tilt_20260629_trajectory_overlay.png", dpi=240)
fig.savefig(OUT / "normal_tilt_20260629_trajectory_overlay.svg")
plt.close(fig)

with (OUT / "normal_tilt_20260629_trajectory_overlay_summary.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "log", "mission_start_s", "wp_start_s", "land_start_s", "duration_s", "samples"])
    for name, data, rows in [("normal_hexa", normal, normal_rows), ("tilt15_omni", tilt, tilt_rows)]:
        writer.writerow([name, data["log"], data["start_t"], data["wp_start_t"], data["land_t"], data["land_t"] - data["start_t"], len(rows)])

print(OUT / "normal_tilt_20260629_trajectory_overlay.png")
print("normal", f"{normal['start_t']:.3f}", f"{normal['wp_start_t']:.3f}", f"{normal['land_t']:.3f}", len(normal_rows))
print("tilt", f"{tilt['start_t']:.3f}", f"{tilt['wp_start_t']:.3f}", f"{tilt['land_t']:.3f}", len(tilt_rows))

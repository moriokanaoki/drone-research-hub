from pathlib import Path
from math import cos, radians
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

NORMAL_LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-28 17-09-39.bin")
TILT_LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-29 07-27-40.bin")
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/normal_tilt_overlay_3lap")
OUT.mkdir(parents=True, exist_ok=True)


def local(lat0, lon0, lat, lon):
    return (lat - lat0) * 111_320.0, (lon - lon0) * 111_320.0 * cos(radians(lat0))


def read_log(log_path, mission_index=-1):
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
            if "Mission: 1 Takeoff" in text or "Mission: 2 WP" in text or "Mission: 13 Land" in text:
                events.append((t, text))
        elif typ == "POS":
            lat, lon = d.get("Lat"), d.get("Lng")
            if lat is not None and lon is not None and abs(lat) > 1e-9 and abs(lon) > 1e-9:
                positions.append((t, float(lat), float(lon), d.get("Alt"), d.get("RelHomeAlt")))
        elif typ == "CMD":
            cid = int(d.get("CId", d.get("Command", d.get("Id", -1))))
            lat = d.get("Lat")
            lon = d.get("Lng", d.get("Lon"))
            alt = d.get("Alt")
            if cid in (16, 21, 22) and lat is not None and lon is not None:
                cmds.append((cid, float(lat), float(lon), float(alt) if alt is not None else None))

    wp_starts = [t for t, text in events if "Mission: 2 WP" in text]
    land_starts = [t for t, text in events if "Mission: 13 Land" in text]
    takeoff_starts = [t for t, text in events if "Mission: 1 Takeoff" in text]
    if not wp_starts or not land_starts:
        raise RuntimeError(f"Mission WP/LAND events not found in {log_path}")

    wp_start = wp_starts[mission_index]
    start_candidates = [t for t in takeoff_starts if t <= wp_start]
    start_t = start_candidates[-1] if start_candidates else wp_start
    end_t = next((t for t in land_starts if t > wp_start), land_starts[-1])
    segment = [p for p in positions if start_t <= p[0] <= end_t]

    route_cmds = []
    for cid, lat, lon, alt in cmds:
        if cid == 16 and alt is not None and 0.5 <= alt <= 20 and abs(lat) > 1e-9 and abs(lon) > 1e-9:
            route_cmds.append((cid, lat, lon, alt))
        elif cid == 21 and abs(lat) > 1e-9 and abs(lon) > 1e-9 and route_cmds:
            route_cmds.append((cid, lat, lon, alt))
            break

    return {
        "log": str(log_path),
        "start_t": start_t,
        "wp_start": wp_start,
        "end_t": end_t,
        "positions": segment,
        "route_cmds": route_cmds,
        "events": events,
    }


normal = read_log(NORMAL_LOG, mission_index=0)
tilt = read_log(TILT_LOG)
route_cmds = tilt["route_cmds"] or normal["route_cmds"]

# Use the lower-left commanded waypoint corner as display origin.
route_raw = [(lat, lon) for cid, lat, lon, alt in route_cmds]
lat_ref = route_raw[0][0]
lon_ref = route_raw[0][1]
route_local_raw = [local(lat_ref, lon_ref, lat, lon) for lat, lon in route_raw]
min_x = min(x for x, y in route_local_raw)
min_y = min(y for x, y in route_local_raw)


def convert_positions(data):
    rows = []
    for t, lat, lon, alt, rel in data["positions"]:
        x, y = local(lat_ref, lon_ref, lat, lon)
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
        x, y = local(lat_ref, lon_ref, lat, lon)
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
    ("normal_with_start_trajectory.csv", normal_rows),
    ("tilt_with_start_trajectory.csv", tilt_rows),
    ("waypoint_route_single.csv", route_rows),
]:
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

fig, ax = plt.subplots(figsize=(8, 8))
ax.plot([r["plot_x_m"] for r in route_rows], [r["plot_y_m"] for r in route_rows],
        color="#111827", lw=2.6, label="Waypoint route", zorder=2)

ax.plot([r["plot_x_m"] for r in normal_rows], [r["plot_y_m"] for r in normal_rows],
        color="#dc2626", lw=1.25, label="Normal Hexa", zorder=3)
ax.plot([r["plot_x_m"] for r in tilt_rows], [r["plot_y_m"] for r in tilt_rows],
        color="#2563eb", lw=1.25, label="15 deg Tilt Hexa", zorder=4)

for rows, color, prefix in [
    (normal_rows, "#dc2626", "Normal"),
    (tilt_rows, "#2563eb", "Tilt"),
]:
    ax.scatter([rows[0]["plot_x_m"]], [rows[0]["plot_y_m"]],
               s=70, marker="o", facecolor="white", edgecolor=color, linewidth=2.2,
               label=f"{prefix} start", zorder=6)
    ax.scatter([rows[-1]["plot_x_m"]], [rows[-1]["plot_y_m"]],
               s=78, marker="s", facecolor=color, edgecolor="white", linewidth=1.4,
               label=f"{prefix} end", zorder=6)

ax.set_title("Waypoint Trajectory Comparison")
ax.set_xlabel("local x [m]")
ax.set_ylabel("local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)
ax.legend(loc="best", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "normal_tilt_overlay_with_start_markers.png", dpi=220)
fig.savefig(OUT / "normal_tilt_overlay_with_start_markers.svg")
plt.close(fig)

with (OUT / "normal_tilt_overlay_with_start_markers_summary.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "mission_start_s", "wp_start_s", "land_start_s", "duration_s", "samples"])
    for name, data, rows in [("normal_hexa", normal, normal_rows), ("tilt15_hexa", tilt, tilt_rows)]:
        writer.writerow([name, data["start_t"], data["wp_start"], data["end_t"], data["end_t"] - data["start_t"], len(rows)])

print(OUT / "normal_tilt_overlay_with_start_markers.png")

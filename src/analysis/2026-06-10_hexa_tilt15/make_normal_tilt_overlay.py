from pathlib import Path
from math import cos, radians, hypot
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


def dist_to_segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    vv = vx * vx + vy * vy
    if vv < 1e-12:
        return hypot(px - ax, py - ay)
    u = max(0, min(1, (wx * vx + wy * vy) / vv))
    return hypot(px - (ax + u * vx), py - (ay + u * vy))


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
        if t0 is None:
            continue
        raw_t = d.get("TimeUS")
        if raw_t is None:
            continue
        t = (float(raw_t) - t0) * 1e-6
        typ = msg.get_type()
        if typ == "MSG":
            text = d.get("Message", "")
            if "Mission: 2 WP" in text or "Mission: 13 Land" in text:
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
    if wp_starts and land_starts:
        start_t = wp_starts[-1]
        end_t = next((t for t in land_starts if t > start_t), land_starts[-1])
    else:
        # Fall back to full log if mission text is not present.
        start_t = positions[0][0]
        end_t = positions[-1][0]

    segment = [p for p in positions if start_t <= p[0] <= end_t]
    if not segment:
        raise RuntimeError(f"No selected POS samples in {log_path}")

    route_cmds = []
    for cid, lat, lon, alt in cmds:
        if cid == 16 and alt is not None and 0.5 <= alt <= 20 and abs(lat) > 1e-9 and abs(lon) > 1e-9:
            route_cmds.append((cid, lat, lon, alt))
        elif cid == 21 and abs(lat) > 1e-9 and abs(lon) > 1e-9 and route_cmds:
            route_cmds.append((cid, lat, lon, alt))
            break

    # Use first mission waypoint as common local origin when available.
    if route_cmds:
        lat0, lon0 = route_cmds[0][1], route_cmds[0][2]
    else:
        lat0, lon0 = segment[0][1], segment[0][2]

    traj = []
    for t, lat, lon, alt, rel in segment:
        n, e = local(lat0, lon0, lat, lon)
        traj.append({
            "time_s_from_log": t,
            "time_s_from_segment_start": t - start_t,
            "north_m": n,
            "east_m": e,
            "lat": lat,
            "lon": lon,
            "alt": alt,
            "rel_alt": rel,
        })

    route = []
    for cid, lat, lon, alt in route_cmds:
        n, e = local(lat0, lon0, lat, lon)
        route.append({"cmd": cid, "north_m": n, "east_m": e, "lat": lat, "lon": lon, "alt": alt})

    return {
        "log": str(log_path),
        "start_t": start_t,
        "end_t": end_t,
        "traj": traj,
        "route": route,
        "wp_start_count": len(wp_starts),
        "land_start_count": len(land_starts),
    }


def route_error(traj, route):
    if len(route) < 2:
        return [0.0] * len(traj)
    segs = list(zip(route, route[1:]))
    out = []
    for p in traj:
        out.append(min(
            dist_to_segment(p["north_m"], p["east_m"], a["north_m"], a["east_m"], b["north_m"], b["east_m"])
            for a, b in segs
        ))
    return out


normal = read_log(NORMAL_LOG)
tilt = read_log(TILT_LOG)
route = tilt["route"] or normal["route"]

for name, data in [("normal", normal), ("tilt", tilt)]:
    with (OUT / f"{name}_selected_trajectory.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(data["traj"][0].keys()))
        writer.writeheader()
        writer.writerows(data["traj"])

if route:
    with (OUT / "commanded_waypoint_route.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(route[0].keys()))
        writer.writeheader()
        writer.writerows(route)

normal_err = route_error(normal["traj"], normal["route"] or route)
tilt_err = route_error(tilt["traj"], tilt["route"] or route)

fig, ax = plt.subplots(figsize=(8, 8))
if route:
    ax.plot([p["north_m"] for p in route], [p["east_m"] for p in route],
            color="#111827", lw=2.5, label="Waypoint route", zorder=2)
ax.plot([p["north_m"] for p in normal["traj"]], [p["east_m"] for p in normal["traj"]],
        color="#dc2626", lw=1.3, label="Normal Hexa", zorder=3)
ax.plot([p["north_m"] for p in tilt["traj"]], [p["east_m"] for p in tilt["traj"]],
        color="#2563eb", lw=1.3, label="15 deg Tilt Hexa", zorder=4)
ax.set_title("Waypoint Trajectory Comparison")
ax.set_xlabel("North / local x [m]")
ax.set_ylabel("East / local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)
ax.legend(loc="best")
fig.tight_layout()
fig.savefig(OUT / "normal_tilt_waypoint_overlay.png", dpi=220)
fig.savefig(OUT / "normal_tilt_waypoint_overlay.svg")
plt.close(fig)

with (OUT / "overlay_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "wp_start_count", "land_start_count", "duration_s", "samples", "max_route_error_m", "mean_route_error_m"])
    for name, data, err in [("normal_hexa", normal, normal_err), ("tilt15_hexa", tilt, tilt_err)]:
        writer.writerow([
            name,
            data["wp_start_count"],
            data["land_start_count"],
            data["end_t"] - data["start_t"],
            len(data["traj"]),
            max(err) if err else 0,
            sum(err) / len(err) if err else 0,
        ])

print(OUT)
print("normal", normal["wp_start_count"], normal["land_start_count"], f"{normal['end_t']-normal['start_t']:.3f}s", len(normal["traj"]))
print("tilt", tilt["wp_start_count"], tilt["land_start_count"], f"{tilt['end_t']-tilt['start_t']:.3f}s", len(tilt["traj"]))
print("normal_err", max(normal_err), sum(normal_err) / len(normal_err))
print("tilt_err", max(tilt_err), sum(tilt_err) / len(tilt_err))

from pathlib import Path
import sys
from math import cos, radians, hypot
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil


if len(sys.argv) < 3:
    raise SystemExit("usage: make_last_wp_laps_trajectory_arg.py LOG.bin OUT_DIR")

LOG = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

WP_START_TEXT = "Mission: 2 WP"
LAND_TEXT = "Mission: 13 Land"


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


mlog = mavutil.mavlink_connection(str(LOG), dialect="ardupilotmega", robust_parsing=True)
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
    typ = msg.get_type()
    raw_t = d.get("TimeUS")
    if raw_t is None:
        continue
    t = (float(raw_t) - t0) * 1e-6
    if typ == "MSG":
        text = d.get("Message", "")
        if WP_START_TEXT in text or LAND_TEXT in text or "Mission:" in text or "Reached command" in text:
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

wp_starts = [t for t, text in events if WP_START_TEXT in text]
land_starts = [t for t, text in events if LAND_TEXT in text]
if not wp_starts or not land_starts:
    raise RuntimeError("Could not find WP/LAND mission events")

start_t = wp_starts[-1]
end_t = next((t for t in land_starts if t > start_t), land_starts[-1])
segment = [p for p in positions if start_t <= p[0] <= end_t]
if not segment:
    raise RuntimeError("No POS samples in selected WP segment")

lat0, lon0 = segment[0][1], segment[0][2]
rows = []
for t, lat, lon, alt, rel in segment:
    n, e = local(lat0, lon0, lat, lon)
    rows.append({
        "time_s_from_log": t,
        "time_s_from_segment_start": t - start_t,
        "lat": lat,
        "lon": lon,
        "north_m": n,
        "east_m": e,
        "alt": alt,
        "rel_alt": rel,
    })

route_cmds = []
for cid, lat, lon, alt in cmds:
    if cid == 16 and alt is not None and 0.5 <= alt <= 20 and abs(lat) > 1e-9 and abs(lon) > 1e-9:
        route_cmds.append((cid, lat, lon, alt))
    elif cid == 21 and abs(lat) > 1e-9 and abs(lon) > 1e-9 and route_cmds:
        route_cmds.append((cid, lat, lon, alt))
        break

route = []
for cid, lat, lon, alt in route_cmds:
    n, e = local(lat0, lon0, lat, lon)
    route.append({"cmd": cid, "lat": lat, "lon": lon, "alt": alt, "north_m": n, "east_m": e})

with (OUT / "selected_wp_laps_trajectory.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

if route:
    with (OUT / "selected_wp_laps_waypoints.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(route[0].keys()))
        writer.writeheader()
        writer.writerows(route)

xs = [r["north_m"] for r in rows]
ys = [r["east_m"] for r in rows]
dists = []
if len(route) >= 2:
    segs = list(zip(route, route[1:]))
    for r in rows:
        dists.append(min(dist_to_segment(r["north_m"], r["east_m"], a["north_m"], a["east_m"], b["north_m"], b["east_m"]) for a, b in segs))
else:
    dists = [0.0] * len(rows)
max_i = max(range(len(dists)), key=lambda i: dists[i])

fig, ax = plt.subplots(figsize=(8, 8))
if route:
    ax.plot([r["north_m"] for r in route], [r["east_m"] for r in route],
            color="#ef4444", lw=2.4, label="Commanded waypoint route", zorder=2)
ax.plot(xs, ys, color="#2563eb", lw=1.3, label="Flight trajectory", zorder=3)
ax.scatter([xs[0]], [ys[0]], color="#16a34a", s=65, label="WP segment start", zorder=4)
ax.scatter([xs[-1]], [ys[-1]], color="#dc2626", s=65, label="WP segment end", zorder=4)
ax.scatter([xs[max_i]], [ys[max_i]], color="#f59e0b", s=80, label="Max route error", zorder=5)
ax.set_title("Selected 3-lap Waypoint Trajectory")
ax.set_xlabel("North / local x [m]")
ax.set_ylabel("East / local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)
ax.legend(loc="best")
fig.tight_layout()
fig.savefig(OUT / "selected_wp_laps_trajectory_with_route.png", dpi=220)
fig.savefig(OUT / "selected_wp_laps_trajectory_with_route.svg")
plt.close(fig)

with (OUT / "mission_events.txt").open("w", encoding="utf-8") as f:
    for t, text in events:
        f.write(f"{t:10.3f} {text}\n")

with (OUT / "selected_wp_laps_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["metric", "value"])
    writer.writerow(["log_file", str(LOG)])
    writer.writerow(["wp_start_count", len(wp_starts)])
    writer.writerow(["land_start_count", len(land_starts)])
    writer.writerow(["wp_segment_start_s", start_t])
    writer.writerow(["wp_segment_end_s", end_t])
    writer.writerow(["duration_s", end_t - start_t])
    writer.writerow(["samples", len(rows)])
    writer.writerow(["route_points", len(route)])
    writer.writerow(["max_route_error_m", dists[max_i]])
    writer.writerow(["mean_route_error_m", sum(dists) / len(dists)])
    writer.writerow(["start_end_distance_m", hypot(xs[-1] - xs[0], ys[-1] - ys[0])])

print(OUT)
print(f"wp_start_count={len(wp_starts)} land_start_count={len(land_starts)}")
print(f"segment={start_t:.3f}-{end_t:.3f}s duration={end_t-start_t:.3f}s samples={len(rows)}")
print(f"max_error={dists[max_i]:.3f} mean_error={sum(dists)/len(dists):.3f}")

from pathlib import Path
from math import cos, radians, hypot
from collections import Counter
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

NAV_WAYPOINT = 16
NAV_LAND = 21
NAV_TAKEOFF = 22


def time_value(d):
    return d.get("TimeUS") or d.get("TimeMS") or d.get("time_boot_ms") or d.get("_timestamp")


def normalize_times(vals):
    numeric = [v for v in vals if isinstance(v, (int, float))]
    if not numeric:
        return list(range(len(vals)))
    t0 = numeric[0]
    # DataFlash TimeUS is microseconds. This parser primarily targets BIN logs.
    return [((v - t0) * 1e-6 if isinstance(v, (int, float)) else i) for i, v in enumerate(vals)]


def read_log(path):
    mlog = mavutil.mavlink_connection(str(path), dialect="ardupilotmega", robust_parsing=True)
    counts = Counter()
    pos = []
    att = []
    cmds = []
    modes = []
    while True:
        msg = mlog.recv_match()
        if msg is None:
            break
        typ = msg.get_type()
        counts[typ] += 1
        d = msg.to_dict()
        t = time_value(d)
        if typ == "POS":
            lat, lon = d.get("Lat"), d.get("Lng")
            if lat is not None and lon is not None and abs(float(lat)) > 1e-9 and abs(float(lon)) > 1e-9:
                pos.append((t, float(lat), float(lon), d.get("Alt"), d.get("RelHomeAlt")))
        elif typ == "GPS" and not pos:
            lat, lon = d.get("Lat"), d.get("Lng")
            if lat is not None and lon is not None and abs(float(lat)) > 1e-9 and abs(float(lon)) > 1e-9:
                pos.append((t, float(lat), float(lon), d.get("Alt"), None))
        elif typ == "ATT":
            if d.get("Roll") is not None and d.get("Pitch") is not None:
                att.append((t, float(d["Roll"]), float(d["Pitch"]), float(d.get("Yaw", 0.0))))
        elif typ == "CMD":
            cid = int(d.get("CId", d.get("Command", d.get("Id", -1))))
            lat = d.get("Lat")
            lon = d.get("Lng", d.get("Lon"))
            alt = d.get("Alt")
            num = d.get("Num", d.get("Seq", len(cmds)))
            if cid in {NAV_WAYPOINT, NAV_LAND, NAV_TAKEOFF} and lat is not None and lon is not None:
                if abs(float(lat)) > 1e-9 and abs(float(lon)) > 1e-9:
                    cmds.append({
                        "num": int(num) if isinstance(num, (int, float)) else len(cmds),
                        "cmd": cid,
                        "lat": float(lat),
                        "lon": float(lon),
                        "alt": float(alt) if alt is not None else None,
                    })
        elif typ == "MODE":
            modes.append(d)
    return counts, pos, att, cmds, modes


def mission_block(cmds):
    unique = {}
    for c in cmds:
        unique.setdefault(c["num"], c)
    ordered = [unique[k] for k in sorted(unique)]
    block = []
    for c in ordered:
        if c["cmd"] == NAV_WAYPOINT and c["alt"] is not None and c["alt"] > 100:
            continue
        block.append(c)
        if c["cmd"] == NAV_LAND:
            break
    return block


def localize(lat0, lon0, lat, lon):
    return (
        (lat - lat0) * 111_320.0,
        (lon - lon0) * 111_320.0 * cos(radians(lat0)),
    )


def dist_to_segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    vv = vx * vx + vy * vy
    if vv <= 1e-12:
        return hypot(px - ax, py - ay)
    u = max(0.0, min(1.0, (wx * vx + wy * vy) / vv))
    cx, cy = ax + u * vx, ay + u * vy
    return hypot(px - cx, py - cy)


def main():
    if len(sys.argv) < 2:
        print("usage: analyze_binlog_route_error.py LOG.bin [out_dir]")
        sys.exit(2)
    log = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("binlog_route_analysis") / log.stem.replace(" ", "_")
    out.mkdir(parents=True, exist_ok=True)

    counts, pos, att, cmds, modes = read_log(log)
    if not pos:
        raise RuntimeError("No POS/GPS data found")

    times = normalize_times([p[0] for p in pos])
    lat0, lon0 = pos[0][1], pos[0][2]
    rows = []
    for ti, p in zip(times, pos):
        n, e = localize(lat0, lon0, p[1], p[2])
        rows.append({"time_s": ti, "lat": p[1], "lon": p[2], "north_m": n, "east_m": e,
                     "alt": p[3], "rel_alt": p[4]})

    block = mission_block(cmds)
    wps = []
    for c in block:
        n, e = localize(lat0, lon0, c["lat"], c["lon"])
        c = dict(c)
        c["north_m"] = n
        c["east_m"] = e
        wps.append(c)

    with (out / "trajectory_local_xy.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    with (out / "mission_waypoints_local_xy.csv").open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["num", "cmd", "lat", "lon", "alt", "north_m", "east_m"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(wps)

    xs = [r["north_m"] for r in rows]
    ys = [r["east_m"] for r in rows]
    dists = []
    if len(wps) >= 2:
        segs = list(zip(wps, wps[1:]))
        for r in rows:
            dists.append(min(dist_to_segment(r["north_m"], r["east_m"],
                                             a["north_m"], a["east_m"],
                                             b["north_m"], b["east_m"]) for a, b in segs))
    else:
        dists = [0.0] * len(rows)

    max_idx = max(range(len(dists)), key=lambda i: dists[i])
    path_len = sum(hypot(xs[i] - xs[i-1], ys[i] - ys[i-1]) for i in range(1, len(xs)))
    start_end = hypot(xs[-1] - xs[0], ys[-1] - ys[0])
    max_att = None
    if att:
        max_att = max(max(abs(a[1]), abs(a[2])) for a in att)

    with (out / "route_error_stats.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerow(["log_file", str(log)])
        writer.writerow(["samples", len(rows)])
        writer.writerow(["duration_s", rows[-1]["time_s"]])
        writer.writerow(["waypoint_count_used", len(wps)])
        writer.writerow(["north_min_m", min(xs)])
        writer.writerow(["north_max_m", max(xs)])
        writer.writerow(["east_min_m", min(ys)])
        writer.writerow(["east_max_m", max(ys)])
        writer.writerow(["path_length_m", path_len])
        writer.writerow(["start_end_error_m", start_end])
        writer.writerow(["max_distance_to_commanded_route_m", dists[max_idx]])
        writer.writerow(["max_route_error_time_s", rows[max_idx]["time_s"]])
        writer.writerow(["mean_distance_to_commanded_route_m", sum(dists) / len(dists)])
        if max_att is not None:
            writer.writerow(["max_abs_roll_or_pitch_deg", max_att])

    xpad = max(1.0, (max(xs) - min(xs)) * 0.08)
    ypad = max(1.0, (max(ys) - min(ys)) * 0.08)
    fig, ax = plt.subplots(figsize=(8, 8))
    if wps:
        wx = [w["north_m"] for w in wps]
        wy = [w["east_m"] for w in wps]
        ax.plot(wx, wy, color="#ef4444", linewidth=2.5, label="Commanded waypoint route", zorder=2)
        ax.scatter(wx, wy, color="#ef4444", s=36, zorder=3)
    ax.plot(xs, ys, color="#2563eb", linewidth=1.15, label="Flight trajectory", zorder=4)
    ax.scatter([xs[0]], [ys[0]], color="#16a34a", s=65, label="Start", zorder=5)
    ax.scatter([xs[-1]], [ys[-1]], color="#dc2626", s=65, label="End", zorder=5)
    ax.scatter([xs[max_idx]], [ys[max_idx]], color="#f59e0b", s=85, label="Max route error", zorder=6)
    ax.set_title("Trajectory Overshoot Check")
    ax.set_xlabel("North / local x [m]")
    ax.set_ylabel("East / local y [m]")
    ax.set_xlim(min(xs) - xpad, max(xs) + xpad)
    ax.set_ylim(min(ys) - ypad, max(ys) + ypad)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.28)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(out / "trajectory_with_commanded_route.png", dpi=220)
    fig.savefig(out / "trajectory_with_commanded_route.svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot([r["time_s"] for r in rows], dists, color="#7c3aed", linewidth=1.2)
    ax.set_title("Distance from Commanded Route")
    ax.set_xlabel("time [s]")
    ax.set_ylabel("distance [m]")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "route_error_time_history.png", dpi=220)
    fig.savefig(out / "route_error_time_history.svg")
    plt.close(fig)

    print(out)
    print(f"samples={len(rows)} duration={rows[-1]['time_s']:.2f}s wps={len(wps)}")
    print(f"max_route_error={dists[max_idx]:.3f}m at {rows[max_idx]['time_s']:.2f}s")
    print(f"path_length={path_len:.3f}m start_end={start_end:.3f}m")
    if max_att is not None:
        print(f"max_abs_roll_or_pitch={max_att:.3f}deg")


if __name__ == "__main__":
    main()

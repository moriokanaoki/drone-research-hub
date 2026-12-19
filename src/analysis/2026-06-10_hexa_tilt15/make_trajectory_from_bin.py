from pathlib import Path
from math import cos, radians
from collections import Counter
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil


LOG_PATH = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-28 17-09-39.bin")
OUT_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_trajectory_20260628_170939")


def read_messages(path: Path):
    mlog = mavutil.mavlink_connection(str(path), dialect="ardupilotmega", robust_parsing=True)
    counts = Counter()
    samples = {}
    pos = []
    attitudes = []
    modes = []
    while True:
        msg = mlog.recv_match()
        if msg is None:
            break
        typ = msg.get_type()
        counts[typ] += 1
        if typ not in samples:
            samples[typ] = msg.to_dict()

        d = msg.to_dict()
        t = (
            d.get("TimeUS", None)
            or d.get("TimeMS", None)
            or d.get("time_boot_ms", None)
            or d.get("_timestamp", None)
        )

        if typ == "POS":
            lat = d.get("Lat")
            lng = d.get("Lng")
            alt = d.get("Alt")
            relalt = d.get("RelHomeAlt", None)
            if lat is not None and lng is not None and abs(lat) > 1e-9 and abs(lng) > 1e-9:
                pos.append((t, lat, lng, alt, relalt, typ))
        elif typ == "GPS":
            lat = d.get("Lat")
            lng = d.get("Lng")
            alt = d.get("Alt")
            if lat is not None and lng is not None and abs(lat) > 1e-9 and abs(lng) > 1e-9:
                pos.append((t, lat, lng, alt, None, typ))
        elif typ == "GPS2":
            lat = d.get("Lat")
            lng = d.get("Lng")
            alt = d.get("Alt")
            if lat is not None and lng is not None and abs(lat) > 1e-9 and abs(lng) > 1e-9:
                pos.append((t, lat, lng, alt, None, typ))
        elif typ == "AHR2":
            lat = d.get("Lat")
            lng = d.get("Lng")
            alt = d.get("Alt")
            if lat is not None and lng is not None and abs(lat) > 1e-9 and abs(lng) > 1e-9:
                pos.append((t, lat, lng, alt, None, typ))

        if typ in {"ATT", "XKF1"}:
            roll = d.get("Roll")
            pitch = d.get("Pitch")
            yaw = d.get("Yaw")
            if roll is not None and pitch is not None:
                attitudes.append((t, roll, pitch, yaw, typ))
        if typ == "MODE":
            modes.append(d)

    return counts, samples, pos, attitudes, modes


def normalize_time(raw):
    vals = [p[0] for p in raw if isinstance(p[0], (int, float))]
    if not vals:
        return [i for i, _ in enumerate(raw)]
    t0 = vals[0]
    # ArduPilot DataFlash TimeUS is always microseconds from boot.  It may
    # start near zero, so value magnitude alone is not a safe unit detector.
    scale = 1e-6
    out = []
    last = 0.0
    for i, p in enumerate(raw):
        t = p[0]
        if isinstance(t, (int, float)):
            last = (t - t0) * scale
        else:
            last = float(i)
        out.append(last)
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    counts, samples, pos_all, attitudes, modes = read_messages(LOG_PATH)

    summary_path = OUT_DIR / "message_summary.txt"
    with summary_path.open("w", encoding="utf-8") as f:
        f.write(f"log={LOG_PATH}\n")
        f.write("Top message counts:\n")
        for name, count in counts.most_common(80):
            f.write(f"{name}: {count}\n")
        f.write("\nPosition-capable sample keys:\n")
        for name in ["POS", "GPS", "GPS2", "AHR2"]:
            if name in samples:
                f.write(f"\n{name}: {sorted(samples[name].keys())}\n")

    if not pos_all:
        print(f"No position data found. See {summary_path}")
        sys.exit(2)

    # Prefer POS because it is the EKF position estimate used by control.
    pos = [p for p in pos_all if p[5] == "POS"] or [p for p in pos_all if p[5] == "GPS"] or pos_all
    t = normalize_time(pos)
    lat0 = pos[0][1]
    lon0 = pos[0][2]
    meters_per_deg_lat = 111_320.0
    meters_per_deg_lon = 111_320.0 * cos(radians(lat0))

    rows = []
    for ti, (raw_t, lat, lon, alt, relalt, src) in zip(t, pos):
        north = (lat - lat0) * meters_per_deg_lat
        east = (lon - lon0) * meters_per_deg_lon
        rows.append({
            "time_s": ti,
            "lat_deg": lat,
            "lon_deg": lon,
            "north_m": north,
            "east_m": east,
            "alt": alt,
            "rel_alt": relalt,
            "source": src,
        })

    csv_path = OUT_DIR / "trajectory_local_xy.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    xs = [r["north_m"] for r in rows]
    ys = [r["east_m"] for r in rows]
    alts = [r["rel_alt"] if r["rel_alt"] is not None else r["alt"] for r in rows]

    fig, ax = plt.subplots(figsize=(8, 8))
    sc = ax.scatter(xs, ys, c=[r["time_s"] for r in rows], s=4, cmap="viridis", linewidths=0)
    ax.plot(xs, ys, color="#2563eb", linewidth=1.0, alpha=0.65)
    ax.scatter([xs[0]], [ys[0]], c="#16a34a", s=60, label="Start", zorder=3)
    ax.scatter([xs[-1]], [ys[-1]], c="#dc2626", s=60, label="End", zorder=3)
    ax.set_title("Flight Trajectory from Mission Planner BIN Log")
    ax.set_xlabel("North from start [m]")
    ax.set_ylabel("East from start [m]")
    ax.grid(True, alpha=0.3)
    ax.axis("equal")
    ax.legend(loc="best")
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("time [s]")
    fig.tight_layout()
    svg_path = OUT_DIR / "trajectory_local_xy.svg"
    png_path = OUT_DIR / "trajectory_local_xy.png"
    fig.savefig(svg_path)
    fig.savefig(png_path, dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot([r["time_s"] for r in rows], alts, color="#0f766e", linewidth=1.3)
    ax.set_title("Altitude Trace from Mission Planner BIN Log")
    ax.set_xlabel("time [s]")
    ax.set_ylabel("altitude / relative altitude [m]")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    alt_svg = OUT_DIR / "altitude_trace.svg"
    alt_png = OUT_DIR / "altitude_trace.png"
    fig.savefig(alt_svg)
    fig.savefig(alt_png, dpi=180)
    plt.close(fig)

    distance = 0.0
    for a, b in zip(rows, rows[1:]):
        dx = b["north_m"] - a["north_m"]
        dy = b["east_m"] - a["east_m"]
        distance += (dx * dx + dy * dy) ** 0.5

    stats_path = OUT_DIR / "trajectory_stats.csv"
    with stats_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerow(["log_file", str(LOG_PATH)])
        writer.writerow(["position_source", rows[0]["source"]])
        writer.writerow(["samples", len(rows)])
        writer.writerow(["duration_s", rows[-1]["time_s"] - rows[0]["time_s"]])
        writer.writerow(["start_lat_deg", lat0])
        writer.writerow(["start_lon_deg", lon0])
        writer.writerow(["north_min_m", min(xs)])
        writer.writerow(["north_max_m", max(xs)])
        writer.writerow(["east_min_m", min(ys)])
        writer.writerow(["east_max_m", max(ys)])
        writer.writerow(["path_length_m", distance])
        writer.writerow(["start_end_error_m", ((xs[-1] - xs[0]) ** 2 + (ys[-1] - ys[0]) ** 2) ** 0.5])

    print(f"out_dir={OUT_DIR}")
    print(f"csv={csv_path}")
    print(f"trajectory_svg={svg_path}")
    print(f"trajectory_png={png_path}")
    print(f"altitude_svg={alt_svg}")
    print(f"stats={stats_path}")
    print(f"samples={len(rows)} duration_s={rows[-1]['time_s'] - rows[0]['time_s']:.2f}")


if __name__ == "__main__":
    main()

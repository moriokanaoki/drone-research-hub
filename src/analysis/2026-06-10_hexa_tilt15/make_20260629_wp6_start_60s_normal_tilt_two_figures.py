from pathlib import Path
from math import sqrt
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

LOG_DIR = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1")
TILT_LOG = LOG_DIR / "2026-06-29 14-12-09.bin"
NORMAL_LOG = LOG_DIR / "2026-06-29 14-47-32.bin"
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_20260629_wp6_9_overlay")
OUT.mkdir(parents=True, exist_ok=True)


def extract_from_last_wp6(log_path, duration_s=60.0):
    mlog = mavutil.mavlink_connection(str(log_path), dialect="ardupilotmega", robust_parsing=True)
    t0 = None
    mission6_times = []
    mission10_times = []
    att = []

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
            if "Mission: 6 WP" in text:
                mission6_times.append(t)
            elif "Mission: 10 WP" in text:
                mission10_times.append(t)
        elif typ == "ATT":
            roll = d.get("Roll")
            pitch = d.get("Pitch")
            if roll is not None and pitch is not None:
                roll_deg = float(roll)
                pitch_deg = float(pitch)
                att.append({
                    "time_s_from_log": t,
                    "roll_deg": roll_deg,
                    "pitch_deg": pitch_deg,
                    "tilt_deg": sqrt(roll_deg * roll_deg + pitch_deg * pitch_deg),
                    "max_abs_roll_pitch_deg": max(abs(roll_deg), abs(pitch_deg)),
                })

    if not mission6_times:
        raise RuntimeError(f"Mission: 6 WP not found in {log_path}")

    start_t = mission6_times[-1]
    end_t = start_t + duration_s
    wp10_after_start = next((t for t in mission10_times if t > start_t), None)

    rows = []
    for row in att:
        if start_t <= row["time_s_from_log"] <= end_t:
            rr = dict(row)
            rr["time_s"] = row["time_s_from_log"] - start_t
            rows.append(rr)

    if not rows:
        raise RuntimeError(f"No ATT samples found in selected 60 s segment for {log_path}")

    return {
        "log": str(log_path),
        "start_t": start_t,
        "end_t": end_t,
        "duration_s": duration_s,
        "wp10_after_start": wp10_after_start,
        "rows": rows,
    }


normal = extract_from_last_wp6(NORMAL_LOG, 60.0)
tilt = extract_from_last_wp6(TILT_LOG, 60.0)

for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
    with (OUT / f"{name}_wp6_start_60s_attitude.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["time_s", "time_s_from_log", "roll_deg", "pitch_deg", "tilt_deg", "max_abs_roll_pitch_deg"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in data["rows"]:
            writer.writerow({k: r[k] for k in fields})

with (OUT / "wp6_start_60s_tilt_angle_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "duration_s", "samples", "mean_tilt_deg", "max_tilt_deg", "wp10_time_from_wp6_s"])
    for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
        tilts = [r["tilt_deg"] for r in data["rows"]]
        wp10_rel = "" if data["wp10_after_start"] is None else data["wp10_after_start"] - data["start_t"]
        writer.writerow([name, data["duration_s"], len(tilts), sum(tilts) / len(tilts), max(tilts), wp10_rel])

plt.rcParams.update({
    "font.size": 13,
    "axes.labelsize": 16,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
})

normal_t = [r["time_s"] for r in normal["rows"]]
normal_y = [r["tilt_deg"] for r in normal["rows"]]
tilt_t = [r["time_s"] for r in tilt["rows"]]
tilt_y = [r["tilt_deg"] for r in tilt["rows"]]

# Figure 1: full scale overlay.
fig, ax = plt.subplots(figsize=(8.0, 5.0))
ax.plot(normal_t, normal_y, color="#dc2626", lw=2.0, label="Normal Hexa")
ax.plot(tilt_t, tilt_y, color="#2563eb", lw=2.0, label="Omni / 15 deg Tilt Hexa")
ax.set_xlim(0, 60)
ax.set_ylim(-0.35, max(normal_y) * 1.12)
ax.set_xlabel("Time from WP6 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.28)
ax.legend(loc="upper right", framealpha=0.9)
fig.text(0.5, 0.035, "Body Tilt Angle from WP6 Start", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.97, bottom=0.20)
fig.savefig(OUT / "normal_tilt_wp6_start_60s_body_tilt_angle_overlay.png", dpi=240)
fig.savefig(OUT / "normal_tilt_wp6_start_60s_body_tilt_angle_overlay.svg")
plt.close(fig)

# Figure 2: tilt-only zoom.
fig, ax = plt.subplots(figsize=(8.0, 5.0))
ax.plot(tilt_t, tilt_y, color="#2563eb", lw=2.2, label="Omni / 15 deg Tilt Hexa")
ax.fill_between(tilt_t, 0, tilt_y, color="#2563eb", alpha=0.16)
ax.set_xlim(0, 60)
ax.set_ylim(-0.01, max(0.13, max(tilt_y) * 1.15))
ax.set_xlabel("Time from WP6 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.28)
ax.legend(loc="upper right", framealpha=0.9)
fig.text(0.5, 0.035, "Tilt Hexa Body Tilt Angle from WP6 Start", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.97, bottom=0.20)
fig.savefig(OUT / "tilt15_omni_wp6_start_60s_body_tilt_angle_zoom.png", dpi=240)
fig.savefig(OUT / "tilt15_omni_wp6_start_60s_body_tilt_angle_zoom.svg")
plt.close(fig)

print(OUT)
for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
    tilts = [r["tilt_deg"] for r in data["rows"]]
    wp10_rel = None if data["wp10_after_start"] is None else data["wp10_after_start"] - data["start_t"]
    print(name, f"samples={len(tilts)}", f"mean={sum(tilts)/len(tilts):.6f}", f"max={max(tilts):.6f}", f"wp10_rel={wp10_rel}")

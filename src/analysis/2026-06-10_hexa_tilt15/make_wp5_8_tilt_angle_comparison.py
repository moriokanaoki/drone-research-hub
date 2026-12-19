from pathlib import Path
from math import sqrt
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

NORMAL_LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-28 17-09-39.bin")
TILT_LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-29 07-27-40.bin")
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/wp5_8_tilt_angle_comparison")
OUT.mkdir(parents=True, exist_ok=True)


def read_attitude_segment(log_path: Path, mission_index: int, fixed_duration_s=None):
    mlog = mavutil.mavlink_connection(str(log_path), dialect="ardupilotmega", robust_parsing=True)
    t0 = None
    mission5_times = []
    mission9_times = []
    att = []
    events = []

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
            if "Mission: 5 WP" in text:
                mission5_times.append(t)
                events.append((t, text))
            elif "Mission: 9 WP" in text:
                mission9_times.append(t)
                events.append((t, text))
            elif "Reached command #8" in text:
                events.append((t, text))
        elif typ == "ATT":
            roll = d.get("Roll")
            pitch = d.get("Pitch")
            if roll is not None and pitch is not None:
                # DataFlash ATT Roll/Pitch are stored in degrees.
                roll_deg = float(roll)
                pitch_deg = float(pitch)
                # Body tilt angle relative to level. For small angles this is
                # effectively sqrt(roll^2 + pitch^2), which is easy to explain.
                tilt_deg = sqrt(roll_deg * roll_deg + pitch_deg * pitch_deg)
                att.append({
                    "time_s_from_log": t,
                    "roll_deg": roll_deg,
                    "pitch_deg": pitch_deg,
                    "tilt_deg": tilt_deg,
                    "max_abs_roll_pitch_deg": max(abs(roll_deg), abs(pitch_deg)),
                })

    if not mission5_times or not mission9_times:
        raise RuntimeError(f"Mission 5/9 events not found in {log_path}")

    start_t = mission5_times[mission_index]
    if fixed_duration_s is None:
        end_candidates = [t for t in mission9_times if t > start_t]
        if not end_candidates:
            raise RuntimeError(f"Mission 9 after Mission 5 not found in {log_path}")
        end_t = end_candidates[0]
    else:
        end_t = start_t + fixed_duration_s

    rows = []
    for row in att:
        if start_t <= row["time_s_from_log"] <= end_t:
            rr = dict(row)
            rr["time_s"] = row["time_s_from_log"] - start_t
            rows.append(rr)
    if not rows:
        raise RuntimeError(f"No ATT samples in selected segment for {log_path}")

    return {
        "log": str(log_path),
        "start_t": start_t,
        "end_t": end_t,
        "duration_s": end_t - start_t,
        "rows": rows,
        "events": events,
        "mission5_count": len(mission5_times),
        "mission9_count": len(mission9_times),
    }


normal = read_attitude_segment(NORMAL_LOG, mission_index=0)
tilt = read_attitude_segment(TILT_LOG, mission_index=0)
normal_80s = read_attitude_segment(NORMAL_LOG, mission_index=0, fixed_duration_s=80.0)
tilt_80s = read_attitude_segment(TILT_LOG, mission_index=0, fixed_duration_s=80.0)

for name, data in [("normal", normal), ("tilt15_omni", tilt)]:
    with (OUT / f"{name}_wp5_8_attitude.csv").open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["time_s", "time_s_from_log", "roll_deg", "pitch_deg", "tilt_deg", "max_abs_roll_pitch_deg"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in data["rows"]:
            writer.writerow({k: r[k] for k in fieldnames})

fig, ax = plt.subplots(figsize=(9, 4.8))
ax.plot([r["time_s"] for r in normal["rows"]], [r["tilt_deg"] for r in normal["rows"]],
        color="#dc2626", lw=1.3, label="Normal Hexa")
ax.plot([r["time_s"] for r in tilt["rows"]], [r["tilt_deg"] for r in tilt["rows"]],
        color="#2563eb", lw=1.5, label="15 deg Tilt Hexa")
ax.set_title("Body Tilt Angle during WP5-WP8")
ax.set_xlabel("Time from WP5 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.3)
ax.legend(loc="best")
fig.tight_layout()
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison.png", dpi=220)
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison.svg")
plt.close(fig)

# Poster-friendly variant with the same 0-80 s horizontal range for both
# aircraft. This uses real log samples from WP5 start to WP5+80 s.
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.plot([r["time_s"] for r in normal_80s["rows"]], [r["tilt_deg"] for r in normal_80s["rows"]],
        color="#dc2626", lw=1.3, label="Normal Hexa")
ax.plot([r["time_s"] for r in tilt_80s["rows"]], [r["tilt_deg"] for r in tilt_80s["rows"]],
        color="#2563eb", lw=1.5, label="Omni / 15 deg Tilt Hexa")
ax.set_title("Body Tilt Angle from WP5 Start")
ax.set_xlabel("Time from WP5 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.set_xlim(0, 80)
ax.grid(True, alpha=0.3)
ax.legend(loc="best")
fig.tight_layout()
fig.savefig(OUT / "wp5_start_80s_body_tilt_angle_comparison.png", dpi=220)
fig.savefig(OUT / "wp5_start_80s_body_tilt_angle_comparison.svg")
plt.close(fig)

for name, data in [("normal", normal_80s), ("tilt15_omni", tilt_80s)]:
    with (OUT / f"{name}_wp5_start_80s_attitude.csv").open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["time_s", "time_s_from_log", "roll_deg", "pitch_deg", "tilt_deg", "max_abs_roll_pitch_deg"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in data["rows"]:
            writer.writerow({k: r[k] for k in fieldnames})

# Secondary graph: roll and pitch separately for checking.
fig, axes = plt.subplots(2, 1, figsize=(9, 6.2), sharex=True)
axes[0].plot([r["time_s"] for r in normal["rows"]], [r["roll_deg"] for r in normal["rows"]],
             color="#dc2626", lw=1.1, label="Normal roll")
axes[0].plot([r["time_s"] for r in tilt["rows"]], [r["roll_deg"] for r in tilt["rows"]],
             color="#2563eb", lw=1.1, label="Tilt roll")
axes[0].set_ylabel("Roll [deg]")
axes[0].grid(True, alpha=0.3)
axes[0].legend(loc="best")
axes[1].plot([r["time_s"] for r in normal["rows"]], [r["pitch_deg"] for r in normal["rows"]],
             color="#dc2626", lw=1.1, label="Normal pitch")
axes[1].plot([r["time_s"] for r in tilt["rows"]], [r["pitch_deg"] for r in tilt["rows"]],
             color="#2563eb", lw=1.1, label="Tilt pitch")
axes[1].set_xlabel("Time from WP5 start [s]")
axes[1].set_ylabel("Pitch [deg]")
axes[1].grid(True, alpha=0.3)
axes[1].legend(loc="best")
fig.suptitle("Roll and Pitch during WP5-WP8")
fig.tight_layout()
fig.savefig(OUT / "wp5_8_roll_pitch_comparison.png", dpi=220)
fig.savefig(OUT / "wp5_8_roll_pitch_comparison.svg")
plt.close(fig)

with (OUT / "wp5_8_tilt_angle_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "duration_s", "samples", "mean_tilt_deg", "max_tilt_deg", "mean_max_abs_roll_pitch_deg", "max_abs_roll_pitch_deg"])
    for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
        tilts = [r["tilt_deg"] for r in data["rows"]]
        max_rp = [r["max_abs_roll_pitch_deg"] for r in data["rows"]]
        writer.writerow([
            name,
            data["duration_s"],
            len(data["rows"]),
            sum(tilts) / len(tilts),
            max(tilts),
            sum(max_rp) / len(max_rp),
            max(max_rp),
        ])

with (OUT / "wp5_start_80s_tilt_angle_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "duration_s", "samples", "mean_tilt_deg", "max_tilt_deg", "mean_max_abs_roll_pitch_deg", "max_abs_roll_pitch_deg"])
    for name, data in [("normal_hexa", normal_80s), ("tilt15_omni", tilt_80s)]:
        tilts = [r["tilt_deg"] for r in data["rows"]]
        max_rp = [r["max_abs_roll_pitch_deg"] for r in data["rows"]]
        writer.writerow([
            name,
            data["duration_s"],
            len(data["rows"]),
            sum(tilts) / len(tilts),
            max(tilts),
            sum(max_rp) / len(max_rp),
            max(max_rp),
        ])

with (OUT / "wp5_8_segment_events.txt").open("w", encoding="utf-8") as f:
    for label, data in [("normal", normal), ("tilt15_omni", tilt)]:
        f.write(f"[{label}]\n")
        f.write(f"start Mission:5 WP = {data['start_t']:.3f}s\n")
        f.write(f"end   Mission:9 WP = {data['end_t']:.3f}s\n")
        f.write(f"duration = {data['duration_s']:.3f}s\n")
        f.write(f"Mission:5 count={data['mission5_count']} Mission:9 count={data['mission9_count']}\n\n")

print(OUT)
print("normal", f"{normal['duration_s']:.3f}s", len(normal["rows"]))
print("tilt", f"{tilt['duration_s']:.3f}s", len(tilt["rows"]))
print("normal_80s", f"{normal_80s['duration_s']:.3f}s", len(normal_80s["rows"]))
print("tilt_80s", f"{tilt_80s['duration_s']:.3f}s", len(tilt_80s["rows"]))

from pathlib import Path
from math import sqrt
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymavlink import mavutil

LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-29 14-12-09.bin")
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_20260629_141209_wp6_9_tilt_angle")
OUT.mkdir(parents=True, exist_ok=True)


def extract_last_wp6_to_wp9(log_path):
    mlog = mavutil.mavlink_connection(str(log_path), dialect="ardupilotmega", robust_parsing=True)
    t0 = None
    mission6_times = []
    mission10_times = []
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
            if "Mission: 6 WP" in text:
                mission6_times.append(t)
                events.append((t, text))
            elif "Mission: 10 WP" in text:
                mission10_times.append(t)
                events.append((t, text))
            elif "Reached command #6" in text or "Reached command #9" in text:
                events.append((t, text))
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
        raise RuntimeError("Mission: 6 WP was not found")
    start_t = mission6_times[-1]
    end_candidates = [t for t in mission10_times if t > start_t]
    if not end_candidates:
        raise RuntimeError("Mission: 10 WP after the last Mission: 6 WP was not found")
    end_t = end_candidates[0]

    rows = []
    for row in att:
        if start_t <= row["time_s_from_log"] <= end_t:
            rr = dict(row)
            rr["time_s"] = row["time_s_from_log"] - start_t
            rows.append(rr)
    if not rows:
        raise RuntimeError("No ATT samples found in selected WP6-WP9 segment")

    return {
        "start_t": start_t,
        "end_t": end_t,
        "duration_s": end_t - start_t,
        "rows": rows,
        "events": events,
        "mission6_count": len(mission6_times),
        "mission10_count": len(mission10_times),
    }


data = extract_last_wp6_to_wp9(LOG)
rows = data["rows"]

with (OUT / "tilt15_omni_last_run_wp6_9_attitude.csv").open("w", newline="", encoding="utf-8") as f:
    fieldnames = ["time_s", "time_s_from_log", "roll_deg", "pitch_deg", "tilt_deg", "max_abs_roll_pitch_deg"]
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: r[k] for k in fieldnames})

tilts = [r["tilt_deg"] for r in rows]
with (OUT / "tilt15_omni_last_run_wp6_9_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["segment", "duration_s", "samples", "mean_tilt_deg", "max_tilt_deg"])
    writer.writerow(["last completed mission WP6-WP9", data["duration_s"], len(rows), sum(tilts) / len(tilts), max(tilts)])

with (OUT / "tilt15_omni_last_run_wp6_9_events.txt").open("w", encoding="utf-8") as f:
    f.write(f"start Mission:6 WP = {data['start_t']:.3f}s\n")
    f.write(f"end   Mission:10 WP = {data['end_t']:.3f}s\n")
    f.write(f"duration = {data['duration_s']:.3f}s\n")
    f.write(f"Mission:6 count={data['mission6_count']} Mission:10 count={data['mission10_count']}\n")
    for t, text in data["events"]:
        f.write(f"{t:.3f} {text}\n")

plt.rcParams.update({
    "font.size": 13,
    "axes.labelsize": 16,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
})

fig, ax = plt.subplots(figsize=(8.0, 5.0))
ax.plot([r["time_s"] for r in rows], tilts, color="#2563eb", lw=2.2, label="Omni / 15 deg Tilt Hexa")
ax.fill_between([r["time_s"] for r in rows], 0, tilts, color="#2563eb", alpha=0.16)
ax.set_xlim(0, data["duration_s"])
ax.set_ylim(-0.01, max(0.13, max(tilts) * 1.15))
ax.set_xlabel("Time from WP6 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.28)
ax.legend(loc="upper right", framealpha=0.9)
fig.text(0.5, 0.035, "Body Tilt Angle during WP6-WP9", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.97, bottom=0.20)
fig.savefig(OUT / "tilt15_omni_last_run_wp6_9_body_tilt_angle.png", dpi=240)
fig.savefig(OUT / "tilt15_omni_last_run_wp6_9_body_tilt_angle.svg")
plt.close(fig)

print(OUT)
print(f"duration={data['duration_s']:.3f}s samples={len(rows)} mean={sum(tilts)/len(tilts):.6f} max={max(tilts):.6f}")

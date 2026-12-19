from pathlib import Path
from math import sqrt
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from pymavlink import mavutil

LOG_DIR = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1")
TILT_LOG = LOG_DIR / "2026-06-29 14-12-09.bin"
NORMAL_LOG = LOG_DIR / "2026-06-29 14-47-32.bin"
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_20260629_wp6_9_overlay")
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
        raise RuntimeError(f"Mission: 6 WP not found in {log_path}")
    start_t = mission6_times[-1]
    end_candidates = [t for t in mission10_times if t > start_t]
    if not end_candidates:
        raise RuntimeError(f"Mission: 10 WP after last Mission: 6 WP not found in {log_path}")
    end_t = end_candidates[0]

    rows = []
    for row in att:
        if start_t <= row["time_s_from_log"] <= end_t:
            rr = dict(row)
            rr["time_s"] = row["time_s_from_log"] - start_t
            rows.append(rr)

    return {
        "log": str(log_path),
        "start_t": start_t,
        "end_t": end_t,
        "duration_s": end_t - start_t,
        "rows": rows,
        "events": events,
        "mission6_count": len(mission6_times),
        "mission10_count": len(mission10_times),
    }


normal = extract_last_wp6_to_wp9(NORMAL_LOG)
tilt = extract_last_wp6_to_wp9(TILT_LOG)

for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
    with (OUT / f"{name}_wp6_9_attitude.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["time_s", "time_s_from_log", "roll_deg", "pitch_deg", "tilt_deg", "max_abs_roll_pitch_deg"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in data["rows"]:
            writer.writerow({k: r[k] for k in fields})

with (OUT / "wp6_9_tilt_angle_stats.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["vehicle", "duration_s", "samples", "mean_tilt_deg", "max_tilt_deg"])
    for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
        tilts = [r["tilt_deg"] for r in data["rows"]]
        writer.writerow([name, data["duration_s"], len(tilts), sum(tilts) / len(tilts), max(tilts)])

with (OUT / "wp6_9_segment_events.txt").open("w", encoding="utf-8") as f:
    for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
        f.write(f"[{name}]\n")
        f.write(f"log = {data['log']}\n")
        f.write(f"start Mission:6 WP = {data['start_t']:.3f}s\n")
        f.write(f"end   Mission:10 WP = {data['end_t']:.3f}s\n")
        f.write(f"duration = {data['duration_s']:.3f}s\n")
        f.write(f"Mission:6 count={data['mission6_count']} Mission:10 count={data['mission10_count']}\n\n")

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
xmax = max(max(normal_t), max(tilt_t))

fig, ax = plt.subplots(figsize=(8.0, 5.0))
ax.plot(normal_t, normal_y, color="#dc2626", lw=2.0, label="Normal Hexa")
ax.plot(tilt_t, tilt_y, color="#2563eb", lw=2.0, label="Omni / 15 deg Tilt Hexa")
ax.set_xlim(0, xmax)
ax.set_ylim(-0.35, max(normal_y) * 1.12)
ax.set_xlabel("Time from WP6 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.28)
ax.legend(loc="upper right", framealpha=0.9)

ins = inset_axes(ax, width="42%", height="31%", loc="center right", borderpad=1.0)
ins.plot(tilt_t, tilt_y, color="#2563eb", lw=1.8)
ins.fill_between(tilt_t, 0, tilt_y, color="#2563eb", alpha=0.18)
ins.set_xlim(0, max(tilt_t))
ins.set_ylim(-0.01, max(0.13, max(tilt_y) * 1.15))
ins.set_title("Tilt Hexa zoom", fontsize=12, pad=4, color="#1d4ed8")
ins.set_ylabel("deg", fontsize=11, labelpad=1)
ins.tick_params(axis="both", labelsize=10, pad=1)
ins.grid(True, alpha=0.28)

fig.text(0.5, 0.035, "Body Tilt Angle during WP6-WP9", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.97, bottom=0.20)
fig.savefig(OUT / "normal_tilt_wp6_9_body_tilt_angle_overlay.png", dpi=240)
fig.savefig(OUT / "normal_tilt_wp6_9_body_tilt_angle_overlay.svg")
plt.close(fig)

print(OUT)
for name, data in [("normal_hexa", normal), ("tilt15_omni", tilt)]:
    tilts = [r["tilt_deg"] for r in data["rows"]]
    print(name, f"duration={data['duration_s']:.3f}s", f"samples={len(tilts)}", f"mean={sum(tilts)/len(tilts):.6f}", f"max={max(tilts):.6f}")

from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/wp5_8_tilt_angle_comparison")


def read_csv(path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "time_s": float(row["time_s"]),
                "tilt_deg": float(row["tilt_deg"]),
            })
    return rows


normal = read_csv(OUT / "normal_wp5_start_80s_attitude.csv")
tilt = read_csv(OUT / "tilt15_omni_wp5_start_80s_attitude.csv")

plt.rcParams.update({
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 11,
})

fig, axes = plt.subplots(
    2, 1,
    figsize=(7.2, 5.0),
    sharex=True,
    gridspec_kw={"height_ratios": [2.2, 1.0], "hspace": 0.08},
)

normal_t = [r["time_s"] for r in normal]
normal_y = [r["tilt_deg"] for r in normal]
tilt_t = [r["time_s"] for r in tilt]
tilt_y = [r["tilt_deg"] for r in tilt]

axes[0].plot(normal_t, normal_y, color="#dc2626", lw=1.5, label="Normal Hexa")
axes[0].plot(tilt_t, tilt_y, color="#2563eb", lw=1.8, label="Omni / 15 deg Tilt Hexa")
axes[0].set_ylim(-0.3, 9.8)
axes[0].set_ylabel("Body tilt [deg]")
axes[0].grid(True, alpha=0.28)
axes[0].legend(loc="upper right", framealpha=0.9)
axes[0].set_title("Body Tilt Angle from WP5 Start")

# Lower panel magnifies the near-zero range so the tilted vehicle is visible.
axes[1].plot(tilt_t, tilt_y, color="#2563eb", lw=2.0)
axes[1].fill_between(tilt_t, 0, tilt_y, color="#2563eb", alpha=0.16)
axes[1].set_xlim(0, 80)
axes[1].set_ylim(-0.01, 0.14)
axes[1].set_ylabel("Zoom\n[deg]")
axes[1].set_xlabel("Time from WP5 start [s]")
axes[1].grid(True, alpha=0.28)
axes[1].text(
    0.985, 0.82,
    "Omni / 15 deg Tilt Hexa\nzoomed vertical scale",
    transform=axes[1].transAxes,
    ha="right",
    va="top",
    color="#1d4ed8",
    fontsize=10,
)

fig.subplots_adjust(left=0.105, right=0.985, top=0.91, bottom=0.12)
fig.savefig(OUT / "wp5_start_80s_body_tilt_angle_comparison_compact_zoom.png", dpi=240)
fig.savefig(OUT / "wp5_start_80s_body_tilt_angle_comparison_compact_zoom.svg")
plt.close(fig)

print(OUT / "wp5_start_80s_body_tilt_angle_comparison_compact_zoom.png")

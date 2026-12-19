from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/wp5_8_tilt_angle_comparison")


def read_csv(path):
    with path.open("r", encoding="utf-8") as f:
        return [
            {
                "time_s": float(row["time_s"]),
                "tilt_deg": float(row["tilt_deg"]),
            }
            for row in csv.DictReader(f)
        ]


normal = read_csv(OUT / "normal_wp5_8_attitude.csv")
tilt = read_csv(OUT / "tilt15_omni_wp5_8_attitude.csv")

normal_t = [r["time_s"] for r in normal]
normal_y = [r["tilt_deg"] for r in normal]
tilt_t = [r["time_s"] for r in tilt]
tilt_y = [r["tilt_deg"] for r in tilt]
xmax = max(max(normal_t), max(tilt_t))

plt.rcParams.update({
    "font.size": 13,
    "axes.titlesize": 18,
    "axes.labelsize": 16,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
})

fig, ax = plt.subplots(figsize=(7.2, 5.0))

ax.plot(normal_t, normal_y, color="#dc2626", lw=1.6, label="Normal Hexa")
ax.plot(tilt_t, tilt_y, color="#2563eb", lw=2.0, label="Omni / 15 deg Tilt Hexa")
ax.set_xlim(0, xmax)
ax.set_ylim(-0.35, 9.8)
ax.set_title("")
ax.set_xlabel("Time from WP5 start [s]")
ax.set_ylabel("Body tilt angle [deg]")
ax.grid(True, alpha=0.28)
ax.legend(loc="upper right", framealpha=0.92)

# Keep the overall graph size unchanged, but add a zoomed inset for the
# near-zero blue trace so it is visible in a poster.
ins = inset_axes(ax, width="42%", height="31%", loc="center right", borderpad=1.0)
ins.plot(tilt_t, tilt_y, color="#2563eb", lw=1.8)
ins.fill_between(tilt_t, 0, tilt_y, color="#2563eb", alpha=0.18)
ins.set_xlim(0, xmax)
ins.set_ylim(-0.01, 0.14)
ins.set_title("Tilt Hexa zoom", fontsize=12, pad=4, color="#1d4ed8")
ins.set_ylabel("deg", fontsize=11, labelpad=1)
ins.tick_params(axis="both", labelsize=10, pad=1)
ins.grid(True, alpha=0.28)

fig.text(0.5, 0.03, "Body Tilt Angle during WP5-WP8", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.12, right=0.985, top=0.975, bottom=0.19)
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison_inset_zoom.png", dpi=240)
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison_inset_zoom.svg")
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison_inset_zoom_large_text.png", dpi=240)
fig.savefig(OUT / "wp5_8_body_tilt_angle_comparison_inset_zoom_large_text.svg")
plt.close(fig)

print(OUT / "wp5_8_body_tilt_angle_comparison_inset_zoom.png")

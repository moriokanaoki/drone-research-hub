from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/normal_tilt_overlay_3lap")


def read_xy(path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "x": float(row["plot_x_m"]),
                "y": float(row["plot_y_m"]),
            })
    return rows


route = read_xy(OUT / "waypoint_route_single.csv")
normal = read_xy(OUT / "normal_with_start_trajectory.csv")
tilt = read_xy(OUT / "tilt_with_start_trajectory.csv")

plt.rcParams.update({
    "font.size": 13,
    "axes.titlesize": 18,
    "axes.labelsize": 16,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
})

fig, ax = plt.subplots(figsize=(7.8, 7.8))

ax.plot([r["x"] for r in route], [r["y"] for r in route],
        color="#111827", lw=3.2, label="Waypoint route", zorder=2)
ax.plot([r["x"] for r in normal], [r["y"] for r in normal],
        color="#dc2626", lw=1.7, label="Normal Hexa", zorder=3)
ax.plot([r["x"] for r in tilt], [r["y"] for r in tilt],
        color="#2563eb", lw=1.7, label="Omni / 15 deg Tilt Hexa", zorder=4)

for rows, color, prefix in [
    (normal, "#dc2626", "Normal"),
    (tilt, "#2563eb", "Tilt"),
]:
    ax.scatter([rows[0]["x"]], [rows[0]["y"]],
               s=105, marker="o", facecolor="white", edgecolor=color, linewidth=3.0,
               label=f"{prefix} start", zorder=6)
    ax.scatter([rows[-1]["x"]], [rows[-1]["y"]],
               s=115, marker="s", facecolor=color, edgecolor="white", linewidth=1.8,
               label=f"{prefix} end", zorder=6)

ax.set_title("")
ax.set_xlabel("local x [m]")
ax.set_ylabel("local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)

# Place the legend in an open region and keep it readable for poster use.
ax.legend(loc="center", bbox_to_anchor=(0.58, 0.50), framealpha=0.88,
          borderpad=0.45, labelspacing=0.38, handlelength=2.3)

fig.text(0.5, 0.035, "Waypoint Trajectory Comparison", ha="center", va="center", fontsize=18)
fig.subplots_adjust(left=0.13, right=0.985, top=0.985, bottom=0.16)
fig.savefig(OUT / "normal_first_tilt_overlay_with_start_markers_large_text.png", dpi=240)
fig.savefig(OUT / "normal_first_tilt_overlay_with_start_markers_large_text.svg")
plt.close(fig)

print(OUT / "normal_first_tilt_overlay_with_start_markers_large_text.png")

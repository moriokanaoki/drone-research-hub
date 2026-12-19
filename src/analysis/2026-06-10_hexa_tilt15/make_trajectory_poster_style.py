from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

IN_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_trajectory_20260628_170939")
CSV_PATH = IN_DIR / "trajectory_local_xy.csv"


def load_rows():
    with CSV_PATH.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    rows = load_rows()
    north = [float(r["north_m"]) for r in rows]
    east = [float(r["east_m"]) for r in rows]

    # Keep the same visual orientation as the user's Mission Planner screenshot:
    # horizontal = North/local x, vertical = East/local y.
    x = north
    y = east

    xpad = max(0.8, (max(x) - min(x)) * 0.08)
    ypad = max(0.8, (max(y) - min(y)) * 0.08)
    xlim = (min(x) - xpad, max(x) + xpad)
    ylim = (min(y) - ypad, max(y) + ypad)

    # Figure 1: clean graph with axes, no time colorbar.
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.plot(x, y, color="#2563eb", linewidth=1.4, alpha=0.92, label="Flight trajectory")
    ax.scatter([x[0]], [y[0]], c="#16a34a", s=65, label="Start", zorder=4)
    ax.scatter([x[-1]], [y[-1]], c="#dc2626", s=65, label="End", zorder=4)
    ax.set_title("Flight Trajectory")
    ax.set_xlabel("North / local x [m]")
    ax.set_ylabel("East / local y [m]")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.28)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(IN_DIR / "trajectory_no_time_same_direction.svg")
    fig.savefig(IN_DIR / "trajectory_no_time_same_direction.png", dpi=220)
    plt.close(fig)

    # Figure 2: poster/map-like version without axes or timebar.
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.plot(x, y, color="#2563eb", linewidth=1.7, alpha=0.95)
    ax.scatter([x[0]], [y[0]], c="#16a34a", s=85, zorder=4)
    ax.scatter([x[-1]], [y[-1]], c="#dc2626", s=85, zorder=4)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    fig.tight_layout(pad=0)
    fig.savefig(IN_DIR / "trajectory_no_time_map_style.svg", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(IN_DIR / "trajectory_no_time_map_style.png", dpi=220, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    print(IN_DIR / "trajectory_no_time_same_direction.png")
    print(IN_DIR / "trajectory_no_time_map_style.png")


if __name__ == "__main__":
    main()

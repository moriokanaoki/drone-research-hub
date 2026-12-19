from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/normal_tilt_overlay_3lap")
OUT = SRC


def read_csv(path):
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


route = read_csv(SRC / "commanded_waypoint_route.csv")
normal = read_csv(SRC / "normal_selected_trajectory.csv")
tilt = read_csv(SRC / "tilt_selected_trajectory.csv")

route_x = [float(r["north_m"]) for r in route]
route_y = [float(r["east_m"]) for r in route]

# Display convention for poster:
# lower-left commanded-route corner = (0, 0)
# rightward increases x, upward increases y.
min_x = min(route_x)
min_y = min(route_y)


def shifted_xy(rows):
    return (
        [float(r["north_m"]) - min_x for r in rows],
        [float(r["east_m"]) - min_y for r in rows],
    )


rx, ry = shifted_xy(route)
nx, ny = shifted_xy(normal)
tx, ty = shifted_xy(tilt)

fig, ax = plt.subplots(figsize=(8, 8))
ax.plot(rx, ry, color="#111827", lw=2.5, label="Waypoint route", zorder=2)
ax.plot(nx, ny, color="#dc2626", lw=1.3, label="Normal Hexa", zorder=3)
ax.plot(tx, ty, color="#2563eb", lw=1.3, label="15 deg Tilt Hexa", zorder=4)

ax.set_title("Waypoint Trajectory Comparison")
ax.set_xlabel("local x [m]")
ax.set_ylabel("local y [m]")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.28)
ax.legend(loc="best")
fig.tight_layout()
fig.savefig(OUT / "normal_tilt_waypoint_overlay_positive_axes.png", dpi=220)
fig.savefig(OUT / "normal_tilt_waypoint_overlay_positive_axes.svg")
plt.close(fig)

for name, rows in [("route_positive_axes.csv", route), ("normal_positive_axes.csv", normal), ("tilt_positive_axes.csv", tilt)]:
    out_rows = []
    for r in rows:
        rr = dict(r)
        rr["plot_x_m"] = float(r["north_m"]) - min_x
        rr["plot_y_m"] = float(r["east_m"]) - min_y
        out_rows.append(rr)
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        writer.writeheader()
        writer.writerows(out_rows)

print(OUT / "normal_tilt_waypoint_overlay_positive_axes.png")

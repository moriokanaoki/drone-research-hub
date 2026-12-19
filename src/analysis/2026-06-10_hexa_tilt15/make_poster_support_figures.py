from pathlib import Path
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle, Polygon, Arc

OUT = Path("poster_support_figures")
OUT.mkdir(exist_ok=True)


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def arrow(ax, p1, p2, color="#334155", lw=2, ms=14):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=ms,
                                 linewidth=lw, color=color))


def box(ax, xy, w, h, text, fc="#f8fafc", ec="#1e6091", fs=11):
    ax.add_patch(Rectangle(xy, w, h, linewidth=1.8, edgecolor=ec, facecolor=fc))
    ax.text(xy[0] + w / 2, xy[1] + h / 2, text, ha="center", va="center",
            fontsize=fs, color="#0f172a")


def workflow():
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.6)
    ax.axis("off")
    labels = [
        "Gazebo\nmodel",
        "ArduPilot\nSITL",
        "Mission Planner\nWP / params",
        "Flight log\nBIN",
        "Graph &\nevaluation",
    ]
    xs = [0.25, 2.2, 4.15, 6.1, 8.05]
    for x, lab in zip(xs, labels):
        box(ax, (x, 0.8), 1.45, 0.9, lab)
    for x in [1.7, 3.65, 5.6, 7.55]:
        arrow(ax, (x, 1.25), (x + 0.45, 1.25))
    ax.text(5, 2.2, "Simulation and Evaluation Workflow", ha="center",
            fontsize=15, weight="bold", color="#0f172a")
    save(fig, "01_workflow")


def lua_architecture():
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.set_xlim(0, 9)
    ax.set_ylim(0, 4.2)
    ax.axis("off")
    box(ax, (0.3, 2.55), 2.0, 0.75, "Pilot / AUTO\ncommand", "#eef2ff", "#4f46e5")
    box(ax, (3.35, 2.55), 2.1, 0.75, "Lua script\n6DoF mixer", "#ecfeff", "#0891b2")
    box(ax, (6.5, 2.55), 2.0, 0.75, "Motor outputs\n1-6", "#f0fdf4", "#16a34a")
    box(ax, (3.35, 0.75), 2.1, 0.75, "ArduPilot core\nunchanged", "#fff7ed", "#ea580c")
    arrow(ax, (2.35, 2.93), (3.25, 2.93))
    arrow(ax, (5.5, 2.93), (6.4, 2.93))
    arrow(ax, (4.4, 2.5), (4.4, 1.55), color="#ea580c")
    arrow(ax, (4.4, 1.55), (4.4, 2.5), color="#ea580c")
    ax.text(4.5, 3.85, "Lua-based Control Implementation", ha="center",
            fontsize=15, weight="bold", color="#0f172a")
    ax.text(4.5, 0.28, "Motor allocation is modified by Lua, while large changes to ArduPilot are avoided.",
            ha="center", fontsize=10, color="#334155")
    save(fig, "02_lua_architecture")


def thrust_decomposition():
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    ax.set_xlim(-1, 7)
    ax.set_ylim(-0.8, 4.6)
    ax.axis("off")
    origin = (1.3, 0.7)
    angle = math.radians(15)
    L = 3.3
    end = (origin[0] + L * math.sin(angle), origin[1] + L * math.cos(angle))
    arrow(ax, origin, end, "#dc2626", lw=3, ms=18)
    arrow(ax, origin, (origin[0], origin[1] + L * math.cos(angle)), "#2563eb", lw=2.5)
    arrow(ax, origin, (origin[0] + L * math.sin(angle), origin[1]), "#16a34a", lw=2.5)
    ax.plot([origin[0], origin[0]], [origin[1], origin[1] + 3.6], "--", color="#94a3b8")
    ax.add_patch(Arc(origin, 1.5, 1.5, theta1=75, theta2=90, color="#0f172a", lw=1.4))
    ax.text(origin[0] + 0.35, origin[1] + 0.9, "15 deg", fontsize=11, color="#0f172a")
    ax.text(end[0] + 0.1, end[1], "tilted thrust", fontsize=12, color="#dc2626", va="center")
    ax.text(origin[0] - 0.7, origin[1] + 2.1, "vertical\ncomponent", fontsize=11, color="#2563eb", ha="right")
    ax.text(origin[0] + 0.7, origin[1] - 0.35, "horizontal component", fontsize=11, color="#16a34a")
    ax.text(3.55, 3.95, "15 deg Tilt Thrust Decomposition", ha="center",
            fontsize=15, weight="bold", color="#0f172a")
    ax.text(3.55, 0.1, "Horizontal force can be generated without large body attitude change.",
            ha="center", fontsize=10, color="#334155")
    save(fig, "03_tilt_thrust_decomposition")


def hexa_topview():
    fig, ax = plt.subplots(figsize=(5.4, 5.4))
    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Circle((0, 0), 0.45, facecolor="#e2e8f0", edgecolor="#334155", lw=1.5))
    angles = [0, 60, 120, 180, 240, 300]
    for i, deg in enumerate(angles, start=1):
        a = math.radians(deg)
        x, y = 2.1 * math.cos(a), 2.1 * math.sin(a)
        ax.plot([0, x], [0, y], color="#475569", lw=3)
        ax.add_patch(Circle((x, y), 0.32, facecolor="#dbeafe", edgecolor="#2563eb", lw=1.6))
        ax.text(x, y, str(i), ha="center", va="center", fontsize=10, color="#0f172a")
        # Tilt indication arrows, kept conceptual rather than motor-number exact.
        tx, ty = -0.35 * math.sin(a), 0.35 * math.cos(a)
        arrow(ax, (x - tx * 0.4, y - ty * 0.4), (x + tx, y + ty), "#ef4444", lw=1.7, ms=10)
    arrow(ax, (0, -2.7), (0, -1.7), "#16a34a", lw=2.2)
    ax.text(0.18, -2.25, "front", fontsize=11, color="#16a34a", va="center")
    ax.text(0, 2.72, "Hexa X Motor Layout and Tilt Direction", ha="center",
            fontsize=13, weight="bold", color="#0f172a")
    save(fig, "04_hexa_topview_concept")


def comparison_panel():
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    ax.set_xlim(0, 8.5)
    ax.set_ylim(0, 3.8)
    ax.axis("off")
    box(ax, (0.4, 1.35), 2.0, 1.0, "Normal Hexa\nbody tilt for\nhorizontal motion", "#eff6ff", "#2563eb")
    box(ax, (6.1, 1.35), 2.0, 1.0, "15 deg Tilt Hexa\nhorizontal thrust\ncomponent", "#fef2f2", "#ef4444")
    arrow(ax, (2.55, 1.85), (3.45, 1.85), "#64748b")
    box(ax, (3.55, 1.35), 1.4, 1.0, "same AUTO\nmission", "#f8fafc", "#334155")
    arrow(ax, (5.05, 1.85), (5.95, 1.85), "#64748b")
    ax.text(4.25, 3.3, "Comparison Concept", ha="center", fontsize=15,
            weight="bold", color="#0f172a")
    ax.text(4.25, 0.45, "Compare route tracking and attitude variation under identical waypoint commands.",
            ha="center", fontsize=10, color="#334155")
    save(fig, "05_comparison_concept")


if __name__ == "__main__":
    workflow()
    lua_architecture()
    thrust_decomposition()
    hexa_topview()
    comparison_panel()
    print(OUT.resolve())

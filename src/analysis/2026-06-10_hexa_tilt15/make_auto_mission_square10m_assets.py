from __future__ import annotations

import csv
import html
import math
from collections import defaultdict
from pathlib import Path


DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_auto_mission_square10m")
RUN = "auto_mission_square10m_stable_v2"
NORMAL = DIR / f"normal_hexa_{RUN}.csv"
TILT = DIR / f"tilt15_hexa_{RUN}.csv"


def num(v):
    return float(v) if v not in ("", None) else float("nan")


def read_rows(path, label):
    rows = []
    with path.open(newline="", encoding="utf-8") as fp:
        for raw in csv.DictReader(fp):
            r = {
                "vehicle": label,
                "t": num(raw["t"]),
                "seq": int(float(raw["mission_seq"])),
                "x": num(raw["x"]),
                "y": num(raw["y"]),
                "alt": num(raw["alt"]),
                "target_x": num(raw["target_x"]),
                "target_y": num(raw["target_y"]),
                "target_err": num(raw["target_err"]),
                "roll_deg": num(raw["roll_deg"]),
                "pitch_deg": num(raw["pitch_deg"]),
                "abs_roll_pitch_deg": num(raw["abs_roll_pitch_deg"]),
            }
            rows.append(r)
    return rows


def decimate(rows, max_points=1800):
    if len(rows) <= max_points:
        return rows
    step = math.ceil(len(rows) / max_points)
    return rows[::step]


def base_svg(width, height, title, subtitle, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="32" y="34" font-family="Arial, sans-serif" font-size="22" font-weight="700" fill="#111827">{html.escape(title)}</text>
  <text x="32" y="58" font-family="Arial, sans-serif" font-size="13" fill="#4b5563">{html.escape(subtitle)}</text>
  {body}
</svg>
'''


def poly(points, color, width=2.0, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}"{dash_attr} points="{pts}"/>'


def write_csv(path, rows):
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def xy_chart(normal, tilt):
    width, height = 880, 760
    left, right, top, bottom = 82, 42, 88, 78
    xmin, xmax = -2.0, 12.0
    ymin, ymax = -2.0, 12.0

    def xp(x):
        return left + (x - xmin) / (xmax - xmin) * (width - left - right)

    def yp(y):
        return top + (ymax - y) / (ymax - ymin) * (height - top - bottom)

    parts = [f'<clipPath id="plotClip"><rect x="{left}" y="{top}" width="{width-left-right}" height="{height-top-bottom}"/></clipPath>']
    for v in range(-2, 13, 2):
        parts.append(f'<line x1="{xp(v):.1f}" y1="{top}" x2="{xp(v):.1f}" y2="{height-bottom}" stroke="#e5e7eb"/>')
        parts.append(f'<line x1="{left}" y1="{yp(v):.1f}" x2="{width-right}" y2="{yp(v):.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{xp(v):.1f}" y="{height-bottom+22}" font-family="Arial" font-size="11" text-anchor="middle" fill="#4b5563">{v}</text>')
        parts.append(f'<text x="{left-10}" y="{yp(v)+4:.1f}" font-family="Arial" font-size="11" text-anchor="end" fill="#4b5563">{v}</text>')

    route = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
    parts.append(poly([(xp(x), yp(y)) for x, y in route], "#111827", 3.2))
    parts.append('<g clip-path="url(#plotClip)">')
    parts.append(poly([(xp(r["x"]), yp(r["y"])) for r in decimate(normal)], "#2563eb", 1.9))
    parts.append(poly([(xp(r["x"]), yp(r["y"])) for r in decimate(tilt)], "#dc2626", 1.9))
    parts.append("</g>")

    parts.append(f'<rect x="{width-272}" y="94" width="230" height="104" rx="6" fill="#ffffff" stroke="#d1d5db"/>')
    legend = [("#111827", "Expected 10 m square", None), ("#2563eb", "Normal Hexa AUTO", None), ("#dc2626", "15 deg Tilt Hexa AUTO", None)]
    for i, (color, label, dash) in enumerate(legend):
        y = 121 + i * 26
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{width-252}" y1="{y}" x2="{width-207}" y2="{y}" stroke="{color}" stroke-width="3"{dash_attr}/>')
        parts.append(f'<text x="{width-196}" y="{y+5}" font-family="Arial" font-size="13" fill="#111827">{label}</text>')
    parts.append(f'<text x="{width/2}" y="{height-28}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">North / local x [m]</text>')
    parts.append(f'<text x="28" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 28 {height/2})">East / local y [m]</text>')
    (DIR / f"{RUN}_xy_route_cropped.svg").write_text(
        base_svg(width, height, "AUTO Mission 10 m Square Route", "Cropped to expected route area; black square is commanded route", "\n  ".join(parts)),
        encoding="utf-8",
    )


def line_chart(normal, tilt):
    width, height = 1000, 540
    left, right, top, bottom = 82, 34, 84, 70
    values = [r["abs_roll_pitch_deg"] for r in normal + tilt]
    ymax = max(values) * 1.15
    if ymax < 1:
        ymax = 1.0
    tmax = max(max(r["t"] for r in normal), max(r["t"] for r in tilt))

    def xp(t):
        return left + t / tmax * (width - left - right)

    def yp(v):
        return height - bottom - v / ymax * (height - top - bottom)

    parts = []
    for i in range(6):
        v = ymax * i / 5
        parts.append(f'<line x1="{left}" y1="{yp(v):.1f}" x2="{width-right}" y2="{yp(v):.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left-10}" y="{yp(v)+4:.1f}" font-family="Arial" font-size="12" text-anchor="end" fill="#374151">{v:.1f}</text>')
    for i in range(7):
        t = tmax * i / 6
        parts.append(f'<text x="{xp(t):.1f}" y="{height-bottom+23}" font-family="Arial" font-size="12" text-anchor="middle" fill="#374151">{t:.0f}</text>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#374151"/>')
    parts.append(f'<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#374151"/>')
    parts.append(poly([(xp(r["t"]), yp(r["abs_roll_pitch_deg"])) for r in decimate(normal)], "#2563eb", 1.8))
    parts.append(poly([(xp(r["t"]), yp(r["abs_roll_pitch_deg"])) for r in decimate(tilt)], "#dc2626", 1.8))
    parts.append(f'<rect x="740" y="92" width="220" height="66" rx="6" fill="#ffffff" stroke="#d1d5db"/>')
    parts.append('<line x1="760" y1="116" x2="805" y2="116" stroke="#2563eb" stroke-width="3"/>')
    parts.append('<text x="816" y="121" font-family="Arial" font-size="14" fill="#111827">Normal Hexa</text>')
    parts.append('<line x1="760" y1="141" x2="805" y2="141" stroke="#dc2626" stroke-width="3"/>')
    parts.append('<text x="816" y="146" font-family="Arial" font-size="14" fill="#111827">15 deg Tilt Hexa</text>')
    parts.append(f'<text x="{width/2}" y="{height-24}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">time after AUTO route start [s]</text>')
    parts.append(f'<text x="24" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 24 {height/2})">max(|roll|, |pitch|) [deg]</text>')
    (DIR / f"{RUN}_attitude_comparison.svg").write_text(
        base_svg(width, height, "AUTO Mission Attitude Comparison", "Same pymavlink-uploaded AUTO mission route", "\n  ".join(parts)),
        encoding="utf-8",
    )


def summarize(rows, label):
    seqs = sorted({r["seq"] for r in rows})
    route_rows = [r for r in rows if 2 <= r["seq"] <= 21]
    groups = defaultdict(list)
    for r in route_rows:
        groups[r["seq"]].append(r)
    best = []
    for seq in range(2, 22):
        if groups[seq]:
            best.append(min(r["target_err"] for r in groups[seq]))
    return {
        "vehicle": label,
        "samples": len(rows),
        "duration_s": max(r["t"] for r in rows) - min(r["t"] for r in rows),
        "route_sequences_seen": " ".join(str(s) for s in seqs if 2 <= s <= 21),
        "route_waypoints_seen_count": len({s for s in seqs if 2 <= s <= 21}),
        "mean_best_waypoint_error_m": sum(best) / len(best),
        "max_best_waypoint_error_m": max(best),
        "max_abs_roll_pitch_deg": max(r["abs_roll_pitch_deg"] for r in rows),
        "alt_min_m": min(r["alt"] for r in rows),
        "alt_max_m": max(r["alt"] for r in rows),
        "final_x_m": rows[-1]["x"],
        "final_y_m": rows[-1]["y"],
    }


def main():
    normal = read_rows(NORMAL, "Normal Hexa")
    tilt = read_rows(TILT, "15 deg Tilt Hexa")
    xy_chart(normal, tilt)
    line_chart(normal, tilt)
    summaries = [summarize(normal, "Normal Hexa"), summarize(tilt, "15 deg Tilt Hexa")]
    write_csv(DIR / f"{RUN}_quality_summary.csv", summaries)
    method = f"""# pymavlink AUTO Mission 10 m Square Simulation

## Method

- A MAVLink AUTO mission was uploaded directly from pymavlink.
- Mission contents: HOME, TAKEOFF, 10 m square waypoints for 5 laps, LAND.
- To avoid the AUTO takeoff throttle issue in SITL, pymavlink first performed a GUIDED takeoff to 3 m, then switched to AUTO at mission sequence 2.
- Route tracking itself was performed by AUTO mission waypoints, not by GUIDED position streaming.
- Expected route is the black 10 m square shown in the XY graph.
- XY graph is cropped to -2 m to 12 m in both axes so unrelated unused space is not shown.

## Tuning changes used for stable completion

- `AUTO_OPTIONS 3`: allow AUTO arming and takeoff without RC throttle.
- `WPNAV_SPD 2.0`: increased waypoint speed for completing 5 laps in a practical time.
- `WPNAV_ACC 2.5`, `WPNAV_ACC_CNR 2.5`: increased waypoint acceleration/cornering authority.
- `WPNAV_RADIUS_M 1.5`: relaxed waypoint acceptance radius for stable 10 m square progression.
- Mission item acceptance radius was also set to 1.5 m.
- Tilt Lua remained the square10m tuned profile with `HGAIN = 5.0`.

## Results

| Vehicle | Route WPs seen | Mean best WP error [m] | Max best WP error [m] | Max roll/pitch [deg] | Altitude range [m] |
|---|---:|---:|---:|---:|---:|
| Normal Hexa | {summaries[0]['route_waypoints_seen_count']} / 20 | {summaries[0]['mean_best_waypoint_error_m']:.3f} | {summaries[0]['max_best_waypoint_error_m']:.3f} | {summaries[0]['max_abs_roll_pitch_deg']:.3f} | {summaries[0]['alt_min_m']:.3f} - {summaries[0]['alt_max_m']:.3f} |
| 15 deg Tilt Hexa | {summaries[1]['route_waypoints_seen_count']} / 20 | {summaries[1]['mean_best_waypoint_error_m']:.3f} | {summaries[1]['max_best_waypoint_error_m']:.3f} | {summaries[1]['max_abs_roll_pitch_deg']:.3f} | {summaries[1]['alt_min_m']:.3f} - {summaries[1]['alt_max_m']:.3f} |

## Interpretation

Both vehicles followed the same pymavlink-uploaded AUTO mission route over the 10 m square area. The normal Hexa required larger attitude changes to move between waypoints. The 15 deg Tilt Hexa kept roll/pitch almost zero while still following the route, which is consistent with horizontal thrust being generated by the tilted rotor arrangement instead of body tilt.

The final LAND command was not used as the evaluation endpoint; the comparison is based on the 20 route waypoints from sequence 2 to sequence 21.
"""
    (DIR / f"{RUN}_method_and_tuning.md").write_text(method, encoding="utf-8")
    print(DIR)
    for row in summaries:
        print(row)


if __name__ == "__main__":
    main()

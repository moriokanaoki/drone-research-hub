from __future__ import annotations

import csv
import html
import math
import os
from pathlib import Path


IN_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_square5_compare")
OUT_DIR = IN_DIR
SIDE_M = float(os.environ.get("SIDE_M", "1.0"))
SEGMENT_S = float(os.environ.get("SEGMENT_S", "7.0"))
RUN_LABEL = os.environ.get("RUN_LABEL", f"square5_{SIDE_M:g}m")
NORMAL = IN_DIR / f"normal_hexa_{RUN_LABEL}.csv"
TILT = IN_DIR / f"tilt15_hexa_{RUN_LABEL}.csv"


def num(v):
    if v == "" or v is None:
        return float("nan")
    return float(v)


def read_rows(path, label):
    rows = []
    with path.open(newline="", encoding="utf-8") as fp:
        for raw in csv.DictReader(fp):
            row = {
                "vehicle": label,
                "t": num(raw["t"]),
                "phase": raw["phase"],
                "lap": int(float(raw["lap"])),
                "side": int(float(raw["side"])),
                "x": num(raw["x"]),
                "y": num(raw["y"]),
                "alt": num(raw["alt"]),
                "target_x": num(raw["target_x"]),
                "target_y": num(raw["target_y"]),
                "target_alt": num(raw["target_alt"]),
                "roll_deg": num(raw["roll_deg"]),
                "pitch_deg": num(raw["pitch_deg"]),
                "yaw_deg": num(raw["yaw_deg"]),
                "home_err": num(raw["home_err"]),
                "target_err": num(raw["target_err"]),
                "abs_roll_pitch_deg": num(raw["abs_roll_pitch_deg"]),
            }
            rows.append(row)
    home_x = rows[0]["target_x"]
    home_y = rows[0]["target_y"]
    for r in rows:
        r["x_rel"] = r["x"] - home_x
        r["y_rel"] = r["y"] - home_y
        r["target_x_rel"] = r["target_x"] - home_x
        r["target_y_rel"] = r["target_y"] - home_y
    return rows


def finite(vals):
    return [v for v in vals if isinstance(v, (int, float)) and math.isfinite(v)]


def decimate(rows, max_points=1300):
    if len(rows) <= max_points:
        return rows
    step = math.ceil(len(rows) / max_points)
    return rows[::step]


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows, label, source):
    target_err = finite([r["target_err"] for r in rows])
    rp = finite([r["abs_roll_pitch_deg"] for r in rows])
    alt = finite([r["alt"] for r in rows])
    times = finite([r["t"] for r in rows])
    square_rows = [r for r in rows if r["phase"].startswith("square") or r["phase"].startswith("lap_")]
    square_err = finite([r["target_err"] for r in square_rows])
    return {
        "vehicle": label,
        "source_file": str(source),
        "samples": len(rows),
        "duration_s": max(times) - min(times),
        "max_target_error_m": max(target_err),
        "mean_target_error_m": sum(target_err) / len(target_err),
        "square_only_mean_target_error_m": sum(square_err) / len(square_err),
        "max_abs_roll_pitch_deg": max(rp),
        "final_home_error_m": rows[-1]["home_err"],
        "alt_min_m": min(alt),
        "alt_max_m": max(alt),
    }


def base_svg(width, height, title, subtitle, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="32" y="34" font-family="Arial, sans-serif" font-size="22" font-weight="700" fill="#111827">{html.escape(title)}</text>
  <text x="32" y="58" font-family="Arial, sans-serif" font-size="13" fill="#4b5563">{html.escape(subtitle)}</text>
  {body}
</svg>
'''


def poly(points, color, width=2, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}"{dash_attr} points="{pts}"/>'


def xy_chart(normal, tilt):
    width, height = 920, 760
    left, right, top, bottom = 82, 40, 88, 78
    plot_w = width - left - right
    plot_h = height - top - bottom
    vals = []
    for rows in (normal, tilt):
        for key in ("x_rel", "y_rel", "target_x_rel", "target_y_rel"):
            vals.extend([r[key] for r in rows])
    limit = max(abs(min(vals)), abs(max(vals)), 1.0) * 1.12

    def xp(x):
        return left + (x + limit) / (2 * limit) * plot_w

    def yp(y):
        return top + (limit - y) / (2 * limit) * plot_h

    parts = []
    for i in range(-4, 5):
        v = limit * i / 4
        parts.append(f'<line x1="{xp(v):.1f}" y1="{top}" x2="{xp(v):.1f}" y2="{height-bottom}" stroke="#e5e7eb"/>')
        parts.append(f'<line x1="{left}" y1="{yp(v):.1f}" x2="{width-right}" y2="{yp(v):.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{xp(v):.1f}" y="{height-bottom+22}" font-family="Arial" font-size="11" text-anchor="middle" fill="#4b5563">{v:.1f}</text>')
        parts.append(f'<text x="{left-10}" y="{yp(v)+4:.1f}" font-family="Arial" font-size="11" text-anchor="end" fill="#4b5563">{v:.1f}</text>')
    parts.append(f'<line x1="{xp(0):.1f}" y1="{top}" x2="{xp(0):.1f}" y2="{height-bottom}" stroke="#9ca3af"/>')
    parts.append(f'<line x1="{left}" y1="{yp(0):.1f}" x2="{width-right}" y2="{yp(0):.1f}" stroke="#9ca3af"/>')

    target_corners = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
    parts.append(poly([(xp(x), yp(y)) for x, y in target_corners], "#111827", 2.5, "8 6"))
    parts.append(poly([(xp(r["x_rel"]), yp(r["y_rel"])) for r in decimate(normal)], "#2563eb", 2.0))
    parts.append(poly([(xp(r["x_rel"]), yp(r["y_rel"])) for r in decimate(tilt)], "#dc2626", 2.0))

    for rows, color in [(normal, "#2563eb"), (tilt, "#dc2626")]:
        parts.append(f'<circle cx="{xp(rows[0]["x_rel"]):.1f}" cy="{yp(rows[0]["y_rel"]):.1f}" r="5" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
        parts.append(f'<rect x="{xp(rows[-1]["x_rel"])-5:.1f}" y="{yp(rows[-1]["y_rel"])-5:.1f}" width="10" height="10" fill="{color}" stroke="#fff" stroke-width="1.5"/>')

    parts.append(f'<rect x="{width-272}" y="94" width="230" height="112" rx="6" fill="#ffffff" stroke="#d1d5db"/>')
    legend = [
        ("#111827", "Target square", "8 6"),
        ("#2563eb", "Normal Hexa", None),
        ("#dc2626", "15 deg Tilt Hexa", None),
    ]
    for i, (color, label, dash) in enumerate(legend):
        y = 120 + i * 26
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{width-252}" y1="{y}" x2="{width-207}" y2="{y}" stroke="{color}" stroke-width="3"{dash_attr}/>')
        parts.append(f'<text x="{width-196}" y="{y+5}" font-family="Arial" font-size="14" fill="#111827">{label}</text>')
    parts.append(f'<text x="{width-252}" y="195" font-family="Arial" font-size="12" fill="#374151">circle=start, square=end</text>')
    parts.append(f'<text x="{width/2}" y="{height-28}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">relative x [m]</text>')
    parts.append(f'<text x="26" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 26 {height/2})">relative y [m]</text>')
    (OUT_DIR / f"{RUN_LABEL}_xy_trajectory_comparison.svg").write_text(
        base_svg(width, height, "Square-Path Tracking: Top View", f"Takeoff -> {SIDE_M:g} m square x 5 laps -> landing command sequence", "\n  ".join(parts)),
        encoding="utf-8",
    )


def line_chart(rows_a, rows_b, key, filename, title, ylabel):
    width, height = 1000, 540
    left, right, top, bottom = 82, 34, 84, 70
    values = finite([r[key] for r in rows_a + rows_b])
    times = finite([r["t"] for r in rows_a + rows_b])
    x0, x1 = min(times), max(times)
    y0, y1 = min(values), max(values)
    if y0 == y1:
        y1 += 1
    margin = (y1 - y0) * 0.08
    y0 -= margin
    y1 += margin

    def xp(t):
        return left + (t - x0) / (x1 - x0) * (width - left - right)

    def yp(v):
        return height - bottom - (v - y0) / (y1 - y0) * (height - top - bottom)

    parts = []
    for i in range(6):
        v = y0 + (y1 - y0) * i / 5
        parts.append(f'<line x1="{left}" y1="{yp(v):.1f}" x2="{width-right}" y2="{yp(v):.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left-10}" y="{yp(v)+4:.1f}" font-family="Arial" font-size="12" text-anchor="end" fill="#374151">{v:.2f}</text>')
    for i in range(7):
        t = x0 + (x1 - x0) * i / 6
        parts.append(f'<text x="{xp(t):.1f}" y="{height-bottom+23}" font-family="Arial" font-size="12" text-anchor="middle" fill="#374151">{t:.0f}</text>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#374151"/>')
    parts.append(f'<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#374151"/>')
    parts.append(poly([(xp(r["t"]), yp(r[key])) for r in decimate(rows_a)], "#2563eb", 2.0))
    parts.append(poly([(xp(r["t"]), yp(r[key])) for r in decimate(rows_b)], "#dc2626", 2.0))
    parts.append(f'<rect x="742" y="92" width="220" height="66" rx="6" fill="#ffffff" stroke="#d1d5db"/>')
    parts.append(f'<line x1="762" y1="116" x2="807" y2="116" stroke="#2563eb" stroke-width="3"/>')
    parts.append(f'<text x="818" y="121" font-family="Arial" font-size="14" fill="#111827">Normal Hexa</text>')
    parts.append(f'<line x1="762" y1="141" x2="807" y2="141" stroke="#dc2626" stroke-width="3"/>')
    parts.append(f'<text x="818" y="146" font-family="Arial" font-size="14" fill="#111827">15 deg Tilt Hexa</text>')
    parts.append(f'<text x="{width/2}" y="{height-24}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">time [s]</text>')
    parts.append(f'<text x="24" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 24 {height/2})">{html.escape(ylabel)}</text>')
    (OUT_DIR / f"{RUN_LABEL}_{filename}").write_text(base_svg(width, height, title, "Same command sequence and same processing", "\n  ".join(parts)), encoding="utf-8")


def validate(rows, label):
    required = ["t", "x", "y", "target_x", "target_y", "roll_deg", "pitch_deg", "target_err", "abs_roll_pitch_deg"]
    nonfinite = 0
    for key in required:
        nonfinite += sum(1 for r in rows if not math.isfinite(r[key]))
    monotonic = all(b["t"] >= a["t"] for a, b in zip(rows, rows[1:]))
    err_diff = max(abs(math.hypot(r["x"] - r["target_x"], r["y"] - r["target_y"]) - r["target_err"]) for r in rows)
    path_rows = [r for r in rows if r["phase"].startswith("square") or r["phase"].startswith("lap_")]
    laps_seen = sorted(set(r["lap"] for r in path_rows))
    sides_seen = sorted(set(r["side"] for r in path_rows))
    return {
        "vehicle": label,
        "samples": len(rows),
        "t_start_s": rows[0]["t"],
        "t_end_s": rows[-1]["t"],
        "time_monotonic": "yes" if monotonic else "no",
        "non_finite_required_values": nonfinite,
        "max_abs_hypot_position_minus_target_err_m": err_diff,
        "square_laps_seen": " ".join(map(str, laps_seen)),
        "square_sides_seen": " ".join(map(str, sides_seen)),
    }


def main():
    normal = read_rows(NORMAL, "Normal Hexa")
    tilt = read_rows(TILT, "15 deg Tilt Hexa")
    summaries = [summarize(normal, "Normal Hexa", NORMAL), summarize(tilt, "15 deg Tilt Hexa", TILT)]
    fields = list(summaries[0].keys())
    improvement = {
        "vehicle": "Tilt improvement vs Normal",
        "source_file": "computed",
        "samples": "",
        "duration_s": "",
        "max_target_error_m": 1 - summaries[1]["max_target_error_m"] / summaries[0]["max_target_error_m"],
        "mean_target_error_m": 1 - summaries[1]["mean_target_error_m"] / summaries[0]["mean_target_error_m"],
        "square_only_mean_target_error_m": 1 - summaries[1]["square_only_mean_target_error_m"] / summaries[0]["square_only_mean_target_error_m"],
        "max_abs_roll_pitch_deg": 1 - summaries[1]["max_abs_roll_pitch_deg"] / summaries[0]["max_abs_roll_pitch_deg"],
        "final_home_error_m": 1 - summaries[1]["final_home_error_m"] / summaries[0]["final_home_error_m"],
        "alt_min_m": "",
        "alt_max_m": "",
    }
    write_csv(OUT_DIR / f"{RUN_LABEL}_comparison_summary.csv", summaries + [improvement], fields)
    validation = [validate(normal, "Normal Hexa"), validate(tilt, "15 deg Tilt Hexa")]
    write_csv(OUT_DIR / f"{RUN_LABEL}_data_integrity_check.csv", validation, list(validation[0].keys()))
    xy_chart(normal, tilt)
    line_chart(normal, tilt, "target_err", "square5_target_error_time.svg", "Square-Path Target Error", "target error [m]")
    line_chart(normal, tilt, "abs_roll_pitch_deg", "square5_attitude_time.svg", "Square-Path Roll/Pitch Demand", "max(|roll|, |pitch|) [deg]")
    line_chart(normal, tilt, "alt", "square5_altitude_time.svg", "Altitude During Square-Path Test", "altitude [m]")

    method = f"""# Square 5-Lap Comparison Method

## Command sequence

Both models were tested with the same MAVLink `SET_POSITION_TARGET_LOCAL_NED` position command sequence:

1. Takeoff to {1.3:.1f} m.
2. Hold near the takeoff point for {22:.0f} s.
3. Track a {SIDE_M:.1f} m x {SIDE_M:.1f} m square path for {5} laps.
4. Hold the home point, then command LAND.

The square command was generated as a moving target along each side. Each side took {SEGMENT_S:.1f} s, so one lap took {SEGMENT_S * 4:.1f} s.

## Source data

- Normal Hexa: `{NORMAL}`
- 15 deg Tilt Hexa: `{TILT}`

## Computed columns and metrics

- `target_err = sqrt((x - target_x)^2 + (y - target_y)^2)`
- `abs_roll_pitch_deg = max(abs(roll_deg), abs(pitch_deg))`
- XY trajectory is plotted relative to each vehicle's own takeoff/home target.

## Results

| Vehicle | Samples | Max target error [m] | Mean target error [m] | Max roll/pitch [deg] | Final home error before LAND [m] |
|---|---:|---:|---:|---:|---:|
| Normal Hexa | {summaries[0]['samples']} | {summaries[0]['max_target_error_m']:.3f} | {summaries[0]['mean_target_error_m']:.3f} | {summaries[0]['max_abs_roll_pitch_deg']:.3f} | {summaries[0]['final_home_error_m']:.3f} |
| 15 deg Tilt Hexa | {summaries[1]['samples']} | {summaries[1]['max_target_error_m']:.3f} | {summaries[1]['mean_target_error_m']:.3f} | {summaries[1]['max_abs_roll_pitch_deg']:.3f} | {summaries[1]['final_home_error_m']:.3f} |

## Data integrity

- Time monotonicity: Normal={validation[0]['time_monotonic']}, Tilt={validation[1]['time_monotonic']}
- Non-finite required values: Normal={validation[0]['non_finite_required_values']}, Tilt={validation[1]['non_finite_required_values']}
- Maximum mismatch between recomputed target error and logged `target_err`:
  - Normal: {validation[0]['max_abs_hypot_position_minus_target_err_m']:.6f} m
  - Tilt: {validation[1]['max_abs_hypot_position_minus_target_err_m']:.6f} m

## Interpretation

Under the same square-path command, the 15 deg tilted Hexa required much smaller roll/pitch angles than the normal Hexa. This is consistent with the tilted rotors producing horizontal force components without requiring the aircraft body to lean as much.

The tilted Hexa still shows corner lag and overshoot. This likely comes from the current Lua/6DoF horizontal thrust allocation and position-controller tuning: the body remains level, but the horizontal thrust response is not yet tuned for sharp corner braking and direction changes. The normal Hexa showed larger path excursions because it relies on attitude tilt to create horizontal acceleration, and the existing normal model/tuning drifted significantly during the square command.
"""
    (OUT_DIR / f"{RUN_LABEL}_processing_method_and_discussion.md").write_text(method, encoding="utf-8")
    print(OUT_DIR)
    print(f"normal max target error {summaries[0]['max_target_error_m']:.6f}, max attitude {summaries[0]['max_abs_roll_pitch_deg']:.6f}")
    print(f"tilt max target error {summaries[1]['max_target_error_m']:.6f}, max attitude {summaries[1]['max_abs_roll_pitch_deg']:.6f}")


if __name__ == "__main__":
    main()

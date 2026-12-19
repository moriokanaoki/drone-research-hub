from __future__ import annotations

import csv
import html
import math
import shutil
from pathlib import Path


NORMAL_SRC = Path("/home/nokimo/normal_hexa_eval/normal_hexa_3min_hover.csv")
TILT_SRC = Path("/home/nokimo/tilt15_eval/tilt15_hexa_3min_hover.csv")
OUT_DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_comparison_data")


def fnum(value: str) -> float:
    if value is None or value == "":
        return float("nan")
    return float(value)


def read_log(path: Path, label: str) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    with path.open(newline="", encoding="utf-8") as fp:
        reader = csv.DictReader(fp)
        for raw in reader:
            roll = fnum(raw["roll_deg"])
            pitch = fnum(raw["pitch_deg"])
            home_err = fnum(raw["home_err"])
            row = {
                "vehicle": label,
                "t_s": fnum(raw["t"]),
                "phase": raw["phase"],
                "x_m": fnum(raw["x"]),
                "y_m": fnum(raw["y"]),
                "alt_m": fnum(raw["alt"]),
                "roll_deg": roll,
                "pitch_deg": pitch,
                "yaw_deg": fnum(raw["yaw_deg"]),
                "home_err_m": home_err,
                "target_err_m": fnum(raw["target_err"]),
                "abs_roll_pitch_deg": max(abs(roll), abs(pitch)),
            }
            rows.append(row)
    return rows


def finite(values):
    return [v for v in values if isinstance(v, (int, float)) and math.isfinite(v)]


def summarize(rows: list[dict[str, float | str]], label: str) -> dict[str, float | str]:
    times = finite([r["t_s"] for r in rows])
    home = finite([r["home_err_m"] for r in rows])
    att = finite([r["abs_roll_pitch_deg"] for r in rows])
    alt = finite([r["alt_m"] for r in rows])
    return {
        "vehicle": label,
        "source_file": str(NORMAL_SRC if label.startswith("Normal") else TILT_SRC),
        "samples": len(rows),
        "duration_s": max(times) - min(times),
        "max_position_error_m": max(home),
        "final_position_error_m": home[-1],
        "max_abs_roll_pitch_deg": max(att),
        "alt_min_m": min(alt),
        "alt_max_m": max(alt),
    }


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]):
    with path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def scale(values, lo_px, hi_px, pad=0.0):
    vals = finite(values)
    lo, hi = min(vals), max(vals)
    if lo == hi:
        lo -= 1
        hi += 1
    span = hi - lo
    lo -= span * pad
    hi += span * pad

    def fn(v):
        return lo_px + (v - lo) / (hi - lo) * (hi_px - lo_px)

    return fn, lo, hi


def decimate(rows, max_points=900):
    if len(rows) <= max_points:
        return rows
    step = math.ceil(len(rows) / max_points)
    return rows[::step]


def polyline(points, color, width=2.0):
    escaped = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}" points="{escaped}" />'


def base_svg(width, height, title, subtitle, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="32" y="34" font-family="Arial, sans-serif" font-size="22" font-weight="700" fill="#1f2937">{html.escape(title)}</text>
  <text x="32" y="58" font-family="Arial, sans-serif" font-size="13" fill="#4b5563">{html.escape(subtitle)}</text>
  {body}
</svg>
'''


def line_chart(path, normal_rows, tilt_rows, y_key, title, y_label, colors=("#2563eb", "#dc2626")):
    width, height = 1000, 560
    left, right, top, bottom = 82, 32, 88, 72
    all_rows = normal_rows + tilt_rows
    x_map, x_lo, x_hi = scale([r["t_s"] for r in all_rows], left, width - right)
    y_map_raw, y_lo, y_hi = scale([r[y_key] for r in all_rows], height - bottom, top, pad=0.08)
    ticks = []
    for i in range(6):
        yv = y_lo + (y_hi - y_lo) * i / 5
        yp = y_map_raw(yv)
        ticks.append(f'<line x1="{left}" y1="{yp:.1f}" x2="{width-right}" y2="{yp:.1f}" stroke="#e5e7eb"/>')
        ticks.append(f'<text x="{left-12}" y="{yp+4:.1f}" font-family="Arial" font-size="12" text-anchor="end" fill="#374151">{yv:.2f}</text>')
    xticks = []
    for i in range(7):
        xv = x_lo + (x_hi - x_lo) * i / 6
        xp = x_map(xv)
        xticks.append(f'<line x1="{xp:.1f}" y1="{height-bottom}" x2="{xp:.1f}" y2="{height-bottom+6}" stroke="#6b7280"/>')
        xticks.append(f'<text x="{xp:.1f}" y="{height-bottom+24}" font-family="Arial" font-size="12" text-anchor="middle" fill="#374151">{xv:.0f}</text>')
    npts = [(x_map(r["t_s"]), y_map_raw(r[y_key])) for r in decimate(normal_rows)]
    tpts = [(x_map(r["t_s"]), y_map_raw(r[y_key])) for r in decimate(tilt_rows)]
    body = "\n  ".join(ticks + xticks) + f'''
  <line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#374151"/>
  <line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#374151"/>
  {polyline(npts, colors[0], 2.2)}
  {polyline(tpts, colors[1], 2.2)}
  <text x="{width/2}" y="{height-24}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">Time [s]</text>
  <text x="24" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 24 {height/2})">{html.escape(y_label)}</text>
  <rect x="740" y="92" width="220" height="66" rx="6" fill="#ffffff" stroke="#d1d5db"/>
  <line x1="760" y1="115" x2="805" y2="115" stroke="{colors[0]}" stroke-width="3"/>
  <text x="816" y="120" font-family="Arial" font-size="14" fill="#111827">Normal Hexa</text>
  <line x1="760" y1="140" x2="805" y2="140" stroke="{colors[1]}" stroke-width="3"/>
  <text x="816" y="145" font-family="Arial" font-size="14" fill="#111827">15 deg Tilt Hexa</text>
'''
    path.write_text(base_svg(width, height, title, "Source: 3-minute Gazebo/SITL hover logs", body), encoding="utf-8")


def bar_chart(path, summaries, metric_key, title, unit):
    width, height = 820, 500
    left, right, top, bottom = 86, 48, 88, 76
    max_v = max(s[metric_key] for s in summaries) * 1.15
    colors = ["#2563eb", "#dc2626"]
    labels = ["Normal Hexa", "15 deg Tilt Hexa"]
    body_parts = []
    for i in range(6):
        v = max_v * i / 5
        y = height - bottom - (v / max_v) * (height - top - bottom)
        body_parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        body_parts.append(f'<text x="{left-12}" y="{y+4:.1f}" font-family="Arial" font-size="12" text-anchor="end" fill="#374151">{v:.2f}</text>')
    bar_w = 160
    for i, s in enumerate(summaries):
        cx = left + 180 + i * 250
        val = s[metric_key]
        y = height - bottom - (val / max_v) * (height - top - bottom)
        body_parts.append(f'<rect x="{cx-bar_w/2:.1f}" y="{y:.1f}" width="{bar_w}" height="{height-bottom-y:.1f}" fill="{colors[i]}" rx="4"/>')
        body_parts.append(f'<text x="{cx}" y="{y-12:.1f}" font-family="Arial" font-size="19" font-weight="700" text-anchor="middle" fill="#111827">{val:.3f}</text>')
        body_parts.append(f'<text x="{cx}" y="{height-bottom+28}" font-family="Arial" font-size="15" text-anchor="middle" fill="#111827">{labels[i]}</text>')
    if len(summaries) == 2:
        reduction = (1 - summaries[1][metric_key] / summaries[0][metric_key]) * 100
        body_parts.append(f'<text x="{width/2}" y="{top-18}" font-family="Arial" font-size="16" font-weight="700" text-anchor="middle" fill="#047857">Tilt reduced by {reduction:.1f}%</text>')
    body_parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#374151"/>')
    body_parts.append(f'<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#374151"/>')
    body_parts.append(f'<text x="24" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 24 {height/2})">{html.escape(unit)}</text>')
    path.write_text(base_svg(width, height, title, "Computed directly from source CSV logs", "\n  ".join(body_parts)), encoding="utf-8")


def xy_trajectory_chart(path, normal_rows, tilt_rows):
    width, height = 780, 780
    left, right, top, bottom = 86, 42, 92, 82
    plot_w = width - left - right
    plot_h = height - top - bottom
    all_x = [r["x_m"] for r in normal_rows + tilt_rows]
    all_y = [r["y_m"] for r in normal_rows + tilt_rows]
    vals = finite(all_x + all_y)
    limit = max(abs(min(vals)), abs(max(vals)), 1.0) * 1.10

    def xp(x):
        return left + (x + limit) / (2 * limit) * plot_w

    def yp(y):
        return top + (limit - y) / (2 * limit) * plot_h

    parts = []
    for i in range(-4, 5):
        v = limit * i / 4
        x = xp(v)
        y = yp(v)
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{height-bottom}" stroke="#e5e7eb"/>')
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{x:.1f}" y="{height-bottom+22}" font-family="Arial" font-size="11" text-anchor="middle" fill="#4b5563">{v:.1f}</text>')
        parts.append(f'<text x="{left-12}" y="{y+4:.1f}" font-family="Arial" font-size="11" text-anchor="end" fill="#4b5563">{v:.1f}</text>')

    parts.append(f'<line x1="{xp(0):.1f}" y1="{top}" x2="{xp(0):.1f}" y2="{height-bottom}" stroke="#9ca3af" stroke-width="1.3"/>')
    parts.append(f'<line x1="{left}" y1="{yp(0):.1f}" x2="{width-right}" y2="{yp(0):.1f}" stroke="#9ca3af" stroke-width="1.3"/>')
    parts.append(polyline([(xp(r["x_m"]), yp(r["y_m"])) for r in decimate(normal_rows, 1200)], "#2563eb", 2.2))
    parts.append(polyline([(xp(r["x_m"]), yp(r["y_m"])) for r in decimate(tilt_rows, 1200)], "#dc2626", 2.2))

    for rows, color, label, dy in [(normal_rows, "#2563eb", "Normal start/end", -12), (tilt_rows, "#dc2626", "Tilt start/end", 16)]:
        start = rows[0]
        end = rows[-1]
        parts.append(f'<circle cx="{xp(start["x_m"]):.1f}" cy="{yp(start["y_m"]):.1f}" r="5" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
        parts.append(f'<rect x="{xp(end["x_m"])-5:.1f}" y="{yp(end["y_m"])-5:.1f}" width="10" height="10" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
        parts.append(f'<text x="{xp(end["x_m"])+10:.1f}" y="{yp(end["y_m"])+dy:.1f}" font-family="Arial" font-size="11" fill="{color}">{label}</text>')

    parts.append(f'<rect x="{width-252}" y="96" width="210" height="88" rx="6" fill="#ffffff" stroke="#d1d5db"/>')
    parts.append(f'<line x1="{width-232}" y1="121" x2="{width-187}" y2="121" stroke="#2563eb" stroke-width="3"/>')
    parts.append(f'<text x="{width-176}" y="126" font-family="Arial" font-size="14" fill="#111827">Normal Hexa</text>')
    parts.append(f'<line x1="{width-232}" y1="148" x2="{width-187}" y2="148" stroke="#dc2626" stroke-width="3"/>')
    parts.append(f'<text x="{width-176}" y="153" font-family="Arial" font-size="14" fill="#111827">15 deg Tilt Hexa</text>')
    parts.append(f'<circle cx="{width-226}" cy="172" r="5" fill="#111827"/>')
    parts.append(f'<rect x="{width-194}" y="167" width="10" height="10" fill="#111827"/>')
    parts.append(f'<text x="{width-176}" y="176" font-family="Arial" font-size="12" fill="#111827">circle=start, square=end</text>')
    parts.append(f'<text x="{width/2}" y="{height-30}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151">x [m]</text>')
    parts.append(f'<text x="28" y="{height/2}" font-family="Arial" font-size="14" text-anchor="middle" fill="#374151" transform="rotate(-90 28 {height/2})">y [m]</text>')
    path.write_text(base_svg(width, height, "Top View XY Trajectory Comparison", "Same x/y scale, Gazebo/SITL 3-minute hover logs", "\n  ".join(parts)), encoding="utf-8")


def validate_rows(rows, label):
    problems = []
    required = ["t_s", "x_m", "y_m", "alt_m", "roll_deg", "pitch_deg", "home_err_m", "abs_roll_pitch_deg"]
    for key in required:
        missing = sum(1 for r in rows if not math.isfinite(r[key]))
        if missing:
            problems.append(f"{label}: {key} has {missing} non-finite values")
    times = [r["t_s"] for r in rows]
    if any(b < a for a, b in zip(times, times[1:])):
        problems.append(f"{label}: time is not monotonic")
    calc_home = [math.hypot(r["x_m"], r["y_m"]) for r in rows]
    diffs = [abs(c - r["home_err_m"]) for c, r in zip(calc_home, rows)]
    return {
        "label": label,
        "samples": len(rows),
        "t_start_s": times[0],
        "t_end_s": times[-1],
        "time_monotonic": "yes" if not any(b < a for a, b in zip(times, times[1:])) else "no",
        "non_finite_required_values": len(problems),
        "max_abs_hypot_xy_minus_home_err_m": max(diffs),
        "start_x_m": rows[0]["x_m"],
        "start_y_m": rows[0]["y_m"],
        "end_x_m": rows[-1]["x_m"],
        "end_y_m": rows[-1]["y_m"],
    }, problems


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    normal_rows = read_log(NORMAL_SRC, "Normal Hexa")
    tilt_rows = read_log(TILT_SRC, "15 deg Tilt Hexa")
    shutil.copy2(NORMAL_SRC, OUT_DIR / "normal_hexa_3min_hover_source.csv")
    shutil.copy2(TILT_SRC, OUT_DIR / "tilt15_hexa_3min_hover_source.csv")

    processed_fields = [
        "vehicle", "t_s", "phase", "x_m", "y_m", "alt_m", "roll_deg", "pitch_deg",
        "yaw_deg", "home_err_m", "target_err_m", "abs_roll_pitch_deg",
    ]
    write_csv(OUT_DIR / "processed_samples.csv", normal_rows + tilt_rows, processed_fields)

    summaries = [summarize(normal_rows, "Normal Hexa"), summarize(tilt_rows, "15 deg Tilt Hexa")]
    normal, tilt = summaries
    comparison = [
        *summaries,
        {
            "vehicle": "Tilt improvement vs Normal",
            "source_file": "computed",
            "samples": "",
            "duration_s": "",
            "max_position_error_m": 1 - tilt["max_position_error_m"] / normal["max_position_error_m"],
            "final_position_error_m": 1 - tilt["final_position_error_m"] / normal["final_position_error_m"],
            "max_abs_roll_pitch_deg": 1 - tilt["max_abs_roll_pitch_deg"] / normal["max_abs_roll_pitch_deg"],
            "alt_min_m": "",
            "alt_max_m": "",
        },
    ]
    summary_fields = [
        "vehicle", "source_file", "samples", "duration_s", "max_position_error_m",
        "final_position_error_m", "max_abs_roll_pitch_deg", "alt_min_m", "alt_max_m",
    ]
    write_csv(OUT_DIR / "comparison_summary.csv", comparison, summary_fields)

    line_chart(
        OUT_DIR / "position_error_time.svg",
        normal_rows,
        tilt_rows,
        "home_err_m",
        "Position Error from Takeoff Point",
        "home_err [m]",
    )
    line_chart(
        OUT_DIR / "attitude_abs_time.svg",
        normal_rows,
        tilt_rows,
        "abs_roll_pitch_deg",
        "Maximum Absolute Roll/Pitch Angle",
        "max(|roll|, |pitch|) [deg]",
    )
    bar_chart(
        OUT_DIR / "bar_max_position_error.svg",
        summaries,
        "max_position_error_m",
        "Maximum Position Error Comparison",
        "max position error [m]",
    )
    bar_chart(
        OUT_DIR / "bar_max_attitude.svg",
        summaries,
        "max_abs_roll_pitch_deg",
        "Maximum Roll/Pitch Comparison",
        "max absolute roll/pitch [deg]",
    )
    xy_trajectory_chart(OUT_DIR / "xy_trajectory_top_view.svg", normal_rows, tilt_rows)

    normal_check, normal_problems = validate_rows(normal_rows, "Normal Hexa")
    tilt_check, tilt_problems = validate_rows(tilt_rows, "15 deg Tilt Hexa")
    validation_fields = [
        "label", "samples", "t_start_s", "t_end_s", "time_monotonic",
        "non_finite_required_values", "max_abs_hypot_xy_minus_home_err_m",
        "start_x_m", "start_y_m", "end_x_m", "end_y_m",
    ]
    write_csv(OUT_DIR / "data_integrity_check.csv", [normal_check, tilt_check], validation_fields)

    method = f"""# Hexa Comparison Data Processing

## Source logs

- Normal Hexa: `{NORMAL_SRC}`
- 15 deg Tilt Hexa: `{TILT_SRC}`

Copies of these source logs are included in this folder:

- `normal_hexa_3min_hover_source.csv`
- `tilt15_hexa_3min_hover_source.csv`

## Columns used

- `home_err`: horizontal distance from takeoff point, in meters. This is used as position error.
- `roll_deg`: roll angle, in degrees.
- `pitch_deg`: pitch angle, in degrees.
- `t`: elapsed time, in seconds.

## Processing

For every CSV row:

1. Position error was read directly from `home_err`.
2. Attitude error indicator was computed as `max(abs(roll_deg), abs(pitch_deg))`.
3. The maximum of each indicator over the full 3-minute log was computed.

## Results

| Vehicle | Samples | Duration [s] | Max position error [m] | Max roll/pitch [deg] |
|---|---:|---:|---:|---:|
| Normal Hexa | {normal['samples']} | {normal['duration_s']:.2f} | {normal['max_position_error_m']:.3f} | {normal['max_abs_roll_pitch_deg']:.3f} |
| 15 deg Tilt Hexa | {tilt['samples']} | {tilt['duration_s']:.2f} | {tilt['max_position_error_m']:.3f} | {tilt['max_abs_roll_pitch_deg']:.3f} |

## Improvement ratios

- Max position error reduction: {(1 - tilt['max_position_error_m'] / normal['max_position_error_m']) * 100:.1f} %
- Max roll/pitch reduction: {(1 - tilt['max_abs_roll_pitch_deg'] / normal['max_abs_roll_pitch_deg']) * 100:.1f} %

## Notes

These are exact recalculations from the saved Gazebo/SITL CSV logs for this test condition. They are not real-flight measurements and should be described as simulation results.

## Data integrity checks

- Required numeric columns checked: `t`, `x`, `y`, `alt`, `roll_deg`, `pitch_deg`, `home_err`.
- Time monotonicity was checked for both logs.
- `sqrt(x^2 + y^2)` was compared with `home_err`.
- Maximum mismatch between `sqrt(x^2 + y^2)` and `home_err`:
  - Normal Hexa: {normal_check['max_abs_hypot_xy_minus_home_err_m']:.6f} m
  - 15 deg Tilt Hexa: {tilt_check['max_abs_hypot_xy_minus_home_err_m']:.6f} m
- Non-finite required values:
  - Normal Hexa: {normal_check['non_finite_required_values']}
  - 15 deg Tilt Hexa: {tilt_check['non_finite_required_values']}
"""
    (OUT_DIR / "processing_method.md").write_text(method, encoding="utf-8")
    if normal_problems or tilt_problems:
        (OUT_DIR / "data_integrity_warnings.txt").write_text("\n".join(normal_problems + tilt_problems), encoding="utf-8")
    print(OUT_DIR)
    print(f"normal max home_err={normal['max_position_error_m']:.6f}, max attitude={normal['max_abs_roll_pitch_deg']:.6f}")
    print(f"tilt max home_err={tilt['max_position_error_m']:.6f}, max attitude={tilt['max_abs_roll_pitch_deg']:.6f}")


if __name__ == "__main__":
    main()

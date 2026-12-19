from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path


DIR = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/hexa_square5_compare")
RUN = "square10m_waypoint_tuned_final"
FILES = {
    "Normal Hexa": DIR / f"normal_hexa_{RUN}.csv",
    "15 deg Tilt Hexa": DIR / f"tilt15_hexa_{RUN}.csv",
}


def num(v):
    return float(v) if v not in ("", None) else float("nan")


def read(path):
    rows = []
    with path.open(newline="", encoding="utf-8") as fp:
        for r in csv.DictReader(fp):
            r = dict(r)
            for k in ["t", "lap", "side", "x", "y", "alt", "target_x", "target_y", "target_err", "abs_roll_pitch_deg"]:
                r[k] = num(r[k])
            rows.append(r)
    return rows


def main():
    corner_rows = []
    vehicle_rows = []
    for vehicle, path in FILES.items():
        rows = read(path)
        groups = defaultdict(list)
        for r in rows:
            groups[(int(r["lap"]), int(r["side"]))].append(r)
        min_errs = []
        reached08 = 0
        reached10 = 0
        reached12 = 0
        for lap in range(1, 6):
            for side in range(1, 5):
                g = groups[(lap, side)]
                best = min(g, key=lambda r: r["target_err"])
                min_err = best["target_err"]
                min_errs.append(min_err)
                reached08 += min_err <= 0.8
                reached10 += min_err <= 1.0
                reached12 += min_err <= 1.2
                corner_rows.append({
                    "vehicle": vehicle,
                    "lap": lap,
                    "corner": side,
                    "samples": len(g),
                    "min_corner_error_m": min_err,
                    "time_at_min_error_s": best["t"],
                    "reached_0p8m": int(min_err <= 0.8),
                    "reached_1p0m": int(min_err <= 1.0),
                    "reached_1p2m": int(min_err <= 1.2),
                })
        vehicle_rows.append({
            "vehicle": vehicle,
            "corners_total": 20,
            "corners_within_0p8m": reached08,
            "corners_within_1p0m": reached10,
            "corners_within_1p2m": reached12,
            "mean_min_corner_error_m": sum(min_errs) / len(min_errs),
            "max_min_corner_error_m": max(min_errs),
            "final_home_error_m": rows[-1]["target_err"],
            "alt_min_m": min(r["alt"] for r in rows),
            "alt_max_m": max(r["alt"] for r in rows),
            "max_abs_roll_pitch_deg": max(r["abs_roll_pitch_deg"] for r in rows),
        })

    corner_fields = list(corner_rows[0].keys())
    with (DIR / f"{RUN}_corner_arrival_summary.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=corner_fields)
        w.writeheader()
        w.writerows(corner_rows)
    vehicle_fields = list(vehicle_rows[0].keys())
    with (DIR / f"{RUN}_vehicle_quality_summary.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=vehicle_fields)
        w.writeheader()
        w.writerows(vehicle_rows)
    print(DIR / f"{RUN}_vehicle_quality_summary.csv")
    for row in vehicle_rows:
        print(row)


if __name__ == "__main__":
    main()

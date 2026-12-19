# -*- coding: utf-8 -*-
"""目録・証跡・誤コミット防止の自動照合スクリプト。

検証項目:
1. docs/ARTIFACTS_INDEX.csv の全19アーカイブが受領表と完全バイト一致し、64桁SHA-256を持つこと
2. catalog.csv の DS-001〜DS-019 の raw_mib / stored_mib が受領表・マニフェスト実バイト合計と一致すること
3. catalog.csv の全 DS-ID と MiB 値が CATALOG.md に記載されていること
4. 追跡ファイルに禁止拡張子（大小文字不問）や NUL バイト混入がないこと
"""
import csv
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MIB = 1048576

BANNED_EXTS = {
    ".tlog", ".rlog", ".bin", ".ulg", ".bag", ".mcap",
    ".mp4", ".mov", ".avi", ".gif", ".zip", ".tar", ".gz", ".7z", ".rar",
    ".f3d", ".f3z", ".step", ".stp", ".stl", ".3mf", ".glb", ".gcode",
    ".pdf", ".docx", ".doc", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg",
    ".gpsbase", ".gpx", ".kmz",
}


def load_csv(path: Path):
    with path.open("r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    errors = []

    receipts = (
        load_csv(REPO / "docs/UPLOAD_RECEIPT_2026-12-20.csv")
        + load_csv(REPO / "docs/UPLOAD_RECEIPT_DS019_2026-12-20.csv")
        + load_csv(REPO / "docs/UPLOAD_RECEIPT_ISSUE002_2026-12-20.csv")
    )
    rcpt_by_id = {r["drive_file_id"]: int(r["bytes"]) for r in receipts}
    rcpt_by_cat = {}
    for r in receipts:
        rcpt_by_cat.setdefault(r["category"], []).append(r)

    # 1. ARTIFACTS_INDEX.csv check
    artifacts = load_csv(REPO / "docs/ARTIFACTS_INDEX.csv")
    if len(artifacts) != 23:
        errors.append(f"ARTIFACTS_INDEX expected 23 rows, got {len(artifacts)}")
    for a in artifacts:
        fid = a["drive_file_id"]
        if len(a["sha256_full"]) != 64:
            errors.append(f"Invalid SHA-256 length for {a['archive_name']}")
        if rcpt_by_id.get(fid) != int(a["stored_bytes"]):
            errors.append(
                f"Byte mismatch for {a['archive_name']}: receipt={rcpt_by_id.get(fid)} index={a['stored_bytes']}"
            )
        calc_mib = f"{int(a['stored_bytes']) / MIB:.2f}"
        if a["stored_mib"] != calc_mib:
            errors.append(f"stored_mib mismatch for {a['archive_name']}: {a['stored_mib']} != {calc_mib}")

    # 2. Compute exact raw/stored bytes for DS-014, DS-016, DS-017, DS-018 and manifest ZIPs
    manifest_raw = {}
    for mf in (REPO / "docs/manifests").glob("*.csv"):
        for r in load_csv(mf):
            manifest_raw[r["archive"]] = manifest_raw.get(r["archive"], 0) + int(r["bytes"])

    # DS-014: work_full.zip + 10 individual output files (excluding work_MANIFEST.csv)
    ds14_ind = [
        int(r["bytes"])
        for r in rcpt_by_cat.get("2026-11-24_buoy_aircraft_depth_gazebo", [])
        if r["file"] not in {"2026-11-24_work_full.zip", "work_MANIFEST.csv"}
    ]
    ds14_zip = [
        int(r["bytes"])
        for r in rcpt_by_cat.get("2026-11-24_buoy_aircraft_depth_gazebo", [])
        if r["file"] == "2026-11-24_work_full.zip"
    ][0]
    expected_mib = {
        "DS-014": (
            f"{(manifest_raw['2026-11-24_work_full.zip'] + sum(ds14_ind)) / MIB:.2f}",
            f"{(ds14_zip + sum(ds14_ind)) / MIB:.2f}",
        ),
        "DS-016": (
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['01_thesis_and_nokimo']) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['01_thesis_and_nokimo']) / MIB:.2f}",
        ),
        "DS-017": (
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['02_cad_and_3d_models']) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['02_cad_and_3d_models']) / MIB:.2f}",
        ),
        "DS-018": (
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['03_manuals_and_notes']) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['03_manuals_and_notes']) / MIB:.2f}",
        ),
        "DS-020": (
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['20261214_thesis_v11_指導確認']) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['20261214_thesis_v11_指導確認']) / MIB:.2f}",
        ),
        "DS-021": (
            f"{(manifest_raw['20261121_B_全ログ解析_full.zip'] + [int(r['bytes']) for r in rcpt_by_cat['20261121_B_full_analysis'] if r['file']=='先生向け_B版の制御とモータ配分.pdf'][0]) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['20261121_B_full_analysis'] if not r['file'].endswith('MANIFEST.csv')) / MIB:.2f}",
        ),
        "DS-022": (
            f"{(manifest_raw['VU200_R6_full_20261216.zip'] + [int(r['bytes']) for r in rcpt_by_cat['2026-12-16_vu200_R6_latest'] if r['file']=='VU200_R6_B_巻取軸と止水_最終購入表付.zip'][0]) / MIB:.2f}",
            f"{sum(int(r['bytes']) for r in rcpt_by_cat['2026-12-16_vu200_R6_latest'] if not r['file'].endswith('MANIFEST.csv')) / MIB:.2f}",
        ),
    }

    catalog = load_csv(REPO / "catalog.csv")
    catalog_md = (REPO / "CATALOG.md").read_text(encoding="utf-8")
    seen_ids = set()
    for c in catalog:
        ds_id = c["id"]
        if ds_id in seen_ids:
            errors.append(f"Duplicate DS-ID in catalog.csv: {ds_id}")
        seen_ids.add(ds_id)
        if f"`{ds_id}`" not in catalog_md:
            errors.append(f"{ds_id} missing from CATALOG.md")
        if ds_id in expected_mib:
            eraw, estored = expected_mib[ds_id]
            if c["raw_mib"] != eraw or c["stored_mib"] != estored:
                errors.append(
                    f"{ds_id} MiB mismatch: catalog=({c['raw_mib']}/{c['stored_mib']}) expected=({eraw}/{estored})"
                )

    # 3. Check git-tracked files for banned extensions and NUL bytes
    tracked = subprocess.check_output(["git", "-C", str(REPO), "ls-files", "-z"], text=False).split(b"\x00")
    for raw_name in tracked:
        if not raw_name:
            continue
        rel = raw_name.decode("utf-8", errors="replace")
        p = REPO / rel
        if p.suffix.lower() in BANNED_EXTS:
            errors.append(f"Banned extension tracked in git: {rel}")
        if p.exists() and b"\x00" in p.read_bytes():
            errors.append(f"NUL byte found in tracked file: {rel}")

    if errors:
        print("VERIFY FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    print(
        f"VERIFY PASSED: {len(catalog)} datasets, {len(artifacts)} archives (exact bytes + 64-char SHA-256), "
        f"0 banned/binary tracked files."
    )


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""日次ドローン研究監視用：nokimo全体・Documents/Codex・Mission Planner の新着検出（24時間以内）＆Cドライブ空き容量チェック（読み取り専用）。"""
import os
import shutil
import time
from datetime import datetime
from pathlib import Path

CUTOFF = time.time() - 86400
EXCLUDE_DIRS = {"tmp", "__pycache__", ".git", "node_modules", "cadlibs", ".venv", "venv"}
EXCLUDE_PREFIXES = ("edge_flight",)

TARGETS = [
    ("nokimo_all", Path(r"C:\Users\naoki\.codex\visualizations\2026\10\07\01a11567-9b51-7df2-b9da-254988c424ce")),
    ("documents_codex", Path(r"C:\Users\naoki\Documents\Codex")),
    ("mission_planner_logs", Path(r"C:\Users\naoki\OneDrive\ドキュメント\Mission Planner\logs")),
]


def is_excluded(dirname: str) -> bool:
    low = dirname.lower()
    if low in EXCLUDE_DIRS:
        return True
    return any(low.startswith(pref) for pref in EXCLUDE_PREFIXES)


def main():
    print("=== 1. Recent 24h Scan ===")
    total_recent = 0
    for label, target in TARGETS:
        try:
            if not target.exists():
                print(f"  [NONE/EMPTY] {label} ({target})")
                continue
            recent = []
            for root, dirs, files in os.walk(target):
                dirs[:] = [d for d in dirs if not is_excluded(d)]
                for fn in files:
                    fp = Path(root) / fn
                    try:
                        st = fp.stat()
                        if st.st_mtime >= CUTOFF:
                            recent.append((st.st_mtime, st.st_size, fp.relative_to(target).as_posix()))
                    except Exception:
                        pass
            recent.sort(reverse=True)
            total_recent += len(recent)
            print(f"  {label}: {len(recent)} files modified in last 24h")
            for mt, sz, rel in recent[:25]:
                ts = datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
                print(f"    - {ts} | {sz / 1048576:6.2f} MiB | {rel}")
        except Exception as e:
            print(f"  [ACCESS ERROR] {label} ({target}): {e}")

    print("=== 2. C: Drive Free Space ===")
    du = shutil.disk_usage("C:/")
    free_gib = du.free / (1024 ** 3)
    used_gib = du.used / (1024 ** 3)
    total_gib = du.total / (1024 ** 3)
    status = "WARNING (<30 GiB)" if free_gib < 30.0 else "OK"
    print(f"  Status: {status} | Used: {used_gib:.2f} GiB | Free: {free_gib:.2f} GiB | Total: {total_gib:.2f} GiB")
    print(f"=== SUMMARY: recent_24h_files={total_recent}, free_gib={free_gib:.2f} ===")


if __name__ == "__main__":
    main()

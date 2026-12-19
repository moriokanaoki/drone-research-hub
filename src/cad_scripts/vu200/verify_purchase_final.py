from pathlib import Path
import os
import runpy
import sys

root = Path(sys.argv[1])
if not hasattr(os, "fchmod") and os.name == "nt":
    os.fchmod = lambda fd, mode: None
simple = len(sys.argv) > 2
book = next(Path("outputs").glob("VU200_*指定分*.xlsx" if simple else "VU200_M6_12*.xlsx"))
last_column = "E" if simple else "M"
header_row = 6 if simple else 9
jobs = (
    ("set_default_font.py", ["--middle", "--print-output", "購入一覧"]),
    ("check_formulas.py", []),
    ("check_worksheet_order.py", []),
    ("check_style.py", ["--middle", "--title", f"購入一覧!B2:{last_column}2", "--gutter", "購入一覧!A",
                        "--print-output", "購入一覧", "--neutral-header", f"購入一覧!B{header_row}:{last_column}{header_row}"]),
)
for script, flags in jobs:
    filename = str(root / script)
    sys.path.insert(0,str(root))
    sys.argv = [filename,str(book),*flags]
    try:
        runpy.run_path(filename,run_name="__main__")
    except SystemExit as exc:
        if exc.code:
            raise


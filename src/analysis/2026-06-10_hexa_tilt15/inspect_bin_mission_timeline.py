from pathlib import Path
from pymavlink import mavutil

LOG = Path("/mnt/c/Users/naoki/OneDrive/ドキュメント/Mission Planner/logs/HEXAROTOR/1/2026-06-29 03-56-23.bin")
OUT = Path("/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/binlog_route_analysis_20260629_035623_full")
OUT.mkdir(parents=True, exist_ok=True)


def t_s(d, t0):
    t = d.get("TimeUS")
    if t is None:
        t = d.get("TimeMS")
        scale = 1e-3
    else:
        scale = 1e-6
    if t is None:
        return None
    return (float(t) - t0) * scale


mlog = mavutil.mavlink_connection(str(LOG), dialect="ardupilotmega", robust_parsing=True)
t0 = None
rows = []
while True:
    msg = mlog.recv_match()
    if msg is None:
        break
    d = msg.to_dict()
    if t0 is None and d.get("TimeUS") is not None:
        t0 = float(d["TimeUS"])
    if t0 is None:
        continue
    typ = msg.get_type()
    if typ == "MODE":
        rows.append((t_s(d, t0), "MODE", str(d)))
    elif typ == "CMD":
        cid = d.get("CId", d.get("Command", d.get("Id")))
        num = d.get("Num", d.get("Seq"))
        lat = d.get("Lat")
        lng = d.get("Lng", d.get("Lon"))
        alt = d.get("Alt")
        rows.append((t_s(d, t0), "CMD", f"Num={num} CId={cid} Lat={lat} Lng={lng} Alt={alt}"))
    elif typ == "MSG":
        msgtxt = d.get("Message", "")
        if any(s in msgtxt for s in ["Mission", "Reached", "Arming", "Disarming", "WP"]):
            rows.append((t_s(d, t0), "MSG", msgtxt))

with (OUT / "mission_timeline.txt").open("w", encoding="utf-8") as f:
    for t, typ, text in rows:
        f.write(f"{t:10.3f} {typ:5s} {text}\n")
print(OUT / "mission_timeline.txt")

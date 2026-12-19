from pathlib import Path
import statistics as st
import json
from pymavlink import mavutil

root = Path(__file__).resolve().parent
folder = max((p.parent.parent for p in root.glob('gps2_5_*/logs/*.BIN')), key=lambda p:p.stat().st_mtime)
trial = json.loads((folder/'result.json').read_text())
rows = trial['global_position']
offset = st.median(row[1]*.001-row[0] for row in rows)
print('boot - wall offset',offset)
link = mavutil.mavlink_connection(str(next((folder/'logs').glob('*.BIN'))))
last = {}
events = []
status = {}
version = []
while (m:=link.recv_msg()) is not None:
    typ=m.get_type()
    if typ=='MSG' and ('ArduCopter' in m.Message or 'EKF' in m.Message):
        version.append(m.Message)
    if typ=='GPS':
        key=f'GPS {m.I} (status,in_use)'
        val=(m.Status,m.U)
    elif typ=='XKFS':
        key=f'EKF core {m.C} (gps,good_to_align,waiting)'
        val=(m.GI,m.GPS_GTA,m.GPS_CHK_WAIT)
    elif typ=='XKF4':
        key=f'EKF core {m.C} solution flags'
        val=m.SS
    else:
        continue
    if last.get(key)!=val:
        events.append([round(m.TimeUS*1.e-6-offset,2),key,val])
        last[key]=val
print('firmware',version[:10])
for row in events:
    print(row)
for phase,end in [('both',30),('sonar_only',49),('sonar_step',68),('both_again',88)]:
    block = [x for x in rows if x[2]==phase and end-5<=x[0]<end]
    if not block:
        continue
    print(phase,len(block),'last5s median N rel home',round((st.median(r[3] for r in block)/1e7+35.363262)*111000,2),'m')

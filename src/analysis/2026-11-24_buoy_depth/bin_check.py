from pathlib import Path
from collections import Counter,defaultdict
from pymavlink import mavutil
import re,json,sys
root=Path('/mnt/c/Users/naoki/.codex/visualizations/2026/10/07/01a11567-9b51-7df2-b9da-254988c424ce/master_thesis_v05/deliverables/supplementary/source_snapshots')
source = Path(sys.argv[1]) if len(sys.argv)>1 else next(root.glob('Q010*.bin'))
link=mavutil.mavlink_connection(str(source))
params={}
fix=Counter()
rc=Counter()
messages=[]
while (m:=link.recv_msg()) is not None:
    k=m.get_type()
    if k=='PARM' and re.fullmatch(r'GPS[12]_(TYPE|RATE_MS)|GPS_(AUTO_SWITCH|PRIMARY)|SERIAL[0-9]_(BAUD|PROTOCOL)|EK3_(AFFINITY|ENABLE|SRC1_(POSXY|POSZ|VELXY|VELZ))|RC_PROTOCOLS|FS_THR_ENABLE|RC_FS_TIMEOUT|RC_OPTIONS|AHRS_EKF_TYPE',m.Name):
        params[m.Name]=m.Value
    if k=='GPS':
        fix[(m.I,m.Status)]+=1
    if k=='RCIN':
        rc[m.C10]+=1
    if k=='MSG' and re.search('GPS|copter|pixhawk|u-blox',m.Message,re.I):
        messages.append(m.Message)
print(json.dumps(dict(params=params,fix_counts=str(fix),rc10=str(rc),messages=messages),indent=2))


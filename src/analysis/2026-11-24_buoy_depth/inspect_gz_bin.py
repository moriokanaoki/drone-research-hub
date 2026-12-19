import sys
from pathlib import Path
from collections import Counter
from pymavlink import mavutil
for fn in sys.argv[1:]:
    conn=mavutil.mavlink_connection(str(fn))
    params={}
    messages=[]
    flags=Counter()
    while (m:=conn.recv_match(type=['PARM','XKFS','XKF4','MSG','GPS','VER'])) is not None:
        kind=m.get_type()
        if kind=='PARM' and m.Name in ('AHRS_EKF_TYPE','EK3_ENABLE','EK2_ENABLE','EK3_SRC1_POSXY','SIM_GPS1_ENABLE','GPS1_TYPE','GPS2_TYPE','AHRS_OPTIONS','SIM_AHRS'): params[m.Name]=m.Value
        if kind=='MSG' and ('AHRS:' in m.Message or 'EKF' in m.Message or 'Glitch' in m.Message): messages.append(m.Message)
        if kind=='GPS':flags[(m.I,m.Status)]+=1
    print(params,flags,messages)

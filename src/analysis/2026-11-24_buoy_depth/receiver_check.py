from pathlib import Path
from contextlib import ExitStack
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json, os, select, socket, subprocess, tempfile, time
from pymavlink.dialects.v20 import ardupilotmega as mav

ROOT = Path(__file__).resolve().parent
BINARY = os.environ.get('ARDUCOPTER_SITL', '/home/nokimo/ardupilot-Copter-4.7.2/build/sitl/bin/arducopter')

def listener(stack):
    sock = stack.enter_context(socket.socket())
    sock.bind(('127.0.0.1', 0))
    sock.listen()
    sock.settimeout(15)
    return sock

def frame(body):
    checksum = 0
    for value in body.encode('ascii'):
        checksum ^= value
    return f'${body}*{checksum:02X}\r\n'.encode('ascii')

def stop(proc):
    proc.terminate()
    try:
        proc.wait(4)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()

def run(gps_type, baud, handover=False):
    folder = Path(tempfile.mkdtemp(prefix=f'gps2_{gps_type}_', dir=ROOT))
    params = {'SERIAL3_PROTOCOL':5, 'SERIAL3_BAUD':230, 'GPS1_TYPE':1,
              'SERIAL4_PROTOCOL':5, 'SERIAL4_BAUD':baud, 'GPS2_TYPE':gps_type,
              'GPS_AUTO_SWITCH':1, 'GPS_PRIMARY':0}
    if handover:
        params.update(LOG_DISARMED=1, EK3_SRC1_POSXY=3)
    (folder/'receiver.parm').write_text(''.join(f'{k} {v}\n' for k,v in params.items()))
    with ExitStack() as stack:
        telemetry, position = listener(stack), listener(stack)
        args = [BINARY,'--model','quad','-I',str(79+gps_type),'--sim-address=127.0.0.1','--wipe',
                '--defaults','receiver.parm','--serial0',f'tcpclient:127.0.0.1:{telemetry.getsockname()[1]}',
                '--serial4',f'tcpclient:127.0.0.1:{position.getsockname()[1]}']
        output = stack.enter_context((folder/'sitl.log').open('wb'))
        proc = subprocess.Popen(args, cwd=folder, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
        stack.callback(stop, proc)
        telem = stack.enter_context(telemetry.accept()[0])
        pos = stack.enter_context(position.accept()[0])
        tx = mav.MAVLink(stack.enter_context(telem.makefile('wb',buffering=0)),srcSystem=255,srcComponent=190)
        rx = mav.MAVLink(None)
        rx.robust_parsing = True
        start = time.monotonic()
        next_frame = start
        stats = defaultdict(Counter)
        param_values = {}
        notes = []
        for_phase = lambda elapsed: 'valid' if elapsed < 13 else 'no_fix' if elapsed < 19 else 'recover'
        phases = []
        observed = []
        while (elapsed:=time.monotonic()-start) < (88 if handover else 27):
            phase = for_phase(elapsed)
            if handover:
                phase = 'both' if elapsed < 30 else 'sonar_only' if elapsed < 49 else 'sonar_step' if elapsed < 68 else 'both_again'
                if not phases or phases[-1][0] != phase:
                    tx.param_set_send(1,1,b'SIM_GPS1_ENABLE',float(phase in ('both','both_again')),mav.MAV_PARAM_TYPE_REAL32)
                    phases.append((phase,elapsed))
            if time.monotonic() >= next_frame:
                now = datetime.now(timezone.utc)
                utc = now.strftime('%H%M%S.00')
                date = now.strftime('%d%m%y')
                lat = '3521.8000' if phase=='valid' else '3521.7940'
                lon = '14909.9000'
                if handover:
                    lat = '3521.79572' if phase in ('both','sonar_only') else '3521.79248'
                    lon = '14909.91422'
                bodies = [f'GNGGA,{utc},{lat},S,14909.9000,E,1,10,0.8,,M,,M,,',
                          f'GNRMC,{utc},A,{lat},S,14909.9000,E,,,{date},,,A']
                bodies = [body.replace('14909.9000',lon) for body in bodies]
                if phase == 'no_fix':
                    bodies = [f'GNGGA,{utc},,,,,0,00,,,,,,,',f'GNRMC,{utc},V,,,,,,,{date},,,N']
                pos.sendall(b''.join(frame(b) for b in bodies))
                for msg in (mav.MAVLINK_MSG_ID_GPS2_RAW, mav.MAVLINK_MSG_ID_GPS_RAW_INT, mav.MAVLINK_MSG_ID_GLOBAL_POSITION_INT):
                    tx.command_long_send(1,1,mav.MAV_CMD_SET_MESSAGE_INTERVAL,0,msg,200000,0,0,0,0,0)
                for name in params.keys()-param_values.keys():
                    tx.param_request_read_send(1,1,name.encode(),-1)
                next_frame += 1
            if not select.select([telem],[],[],0.05)[0]:
                continue
            buf = telem.recv(65536)
            if not buf:
                raise RuntimeError('SITL disconnected')
            for m in rx.parse_buffer(buf) or []:
                typ = m.get_type()
                if typ == 'PARAM_VALUE' and m.param_id in params:
                    param_values[m.param_id]=int(m.param_value)
                if handover and typ == 'GLOBAL_POSITION_INT':
                    observed.append((round(elapsed,3),m.time_boot_ms,phase,m.lat,m.lon))
                if typ == 'STATUSTEXT' and ('GPS' in m.text or 'ArduCopter' in m.text):
                    if m.text not in notes:
                        notes.append(m.text)
                if typ in ('GPS2_RAW','GPS_RAW_INT'):
                    key = (m.fix_type,m.lat,m.lon) if typ=='GPS2_RAW' else (m.fix_type,)
                    stats[phase+' '+typ][str(key)] += 1
        result={'params_readback':param_values,'stats':dict(stats),'messages':notes,'args':args,'test_folder':folder.name}
        if handover:
            result['global_position'] = observed
            result['phases'] = phases
        (folder/'result.json').write_text(json.dumps(result,indent=2))
        if handover:
            print(folder, param_values, dict(stats), notes, flush=True)
            assert param_values == params
            return result
        print(json.dumps(result),flush=True)
        assert param_values == params, param_values
        assert any(v for k,v in stats['recover GPS_RAW_INT'].items() if k not in ('(0,)','(1,)','(2,)'))
        if gps_type:
            for phase,latitude in [('valid',-353633333),('recover',-353632333)]:
                import ast
                assert any(fix>=3 and abs(lat-latitude)<=2 and abs(lon-1491650000)<=2
                           for fix,lat,lon in map(ast.literal_eval,stats[phase+' GPS2_RAW'])), stats
            assert any(k.startswith('(1,') for k in stats['no_fix GPS2_RAW']),stats
        else:
            assert not any(k.startswith(('(3,','(4,','(5,','(6,')) for phase in ['valid','no_fix','recover'] for k in stats[phase+' GPS2_RAW'])
    return result

if __name__ == '__main__':
    import sys
    case = int(sys.argv[1])
    run(case, 115 if case else 230, 'handover' in sys.argv[2:])

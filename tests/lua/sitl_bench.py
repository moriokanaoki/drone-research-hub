#!/usr/bin/env python3
"""能動試験。自分で生成した隔離 SITL 内だけで仮想アーム・RC 入力を行う。

実機用ではない。実機・既存プロセスへの送信機能なし。専用の一時領域、機体運動を
駆動しない設定、外部入力なし、テレメトリーは専用ファイルのみ。アーム検査は維持。
Linux、pymavlink と Copter 4.7.2 fb773567 の SITL が必要。試験条件は研究ノート参照。
"""

import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from sitl_check import DFReader, LUA, NEUTRAL, PR3, SEED, SETUP, defaults, mav, run


# 別スクリプトで試験刺激のみ生成。sim は SITL 専用のバインディング。
DRIVER = b"""
local function guard()
    assert(sim and param:get('SIM_ENGINE_FAIL') == 63 and param:get('SIM_ENGINE_MUL') == 0)
    assert(param:get('ARMING_SKIPCHK') == 0 and param:get('FS_CRASH_CHECK') == 1)
end
guard()
assert(not arming:is_armed())
local function inputs(throttle, sd, sc)
    rc:get_channel(1):set_override(1515)
    rc:get_channel(2):set_override(1513)
    rc:get_channel(3):set_override(throttle)
    rc:get_channel(4):set_override(1515)
    rc:get_channel(5):set_override(1100)
    rc:get_channel(9):set_override(sd)
    rc:get_channel(10):set_override(sc)
end
local start, attempted
local function drive()
    guard()
    local now = millis():tofloat()
    if not start then
        inputs(1095,1095,1515)
        if now > 30000 then error('SIM prearm timeout') end
        if now > 8500 and vehicle:get_mode() == 0 and rc:has_valid_input()
          and rc:get_pwm(3)==1095 and rc:get_pwm(10)==1515 and arming:pre_arm_checks() then
            assert(not attempted and not arming:is_armed())
            attempted = true
            assert(arming:arm(), 'SIM arm rejected')
            start = now
        end
        return drive, 50
    end
    assert(arming:is_armed() and vehicle:get_mode()==0 and rc:has_valid_input())
    local dt = now - start
    if dt < 3500 then inputs(1095,1095,1515)
    elseif dt < 4000 then inputs(1095,1095,1935)
    elseif dt < 6000 then inputs(1400,1095,1935)
    elseif dt < 7000 then inputs(1400,1935,1935)
    elseif dt < 8000 then inputs(1400,1095,1935)
    elseif dt < 8500 then inputs(1400,800,1515)
    elseif dt < 9400 then inputs(1095,1095,1515)
    else
        assert(arming:disarm())
        gcs:send_text(6, 'SIM bench done')
        return
    end
    return drive, 20
end
return drive, 100
"""


def observe(proc, reader):
    parser = mav.MAVLink(None)
    parser.robust_parsing = True
    end = time.monotonic() + 155
    texts = []
    samples = []
    armed = False
    done = False
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"SITL が試験中に終了 {proc.returncode}")
        buf = reader.read()
        if not buf:
            time.sleep(.02)
            continue
        for msg in parser.parse_buffer(buf) or []:
            kind = msg.get_type()
            if kind == "STATUSTEXT":
                texts.append(msg.text)
                if "Lua:" in msg.text and msg.severity <= mav.MAV_SEVERITY_WARNING:
                    raise RuntimeError(texts[-12:])
                if msg.text == "SIM bench done":
                    done = True
            elif kind == "HEARTBEAT":
                if msg.base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED:
                    armed = True
                elif done and armed:
                    return texts, samples
            elif kind == "SERVO_OUTPUT_RAW" and msg.port == 0:
                pwm = tuple(getattr(msg, f"servo{i}_raw") for i in range(1, 7))
                samples.append((msg.time_usec, pwm))
    raise RuntimeError(f"時間切れ {texts[-12:]}")


def verify(work, samples, legacy):
    phases = {key: [] for key in ('LEAN', 'LEVEL', '再LEAN', 'STOP+RC9異常', 'STOP')}
    rc, times, rc9, rc10, thr = [], [], 0, 0, 0
    faults = {}
    executions = []
    with closing(DFReader.DFReader_binary(str(next((work / 'logs').glob('*.BIN'))))) as log:
        while msg := log.recv_match(type=['RCIN', 'AWRT', 'AWDG', 'SCR']):
            if msg.get_type() == 'SCR':
                if times and msg.Name.endswith('aw.lua'):
                    executions.append(msg.TimeUS)
                continue
            if msg.get_type() == 'AWDG':
                if times:
                    faults[msg.Fault] = faults.get(msg.Fault, 0) + 1
                continue
            if msg.get_type() == 'RCIN':
                rc9, rc10, thr = msg.C9, msg.C10, msg.C3
                rc.append((msg.TimeUS, rc9, rc10, thr))
                continue
            times.append(msg.TimeUS)
            if not rc:
                continue
            if rc9 == 800 and rc10 == 1515:
                key = 'STOP+RC9異常'
            elif rc10 == 1935 and thr == 1400:
                key = 'LEVEL' if rc9 == 1935 else ('再LEAN' if phases['LEVEL'] else 'LEAN')
            elif rc10 == 1515 and thr == 1095 and phases['STOP+RC9異常']:
                key = 'STOP'
            else:
                continue
            phases[key].append((msg.TimeUS, msg.Lev, tuple(getattr(msg, f'P{i}') for i in range(1, 7))))
    print('AWDG コード別件数', faults)
    if len(executions) > 1:
        print(f"SCR 最大記録間隔 {max(b-a for a,b in zip(executions,executions[1:]))/1000:.2f} ms")
    for key, group in phases.items():
        if group:
            print(key, '全区間の指令範囲', min(min(v) for _,_,v in group),
                  max(max(v) for _,_,v in group), '中立件数', sum(v == NEUTRAL for _,_,v in group))
    if not all(phases.values()):
        raise RuntimeError(f"対象区間が不足 {[(k,len(v)) for k,v in phases.items()]}、RC末尾 {rc[-3:]}")
    print(f"AWRT {len(times)}件、最大記録間隔 {max(b-a for a,b in zip(times,times[1:]))/1000:.2f} ms")
    for key, values in phases.items():
        # RCIN と AWRT は非同期。最初のスプール待ちは1秒、ほかの境界は100ms除外。
        # 全区間の指令範囲・中立件数も別に表示し、切替時の評価と区別する。
        lo, hi = values[0][0] + (1000000 if key == 'LEAN' else 100000), values[-1][0] - 100000
        rows = [(lev,pwm) for t,lev,pwm in values if lo <= t <= hi]
        pulses = [pwm for t,pwm in samples if lo <= t <= hi]
        if len(rows) < 10 or len(pulses) < 3:
            raise RuntimeError(f"{key} の観測不足 {len(rows)}, {len(pulses)}")
        drive = key in ('LEAN','LEVEL','再LEAN') or (key == 'STOP+RC9異常' and legacy)
        for pwm in pulses + [v for _,v in rows]:
            if not (all(1502 < v <= 2006 for v in pwm) if drive else pwm == NEUTRAL):
                raise RuntimeError(f"{key} の予想外の出力 {pwm}")
        if key in ('LEAN','LEVEL','再LEAN') and any(lev != (key=='LEVEL') for lev,_ in rows):
            raise RuntimeError(f"{key} の選択不一致")
        vals = [v for pwm in pulses for v in pwm]
        print(f"{key} AWRT {len(rows)}件、出力 {len(pulses)}点、{min(vals)}〜{max(vals)} µs")
    if legacy:
        print("PR #3 の停止不具合を再現。安全基準は不合格。")
    else:
        print("定常区間の指令と表示値が一致。更新間隔と実波形は別評価。")


def bench(binary, lua, inject):
    source = lua.read_bytes()
    digest = hashlib.sha256(source).hexdigest()
    print(f"対象 {digest}、AWST例外 {inject}", flush=True)
    if inject:
        target = b"logger:write('AWST'"
        if source.count(target) != 1:
            raise ValueError("AWST の注入箇所が不明")
        source = source.replace(target, b"if arming:is_armed() then error('TEST AWST') end\n    " + target)
    eeprom = run(binary, SETUP, SEED)
    with tempfile.TemporaryDirectory(prefix="tilt15-bench-") as tmp:
        work = Path(tmp)
        (work / 'eeprom.bin').write_bytes(eeprom)
        (work / 'scripts').mkdir()
        (work / 'scripts/aw.lua').write_bytes(source)
        (work / 'scripts/driver.lua').write_bytes(DRIVER)
        # SITL 標準の仮想センサー較正だけを採用。実機の較正値は流用しない。
        profile = binary.parents[3] / 'Tools/autotest/default_params/copter.parm'
        sensors = ''.join(line for line in profile.read_text().splitlines(keepends=True)
                          if line.startswith(('INS_ACC', 'COMPASS_OFS')))
        (work / 'test.parm').write_text(sensors + defaults('正常') +
            'FS_CRASH_CHECK 1\nFS_THR_ENABLE 3\nFLTMODE1 0\nFLTMODE_CH 5\n', encoding='ascii')
        telemetry = work / 'telemetry.bin'
        telemetry.touch()
        command = [binary, '--model=hexax', '--defaults=test.parm', '--rc-in-port=0', '--speedup=0.5',
                   '--serial0=outfile:telemetry.bin', '--serial3=GPS1',
                   *(f'--serial{i}=none' for i in range(1, 9) if i != 3)]
        with (work / 'stdout.txt').open('wb') as out, telemetry.open('rb') as reader:
            proc = subprocess.Popen(command, cwd=work, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=subprocess.STDOUT)
            try:
                texts, samples = observe(proc, reader)
            finally:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        if proc.returncode != -signal.SIGINT:
            raise RuntimeError(f"予期しない終了コード {proc.returncode}")
        print('試験中の通知', [t for t in texts if t.startswith('AW')])
        faults = [t for t in texts if 'disabled: diagnostic log error' in t]
        if len(faults) != int(inject) or (faults and not faults[0].startswith(('AWST ', 'AW status logs '))):
            raise RuntimeError(f"例外通知が不一致 {faults}")
        verify(work, samples, digest == PR3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arducopter", type=Path)
    parser.add_argument("--lua", type=Path, default=LUA)
    parser.add_argument("--inject", action="store_true")
    args = parser.parse_args()
    binary = args.arducopter.resolve(strict=True)
    if binary.name != "arducopter" or binary.parent.parts[-3:] != ("build", "sitl", "bin"):
        parser.error("専用 SITL の build/sitl/bin/arducopter を指定してください")
    bench(binary, args.lua, args.inject)

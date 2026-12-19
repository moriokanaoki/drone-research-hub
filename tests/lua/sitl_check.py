#!/usr/bin/env python3
"""能動試験。専用の一時領域で自分が起動した SITL のみを停止する。

Linux、pymavlink 2.4.50、ArduCopter 4.7.2 (fb773567) の SITL ビルドを使用。
python tests/lua/sitl_check.py /path/to/build/sitl/bin/arducopter [--lua 比較対象.lua]

SITL が書く専用ファイルを読むだけで、実機接続・アーム・飛行・制御送信は行わない。
AW_STAGE は 2。試験用パラメータは実機への書き込み禁止。
"""

import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from pymavlink import DFReader
from pymavlink.dialects.v20 import ardupilotmega as mav


LUA = Path(__file__).resolve().parents[2] / "src/lua/B_air_water_tilt15_472_v18.lua"
# 6f93ccf の原文だけは、AWST 例外で 6 種すべてが止まる旧挙動を比較対象にする。
PR3 = "69f919b4704373d1a4c7e1cfb3cb3e8eab06daba2a5b25d6f1ddeca80643cd25"
RECORDS = ("AWST", "AWGN", "AWAL", "AWAR", "AWCT", "AWDG")
NEUTRAL = (1502,) * 6
INJECTED = "TEST AWST injected"
BAD_RC = "RC9_OPTION不一致"
LOG_FAULT = "AWST例外"
SEED = "初期設定"

# Lua が動的に登録する AW_* は --defaults で設定できない。新規 SITL でのみ一度
# 先に生成し、以後はこの仮想 EEPROM のコピーと試験対象の Lua だけで起動する。
SETUP = b"""
assert(not arming:is_armed() and param:get('SIM_ENGINE_FAIL') == 63)
assert(param:get('SIM_ENGINE_MUL') == 0)
assert(param:add_table(173, 'AW_', 63))
local function seed(i, name, value)
    assert(param:add_param(173, i, name, 0))
    assert(param:set_and_save('AW_' .. name, value))
    assert(param:get('AW_' .. name) == value)
end
seed(1, 'STAGE', 2)
seed(2, 'TESTM', 0)
seed(3, 'CONF', 47215)
seed(45, 'RLOG', 1)
gcs:send_text(6, 'TEST AW setup done')
"""


def defaults(case):
    # 6 軸の推力は物理モデルの入力側で遮断。FC の出力値はその前段で計測する。
    # RC_PROTOCOLS は PPM のみに限定し、SITL の UDP 受信値を採用させない。
    params = {
        "SIM_ENGINE_FAIL": 63, "SIM_ENGINE_MUL": 0, "RC_PROTOCOLS": 2,
        "SERIAL0_PROTOCOL": 2, "MAV1_RC_CHAN": 20, "LOG_DISARMED": 1,
        "SCR_ENABLE": 1, "SCR_DIR_DISABLE": 1, "SCR_DEBUG_OPTS": 8,
        "SCR_HEAP_SIZE": 204800, "SCR_VM_I_COUNT": 10000,
        "FRAME_CLASS": 16, "FRAME_TYPE": 1, "FSTRATE_ENABLE": 0,
        "ATC_ANGLE_MAX": 30, "LOIT_ANG_MAX": 5,
        "RCMAP_ROLL": 1, "RCMAP_PITCH": 2, "RCMAP_THROTTLE": 3, "RCMAP_YAW": 4,
        "RC9_OPTION": 0 if case == BAD_RC else 300, "RC10_OPTION": 301,
        "MOT_PWM_TYPE": 0, "MOT_PWM_MIN": 1000, "MOT_PWM_MAX": 2000,
        "MOT_SPIN_ARM": 0, "MOT_SPIN_MIN": 0.2, "MOT_SPIN_MAX": 0.95,
        "MOT_THST_EXPO": 0.65, "MOT_THST_HOVER": 0.1688752,
        "MOT_BAT_VOLT_MIN": 0, "MOT_BAT_VOLT_MAX": 0, "MOT_BAT_CURR_MAX": 0,
    }
    for ch, values in {
        1: (927, 1515, 2102, 0), 2: (1095, 1513, 1935, 1),
        3: (1095, 1095, 1935, 0), 4: (1111, 1515, 1935, 0),
        9: (1095, 1095, 1935, 0), 10: (1095, 1095, 1935, 0),
    }.items():
        for key, value in zip(("MIN", "TRIM", "MAX", "REVERSED"), values):
            params[f"RC{ch}_{key}"] = value
    for i in range(1, 7):
        for ch, values in ((i, (93 + i, 1006, 1502, 2006, 0)),
                           (i + 8, (32 + i, 1000, 1500, 2000, 0))):
            for key, value in zip(("FUNCTION", "MIN", "TRIM", "MAX", "REVERSED"), values):
                params[f"SERVO{ch}_{key}"] = value
    return "".join(f"{key} {value}\n" for key, value in params.items())


def inject_failure(source):
    # AWST を実行した時だけ落とす。例外の捕捉、無効化、再試行の有無は本体に任せる。
    target = b"logger:write('AWST'"
    if source.count(target) != 1:
        raise ValueError("AWST の注入箇所を一意に特定できません")
    fault = f"gcs:send_text(6, '{INJECTED}')\n    error('TEST AWST')\n    ".encode()
    return source.replace(target, fault + target)


def observe(proc, reader, case, legacy=False):
    parser = mav.MAVLink(None)
    # 起動時には SERIAL0 にコンソール文字列も出る。
    parser.robust_parsing = True
    texts = []
    samples = []
    beats = 0
    ready = rejected = disabled = False
    warning = "AW status logs" if legacy else "AWST"
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"SITL が終了しました ({proc.returncode})")
        data = reader.read()
        if not data:
            time.sleep(0.02)
            continue
        for msg in parser.parse_buffer(data) or []:
            kind = msg.get_type()
            if kind == "HEARTBEAT":
                if msg.base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED:
                    raise RuntimeError("アーム状態を検出したため中止")
                beats += 1
                if case == SEED and "TEST AW setup done" in texts and beats >= 2:
                    return []
            elif kind == "STATUSTEXT":
                text = msg.text
                texts.append(text)
                if text == "TEST AW setup done":
                    beats = 0
                if text.startswith("AW472 AIR v18") and "ready" in text:
                    if case == BAD_RC or ready:
                        raise RuntimeError(f"予期しない初期化完了 {text}")
                    ready = True
                if "Lua:" in text and msg.severity <= mav.MAV_SEVERITY_WARNING:
                    if case != BAD_RC or "AW RC9_OPTION" not in text:
                        raise RuntimeError(text)
                    rejected = True
                if "disabled: diagnostic log error" in text:
                    if (case != LOG_FAULT or disabled or INJECTED not in texts
                            or text != f"{warning} disabled: diagnostic log error"):
                        raise RuntimeError(text)
                    disabled = True
                if texts.count(INJECTED) > 1:
                    raise RuntimeError("失敗した AWST を再実行")
            elif kind == "SERVO_OUTPUT_RAW" and msg.port == 0:
                if not (rejected or (ready and (case != LOG_FAULT or disabled))):
                    continue
                outputs = tuple(getattr(msg, f"servo{i}_raw") for i in range(1, 7))
                # 初期化拒否時は 6DoF 未登録なので SITL の表示は全て 0。
                # これは 1502 µs の中立信号や実 ESC の停止を意味しない。
                expected = (0,) * 6 if case == BAD_RC else NEUTRAL
                if outputs != expected:
                    raise RuntimeError(f"{msg.time_usec} µs で出力逸脱 {outputs}")
                if samples and not 0 < msg.time_usec - samples[-1] < 150_000:
                    raise RuntimeError("出力観測の中断または時刻逆転")
                samples.append(msg.time_usec)
        if beats >= 2 and len(samples) >= 70 and samples[-1] - samples[0] >= 4_000_000:
            return samples
    raise RuntimeError(f"時間切れ、受信した通知 {texts}")


def check_log(work, samples, case, legacy):
    # 中立は Lua 停止後にもトリムで維持できる。独立した FC の実行記録で継続を検証。
    times = []
    counts = dict.fromkeys(RECORDS, 0)
    for path in (work / "logs").glob("*.BIN"):
        with closing(DFReader.DFReader_binary(str(path))) as log:
            while msg := log.recv_match(type=["SCR", *RECORDS]):
                if not samples[0] <= msg.TimeUS <= samples[-1]:
                    continue
                name = msg.get_type()
                if name == "SCR":
                    if msg.Name.endswith("aw.lua"):
                        times.append(msg.TimeUS)
                    continue
                counts[name] += 1
                if name == "AWDG":
                    if msg.Stage != 2 or tuple(getattr(msg, f"P{i}") for i in range(1, 7)) != NEUTRAL:
                        raise RuntimeError(f"試験条件または指令の逸脱 {msg}")
    if case == BAD_RC:
        # エラー通知直後に当該コールバックの終了記録が 1 件入ることがある。
        if len(times) > 1 or (times and times[0] - samples[0] > 50_000) or any(counts.values()):
            raise RuntimeError("設定不一致でも制御が継続")
    elif len(times) < 90 or max(times) - min(times) < 2_000_000:
        raise RuntimeError(f"Lua 実行継続の証跡不足 ({len(times)} 回)")
    else:
        expected = RECORDS
        if case == LOG_FAULT:
            expected = () if legacy else RECORDS[1:]
        for name, count in counts.items():
            if (name in expected and count < 15) or (name not in expected and count):
                raise RuntimeError(f"診断ログ件数が想定外 {counts}")
    return len(times), counts


def run(binary, source, case, eeprom=None):
    legacy = hashlib.sha256(source).hexdigest() == PR3
    with tempfile.TemporaryDirectory(prefix="tilt15-") as directory:
        work = Path(directory)
        if eeprom is not None:
            (work / "eeprom.bin").write_bytes(eeprom)
        (work / "scripts").mkdir()
        (work / "scripts/aw.lua").write_bytes(inject_failure(source) if case == LOG_FAULT else source)
        (work / "test.parm").write_text(defaults(case), encoding="ascii")
        telemetry = work / "telemetry.bin"
        telemetry.touch()
        command = [
            binary, "--model=hexax", "--defaults=test.parm", "--rc-in-port=0",
            "--serial0=outfile:telemetry.bin",
            *(f"--serial{i}=none" for i in range(1, 9)),
        ]
        try:
            with (work / "stdout.txt").open("wb") as output, telemetry.open("rb") as reader:
                proc = subprocess.Popen(command, cwd=work, stdin=subprocess.DEVNULL,
                                        stdout=output, stderr=subprocess.STDOUT)
                try:
                    samples = observe(proc, reader, case, legacy)
                finally:
                    # 本試験の子プロセスだけを Ctrl+C と同じ SIGINT で止める。
                    proc.send_signal(signal.SIGINT)
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                if proc.returncode != -signal.SIGINT:
                    raise RuntimeError(f"SITL の終了状態が想定外 {proc.returncode}")
            if case == SEED:
                return (work / "eeprom.bin").read_bytes()
            loops, logs = check_log(work, samples, case, legacy)
            output = "0（初期化拒否、無出力表示）" if case == BAD_RC else "1502 µs"
            print(f"{case} 合格、非アーム、MAIN1〜6 全て {output} × {len(samples)} 点、"
                  f"SCR {loops} 回、診断 {logs}", flush=True)
        except Exception:
            print(case, (work / "stdout.txt").read_text(errors="replace")[-1600:])
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arducopter", type=Path)
    cli.add_argument("--lua", type=Path, default=LUA)
    args = cli.parse_args()
    binary = args.arducopter.resolve(strict=True)
    if binary.parts[-4:] != ("build", "sitl", "bin", "arducopter") or not binary.is_file():
        cli.error("専用 SITL の build/sitl/bin/arducopter を指定してください")
    source = args.lua.read_bytes()
    print(f"{args.lua.name} SHA-256 {hashlib.sha256(source).hexdigest()}", flush=True)
    eeprom = run(binary, SETUP, SEED)
    for case in ("正常", BAD_RC, LOG_FAULT):
        run(binary, source, case, eeprom)

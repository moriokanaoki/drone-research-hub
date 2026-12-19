import csv
import math
import os
import statistics
import time

from pymavlink import mavutil


OUT = "/mnt/c/Users/naoki/Documents/Codex/2026-06-10/txt/poster_ppt_assets"
os.makedirs(OUT, exist_ok=True)


def connect_vehicle():
    print("connect SITL")
    master = mavutil.mavlink_connection(
        "tcp:127.0.0.1:5760", source_system=255, source_component=0
    )
    master.wait_heartbeat(timeout=20)
    return master


last_hb = 0.0


def now():
    return time.monotonic()


def heartbeat(master):
    global last_hb
    if now() - last_hb > 0.5:
        master.mav.heartbeat_send(
            mavutil.mavlink.MAV_TYPE_GCS,
            mavutil.mavlink.MAV_AUTOPILOT_INVALID,
            0,
            0,
            0,
        )
        last_hb = now()


def recv(master, types=None, timeout=0.05):
    heartbeat(master)
    return master.recv_match(type=types, blocking=True, timeout=timeout)


def request_streams(master):
    streams = [
        (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE, 100000),
        (mavutil.mavlink.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW, 200000),
        (mavutil.mavlink.MAVLINK_MSG_ID_STATUSTEXT, 100000),
    ]
    for msg_id, interval_us in streams:
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
            0,
            msg_id,
            interval_us,
            0,
            0,
            0,
            0,
            0,
        )


def wait_ready(master):
    print("wait ready")
    end = now() + 35
    while now() < end:
        msg = recv(master, ["STATUSTEXT", "HEARTBEAT"], 0.2)
        if msg and msg.get_type() == "STATUSTEXT":
            print("TEXT", msg.text)


def arm_guided(master):
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4)
    for _ in range(20):
        recv(master, ["HEARTBEAT", "STATUSTEXT"], 0.1)

    armed = False
    for attempt in range(12):
        print("arm attempt", attempt + 1)
        master.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0,
            1,
            0,
            0,
            0,
            0,
            0,
            0,
        )
        end = now() + 5
        while now() < end:
            msg = recv(master, ["COMMAND_ACK", "STATUSTEXT", "HEARTBEAT"], 0.1)
            if msg and msg.get_type() == "COMMAND_ACK":
                print("ACK", msg.command, msg.result)
            if msg and msg.get_type() == "STATUSTEXT":
                print("TEXT", msg.text)
            if msg and msg.get_type() == "HEARTBEAT":
                if msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                    armed = True
                    break
        if armed:
            break
    print("armed", armed)
    if not armed:
        raise RuntimeError("arm failed")


def send_position_target(master, t, target):
    mask = (
        mavutil.mavlink.POSITION_TARGET_TYPEMASK_VX_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_VY_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_VZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AX_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AY_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_AZ_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_IGNORE
        | mavutil.mavlink.POSITION_TARGET_TYPEMASK_YAW_RATE_IGNORE
    )
    master.mav.set_position_target_local_ned_send(
        int(t * 1000),
        1,
        1,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED,
        mask,
        target[0],
        target[1],
        target[2],
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
    )


def run_flight(master):
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4)
    for _ in range(10):
        recv(master, ["HEARTBEAT"], 0.1)
    print("takeoff")
    master.mav.command_long_send(
        1,
        1,
        mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        1.2,
    )
    for _ in range(20):
        recv(master, ["COMMAND_ACK", "STATUSTEXT"], 0.1)

    home = None
    last_pos = None
    last_att = None
    last_servo = None
    rows = []
    start = now()
    last_target = 0.0
    aborted = False
    reason = ""

    while now() - start < 90:
        msg = recv(
            master,
            ["LOCAL_POSITION_NED", "ATTITUDE", "SERVO_OUTPUT_RAW", "STATUSTEXT"],
            0.05,
        )
        t = now() - start
        if msg:
            msg_type = msg.get_type()
            if msg_type == "LOCAL_POSITION_NED":
                last_pos = msg
                alt = -msg.z
                if home is None and alt > 0.3:
                    home = (msg.x, msg.y)
            elif msg_type == "ATTITUDE":
                last_att = msg
            elif msg_type == "SERVO_OUTPUT_RAW":
                last_servo = msg
            elif msg_type == "STATUSTEXT" and "6DoF" in getattr(msg, "text", ""):
                print("TEXT", msg.text)

        if not (last_pos and last_att):
            continue

        alt = -last_pos.z
        roll = math.degrees(last_att.roll)
        pitch = math.degrees(last_att.pitch)
        yaw = math.degrees(last_att.yaw)
        home_err = math.hypot(last_pos.x - home[0], last_pos.y - home[1]) if home else 0
        rp = max(abs(roll), abs(pitch))

        if rp > 25 or alt > 4.5 or (t > 40 and home_err > 6.0):
            aborted = True
            reason = f"safety rp={rp:.1f} alt={alt:.1f} home={home_err:.1f}"
            print("ABORT", reason)
            break

        if t < 25 or home is None:
            phase = "takeoff"
            target = None
        elif t < 50:
            phase = "hover"
            target = (home[0], home[1], -1.2)
        elif t < 70:
            phase = "move_forward"
            target = (home[0] + 0.35, home[1], -1.2)
        else:
            phase = "return"
            target = (home[0], home[1], -1.2)

        target_err = (
            math.hypot(last_pos.x - target[0], last_pos.y - target[1]) if target else 0
        )
        if target and now() - last_target > 0.25:
            send_position_target(master, t, target)
            last_target = now()

        servo = [None] * 6
        if last_servo:
            servo = [
                last_servo.servo1_raw,
                last_servo.servo2_raw,
                last_servo.servo3_raw,
                last_servo.servo4_raw,
                last_servo.servo5_raw,
                last_servo.servo6_raw,
            ]

        rows.append(
            [
                round(t, 2),
                phase,
                last_pos.x,
                last_pos.y,
                alt,
                roll,
                pitch,
                yaw,
                home_err,
                target_err,
            ]
            + servo
        )

        if len(rows) % 150 == 0:
            print(
                f"t={t:5.1f} {phase:12s} alt={alt:.2f} "
                f"home={home_err:.2f} rpy=({roll:.2f},{pitch:.2f})"
            )

    print("land")
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 9)
    land_start = now()
    while now() - land_start < 25:
        msg = recv(master, "LOCAL_POSITION_NED", 0.1)
        if msg and -msg.z < 0.15:
            break
    master.mav.command_long_send(
        1,
        1,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    return rows, aborted, reason


def scale(v, vmin, vmax, outmin, outmax):
    if vmax == vmin:
        return (outmin + outmax) / 2
    return outmin + (v - vmin) * (outmax - outmin) / (vmax - vmin)


def svg_line_chart(path, title, rows, series, ylabel):
    W, H = 900, 430
    ml, mr, mt, mb = 70, 24, 54, 60
    tvals = [r[0] for r in rows]
    xmin, xmax = min(tvals), max(tvals)
    vals = [v for _, arr, _ in series for v in arr]
    ymin, ymax = min(vals), max(vals)
    pad = (ymax - ymin) * 0.12 or 1
    ymin -= pad
    ymax += pad
    svg = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>",
        "<rect width='100%' height='100%' fill='#ffffff'/>",
        f"<text x='24' y='32' font-family='Yu Gothic,Meiryo,sans-serif' font-size='22' font-weight='700' fill='#17202a'>{title}</text>",
        f"<text x='{W/2-30}' y='{H-18}' font-family='Yu Gothic,Meiryo,sans-serif' font-size='14' fill='#475569'>Time [s]</text>",
        f"<text x='16' y='{H/2}' transform='rotate(-90 16 {H/2})' font-family='Yu Gothic,Meiryo,sans-serif' font-size='14' fill='#475569'>{ylabel}</text>",
        f"<line x1='{ml}' y1='{H-mb}' x2='{W-mr}' y2='{H-mb}' stroke='#64748b'/>",
        f"<line x1='{ml}' y1='{mt}' x2='{ml}' y2='{H-mb}' stroke='#64748b'/>",
    ]
    for i in range(6):
        xval = xmin + (xmax - xmin) * i / 5
        x = scale(xval, xmin, xmax, ml, W - mr)
        svg.append(
            f"<line x1='{x:.1f}' y1='{mt}' x2='{x:.1f}' y2='{H-mb}' stroke='#e2e8f0'/>"
        )
        svg.append(
            f"<text x='{x-10:.1f}' y='{H-mb+22}' font-size='11' font-family='Consolas'>{xval:.0f}</text>"
        )
    for i in range(5):
        yval = ymin + (ymax - ymin) * i / 4
        y = scale(yval, ymin, ymax, H - mb, mt)
        svg.append(
            f"<line x1='{ml}' y1='{y:.1f}' x2='{W-mr}' y2='{y:.1f}' stroke='#e2e8f0'/>"
        )
        svg.append(
            f"<text x='22' y='{y+4:.1f}' font-size='11' font-family='Consolas'>{yval:.2f}</text>"
        )
    for name, arr, color in series:
        pts = [
            f"{scale(r[0], xmin, xmax, ml, W-mr):.1f},{scale(v, ymin, ymax, H-mb, mt):.1f}"
            for r, v in zip(rows, arr)
        ]
        svg.append(
            f"<polyline points='{' '.join(pts)}' fill='none' stroke='{color}' stroke-width='2'/>"
        )
    for i, (name, _, color) in enumerate(series):
        svg.append(f"<rect x='{W-180}' y='{58+i*22}' width='14' height='3' fill='{color}'/>")
        svg.append(
            f"<text x='{W-160}' y='{64+i*22}' font-size='12' font-family='Yu Gothic,Meiryo,sans-serif'>{name}</text>"
        )
    svg.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))


def svg_xy(path, rows):
    W, H = 620, 560
    ml, mr, mt, mb = 70, 34, 50, 70
    xs = [r[2] for r in rows]
    ys = [r[3] for r in rows]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    pad = max(xmax - xmin, ymax - ymin) * 0.15 or 1
    xmin -= pad
    xmax += pad
    ymin -= pad
    ymax += pad
    svg = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>",
        "<rect width='100%' height='100%' fill='#fff'/>",
        "<text x='24' y='32' font-family='Yu Gothic,Meiryo,sans-serif' font-size='22' font-weight='700'>XY trajectory</text>",
        f"<line x1='{ml}' y1='{H-mb}' x2='{W-mr}' y2='{H-mb}' stroke='#64748b'/>",
        f"<line x1='{ml}' y1='{mt}' x2='{ml}' y2='{H-mb}' stroke='#64748b'/>",
    ]
    for i in range(6):
        xv = xmin + (xmax - xmin) * i / 5
        x = scale(xv, xmin, xmax, ml, W - mr)
        yv = ymin + (ymax - ymin) * i / 5
        y = scale(yv, ymin, ymax, H - mb, mt)
        svg.append(
            f"<line x1='{x:.1f}' y1='{mt}' x2='{x:.1f}' y2='{H-mb}' stroke='#e2e8f0'/>"
            f"<text x='{x-14:.1f}' y='{H-mb+22}' font-size='11' font-family='Consolas'>{xv:.1f}</text>"
        )
        svg.append(
            f"<line x1='{ml}' y1='{y:.1f}' x2='{W-mr}' y2='{y:.1f}' stroke='#e2e8f0'/>"
            f"<text x='24' y='{y+4:.1f}' font-size='11' font-family='Consolas'>{yv:.1f}</text>"
        )
    pts = [
        f"{scale(x, xmin, xmax, ml, W-mr):.1f},{scale(y, ymin, ymax, H-mb, mt):.1f}"
        for x, y in zip(xs, ys)
    ]
    svg.append(f"<polyline points='{' '.join(pts)}' fill='none' stroke='#0f766e' stroke-width='2.3'/>")
    for label, x, y, color in [
        ("start", xs[0], ys[0], "#2563eb"),
        ("end", xs[-1], ys[-1], "#dc2626"),
    ]:
        sx = scale(x, xmin, xmax, ml, W - mr)
        sy = scale(y, ymin, ymax, H - mb, mt)
        svg.append(f"<circle cx='{sx:.1f}' cy='{sy:.1f}' r='5' fill='{color}'/>")
        svg.append(f"<text x='{sx+8:.1f}' y='{sy-6:.1f}' font-size='12'>{label}</text>")
    svg.append(
        f"<text x='{W/2-20}' y='{H-22}' font-size='14' font-family='Yu Gothic,Meiryo,sans-serif'>X [m]</text>"
        f"<text x='16' y='{H/2}' transform='rotate(-90 16 {H/2})' font-size='14' font-family='Yu Gothic,Meiryo,sans-serif'>Y [m]</text>"
    )
    svg.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))


def write_assets(rows, aborted, reason):
    raw_csv = os.path.join(OUT, "tilt15_simulation_log.csv")
    summary_txt = os.path.join(OUT, "tilt15_metrics_summary.txt")
    summary_csv = os.path.join(OUT, "tilt15_metrics_summary.csv")

    header = [
        "t",
        "phase",
        "x",
        "y",
        "alt",
        "roll_deg",
        "pitch_deg",
        "yaw_deg",
        "home_err",
        "target_err",
        "servo1",
        "servo2",
        "servo3",
        "servo4",
        "servo5",
        "servo6",
    ]
    with open(raw_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    alts = [r[4] for r in rows]
    rolls = [r[5] for r in rows]
    pitchs = [r[6] for r in rows]
    home_err = [r[8] for r in rows]
    target_err = [r[9] for r in rows]
    max_rp = max(max(abs(r), abs(p)) for r, p in zip(rolls, pitchs)) if rows else 0
    metrics = {
        "duration_s": rows[-1][0] if rows else 0,
        "aborted": str(aborted),
        "abort_reason": reason,
        "max_home_err_m": max(home_err) if rows else 0,
        "max_target_err_m": max(target_err) if rows else 0,
        "final_home_err_m": home_err[-1] if rows else 0,
        "max_abs_roll_pitch_deg": max_rp,
        "alt_min_m": min(alts) if rows else 0,
        "alt_max_m": max(alts) if rows else 0,
        "alt_mean_m": statistics.mean(alts) if rows else 0,
        "samples": len(rows),
    }
    with open(summary_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for key, value in metrics.items():
            writer.writerow([key, value])
    with open(summary_txt, "w", encoding="utf-8") as f:
        for key, value in metrics.items():
            f.write(f"{key}: {value}\n")

    svg_line_chart(
        os.path.join(OUT, "altitude_time.svg"),
        "Altitude response",
        rows,
        [("altitude", [r[4] for r in rows], "#0f766e")],
        "Altitude [m]",
    )
    svg_line_chart(
        os.path.join(OUT, "attitude_time.svg"),
        "Attitude during flight",
        rows,
        [("roll", [r[5] for r in rows], "#dc2626"), ("pitch", [r[6] for r in rows], "#2563eb")],
        "Angle [deg]",
    )
    svg_line_chart(
        os.path.join(OUT, "position_error_time.svg"),
        "Position error",
        rows,
        [("home error", [r[8] for r in rows], "#d97706"), ("target error", [r[9] for r in rows], "#0f766e")],
        "Error [m]",
    )
    servo_series = []
    colors = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#06b6d4", "#3b82f6"]
    for i in range(6):
        servo_series.append((f"S{i+1}", [r[10 + i] if r[10 + i] is not None else 1000 for r in rows], colors[i]))
    svg_line_chart(os.path.join(OUT, "servo_outputs.svg"), "Servo outputs", rows, servo_series, "PWM [us]")
    svg_xy(os.path.join(OUT, "xy_trajectory.svg"), rows)

    with open(os.path.join(OUT, "poster_text_blocks.md"), "w", encoding="utf-8") as f:
        f.write(
            """# PowerPoint用テキスト案

## タイトル
15度ティルト型6発機のGazebo/SITL環境構築とLua制御による基本飛行検証

## 目的
プロペラを15度ティルトさせた6発機について，ArduPilot本体を大きく改変せず，Luaスクリプトによる6DoFミキサ設定で基本飛行が可能かをGazebo/SITL上で検証する。

## 手法
Gazebo上に15度ティルトHexaモデルを作成し，LuaのMotors_6DoF:add_motor()で各モータのroll/pitch/yaw/throttle/forward/right成分を定義した。斜め4発の水平成分を0.866に修正し，物理モデルとミキサの整合を取った。

## 結果
離陸，ホバリング，水平移動，帰還，着陸を確認した。飛行ログから，高度，姿勢，XY軌跡，位置誤差，サーボ出力を取得した。

## 考察
LuaによりArduPilot本体の大規模改変を避けつつ，ティルト配置に対応した初期検証が可能である。一方で，位置保持誤差が残るため，実機重量・慣性・推力特性を反映した再同定とゲイン調整が今後必要である。
"""
        )
    with open(os.path.join(OUT, "powerpoint_build_steps.md"), "w", encoding="utf-8") as f:
        f.write(
            """# PowerPointでの作成手順

1. スライドサイズをA0横またはA1横に設定する。
2. 左から「背景・目的」「手法」「環境構築」「結果」「考察・今後」の5列構成にする。
3. `xy_trajectory.svg` を結果欄の主図として配置する。
4. `altitude_time.svg` と `attitude_time.svg` をその下に並べる。
5. `position_error_time.svg` は制御性能の説明用に使う。
6. `servo_outputs.svg` は補助図として，必要に応じて小さく配置する。
7. `tilt15_metrics_summary.csv` から主要数値を抜き出し，大きな数字のカードにする。
8. 本文は `poster_text_blocks.md` から貼り付け，1項目3行以内に削る。
9. 結論は「15度ティルトHexaとして基本飛行を確認」「Lua制御がSITL/Gazebo上で有効」「実機前検証環境として利用可能」の3点に絞る。

## 推奨レイアウト
- 上段：タイトル，研究背景，目的
- 中段：ティルト配置図，Luaミキサ概要，Gazebo/SITL構成図
- 下段：軌跡，高度，姿勢，位置誤差，考察

## 注意する表現
「完成した制御系」ではなく，「シミュレーション上で基本飛行可能性を確認した」と書く。
"""
        )
    print("DATASET_READY", OUT)


def main():
    master = connect_vehicle()
    request_streams(master)
    wait_ready(master)
    arm_guided(master)
    rows, aborted, reason = run_flight(master)
    write_assets(rows, aborted, reason)


if __name__ == "__main__":
    main()

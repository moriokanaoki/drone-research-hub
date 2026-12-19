import csv
import math
import os
import time

from pymavlink import mavutil


OUT_DIR = "/home/nokimo/normal_hexa_eval"
os.makedirs(OUT_DIR, exist_ok=True)
CSV_PATH = os.path.join(OUT_DIR, "normal_hexa_3min_hover.csv")
SUMMARY_PATH = os.path.join(OUT_DIR, "normal_hexa_3min_hover_summary.txt")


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
    print("wait EKF/GPS")
    end = now() + 40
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


def send_target(master, t, target):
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


def main():
    master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", source_system=255, source_component=0)
    master.wait_heartbeat(timeout=20)
    request_streams(master)
    wait_ready(master)
    arm_guided(master)

    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4)
    for _ in range(10):
        recv(master, ["HEARTBEAT"], 0.1)

    print("takeoff")
    master.mav.command_long_send(
        1, 1, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, 1.3
    )
    for _ in range(20):
        recv(master, ["COMMAND_ACK", "STATUSTEXT"], 0.1)

    rows = []
    home = None
    last_pos = None
    last_att = None
    last_servo = None
    start = now()
    last_target = 0.0
    aborted = False
    abort_reason = ""

    while now() - start < 180:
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

        if rp > 35 or alt > 5.0 or (t > 45 and home_err > 8.0):
            aborted = True
            abort_reason = f"safety rp={rp:.1f} alt={alt:.1f} home_err={home_err:.1f}"
            print("ABORT", abort_reason)
            break

        if t < 25 or home is None:
            phase = "takeoff"
            target = None
        else:
            phase = "hover_home"
            target = (home[0], home[1], -1.3)

        target_err = math.hypot(last_pos.x - target[0], last_pos.y - target[1]) if target else 0
        if target and now() - last_target > 0.25:
            send_target(master, t, target)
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

        if len(rows) % 250 == 0:
            print(
                f"t={t:6.1f}s {phase:12s} "
                f"pos=({last_pos.x:+.2f},{last_pos.y:+.2f},{alt:+.2f}) "
                f"home={home_err:.2f} rpy=({roll:+.2f},{pitch:+.2f},{yaw:+.1f})"
            )

    print("land")
    master.mav.set_mode_send(1, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 9)
    land_start = now()
    while now() - land_start < 30:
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
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    if rows:
        max_home = max(r[8] for r in rows)
        max_target = max(r[9] for r in rows)
        max_rp = max(max(abs(r[5]), abs(r[6])) for r in rows)
        alt_min = min(r[4] for r in rows)
        alt_max = max(r[4] for r in rows)
        final = rows[-1]
    else:
        max_home = max_target = max_rp = alt_min = alt_max = 0
        final = None

    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        f.write(f"vehicle=normal_hexa\n")
        f.write(f"duration_s={rows[-1][0] if rows else 0}\n")
        f.write(f"aborted={aborted}\n")
        f.write(f"abort_reason={abort_reason}\n")
        f.write(f"rows={len(rows)}\n")
        f.write(f"max_home_err_m={max_home:.3f}\n")
        f.write(f"max_target_err_m={max_target:.3f}\n")
        f.write(f"max_abs_roll_pitch_deg={max_rp:.3f}\n")
        f.write(f"alt_minmax_m={alt_min:.3f},{alt_max:.3f}\n")
        f.write(f"final={final}\n")
        f.write(f"csv={CSV_PATH}\n")

    print(open(SUMMARY_PATH, encoding="utf-8").read())


if __name__ == "__main__":
    main()

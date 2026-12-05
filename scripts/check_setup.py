r"""Pre-session check. Never powers or moves a motor.

Checks both arms answer (and that their motors still hold the calibration file's settings),
reads the follower and leader joints so you can compare them, checks the overhead D435 is on
USB 3 and streaming, checks the wrist Pi camera stream, and saves a picture of both views.

Usage: python check_setup.py --follower COM10 --leader COM11 --calibration-dir ..\calibration
       --overhead 828112073326 --wrist rtsp://feet.local:8554/cam --wrist-rotation 90
(check_setup.ps1 fills these in from config.ps1.)
"""
import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np

JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
ADDR_HOMING, ADDR_MIN, ADDR_MAX, ADDR_LOCK, ADDR_POS, ADDR_VOLT, ADDR_TEMP = 31, 9, 11, 55, 56, 62, 63
problems = []


def bad(msg):
    problems.append(msg)
    print("  PROBLEM:", msg)


def to_degrees(raw, cal, name):
    if name == "gripper":
        return (raw - cal["range_min"]) / (cal["range_max"] - cal["range_min"]) * 100
    return (raw - (cal["range_min"] + cal["range_max"]) / 2) * 360 / 4095


def check_arm(label, port, cal_file, min_volts):
    import scservo_sdk as scs

    print(f"\n{label} arm on {port}")
    if not cal_file.exists():
        bad(f"{label}: calibration file {cal_file} not found")
        return None
    cal = json.loads(cal_file.read_text())
    handler = scs.PortHandler(port)
    try:
        if not handler.openPort():
            raise OSError("could not open")
    except Exception as e:  # noqa: BLE001
        bad(f"{label}: cannot open {port} ({e}). Is it plugged in, and is another program using it?")
        return None
    handler.setBaudRate(1_000_000)
    bus = scs.PacketHandler(0)
    out = {}
    try:
        for name in JOINTS:
            c = cal[name]
            mid = c["id"]
            replies = sum(bus.read2ByteTxRx(handler, mid, ADDR_POS)[1] == 0 for _ in range(30))
            if replies < 30:
                bad(f"{label} {name} (id {mid}) answered {replies}/30 times. Check its cable")
                if replies == 0:
                    continue
            volts = bus.read1ByteTxRx(handler, mid, ADDR_VOLT)[0] / 10
            temp = bus.read1ByteTxRx(handler, mid, ADDR_TEMP)[0]
            homing = bus.read2ByteTxRx(handler, mid, ADDR_HOMING)[0]
            homing = -(homing - 2048) if homing > 2047 else homing
            limits = (bus.read2ByteTxRx(handler, mid, ADDR_MIN)[0], bus.read2ByteTxRx(handler, mid, ADDR_MAX)[0])
            raw = int(np.median([bus.read2ByteTxRx(handler, mid, ADDR_POS)[0] for _ in range(5)]))
            out[name] = to_degrees(raw, c, name)
            if volts < min_volts:
                bad(f"{label} {name}: {volts} V. Is its power supply on?")
            if temp > 55:
                bad(f"{label} {name}: {temp} C, let it cool")
            if (homing, *limits) != (c["homing_offset"], c["range_min"], c["range_max"]):
                bad(f"{label} {name}: motor settings differ from {cal_file.name}. Re-run lerobot-calibrate and press ENTER to write the file")
            print(f"  {name:13s} {out[name]:7.1f}   {volts:4.1f} V  {temp} C")
    finally:
        handler.closePort()
    return out


def check_overhead(serial):
    import pyrealsense2 as rs

    print(f"\nOverhead D435 {serial}")
    devices = {d.get_info(rs.camera_info.serial_number): d for d in rs.context().query_devices()}
    if serial not in devices:
        bad(f"overhead camera {serial} not found (found: {list(devices) or 'none'})")
        return None
    usb = devices[serial].get_info(rs.camera_info.usb_type_descriptor)
    print(f"  USB {usb}")
    if not usb.startswith("3"):
        bad(f"overhead camera is on USB {usb}. Use a USB 3 cable and port")
    pipe, cfg = rs.pipeline(), rs.config()
    cfg.enable_device(serial)
    cfg.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 15)
    cfg.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 15)
    for i in (1, 2):
        cfg.enable_stream(rs.stream.infrared, i, 640, 480, rs.format.y8, 15)
    image = None
    for attempt in range(2):  # the first start after plugging in sometimes times out
        try:
            pipe.start(cfg)
            break
        except RuntimeError as e:
            if attempt:
                bad(f"overhead camera would not start: {e}")
                return None
            time.sleep(2)
    try:
        for _ in range(45):
            pipe.wait_for_frames(5000)
        start, frames, missed = time.time(), 0, 0
        while time.time() - start < 5:
            ok, f = pipe.try_wait_for_frames(1000)
            frames += ok
            missed += not ok
        rate = frames / (time.time() - start)
        print(f"  {rate:.1f} fps with color, depth and both infrared")
        if rate < 13 or missed:
            bad(f"overhead camera only {rate:.1f} fps ({missed} timeouts)")
        image = np.asanyarray(f.get_color_frame().get_data()).copy()
    except RuntimeError as e:
        bad(f"overhead camera stopped sending frames: {e}")
    finally:
        pipe.stop()
    return image


def check_wrist(url, rotation):
    from lerobot.cameras.opencv.camera_opencv import OpenCVCamera
    from lerobot.cameras.opencv.configuration_opencv import OpenCVCameraConfig

    print(f"\nWrist camera {url}")
    size = (480, 640) if rotation in (90, -90, 270) else (640, 480)
    cam = OpenCVCamera(OpenCVCameraConfig(index_or_path=url, width=size[0], height=size[1], fps=15, rotation=rotation))
    try:
        cam.connect()
    except Exception as e:  # noqa: BLE001
        bad(f"wrist camera did not connect ({e}). Is the switch powered and the Pi booted (about 1 minute)?")
        return None
    try:
        start, reads, repeats, last = time.time(), 0, 0, None
        while time.time() - start < 5:
            frame = cam.read_latest(max_age_ms=1000)
            digest = hash(frame[::8, ::8].tobytes())
            repeats += digest == last
            last, reads = digest, reads + 1
            time.sleep(1 / 15)
        print(f"  {frame.shape[1]}x{frame.shape[0]}, {reads} reads at 15 Hz, {repeats} repeated frames")
        if repeats > reads // 4:
            bad("wrist camera is repeating frames: the stream is slow or stalling")
        return frame[..., ::-1].copy()
    except Exception as e:  # noqa: BLE001
        bad(f"wrist camera stopped sending frames: {e}")
        return None
    finally:
        cam.disconnect()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--follower", required=True)
    p.add_argument("--leader", required=True)
    p.add_argument("--follower-id", default="my_awesome_follower_arm")
    p.add_argument("--leader-id", default="my_awesome_leader_arm")
    p.add_argument("--calibration-dir", type=Path, required=True)
    p.add_argument("--overhead", required=True)
    p.add_argument("--wrist", required=True)
    p.add_argument("--wrist-rotation", type=int, default=0)
    p.add_argument("--out", type=Path, default=Path("check_setup.jpg"))
    a = p.parse_args()

    f = check_arm("Follower", a.follower, a.calibration_dir / f"{a.follower_id}.json", 11.0)
    lead = check_arm("Leader", a.leader, a.calibration_dir / f"{a.leader_id}.json", 4.5)
    if f and lead and len(f) == len(lead) == 6:
        print("\nFollower minus leader (only meaningful if both are in the same pose):")
        print("  " + "  ".join(f"{n} {f[n] - lead[n]:+.0f}" for n in JOINTS))
    overhead = check_overhead(a.overhead)
    wrist = check_wrist(a.wrist, a.wrist_rotation)

    tiles = []
    for img in (overhead, wrist):
        if img is not None:
            tiles.append(cv2.resize(img, (int(img.shape[1] * 480 / img.shape[0]), 480)))
    if tiles:
        cv2.imwrite(str(a.out), np.hstack(tiles))
        print(f"\nSaved the camera views to {a.out.resolve()}: check nothing blocks or clutters them.")
    print("\nALL GOOD" if not problems else f"\n{len(problems)} PROBLEM(S):\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    main()

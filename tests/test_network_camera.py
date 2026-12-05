"""Offline tests for network-stream (Pi wrist camera) support in the OpenCV camera; no hardware opens."""
import socket
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

import draccus
import numpy as np

import lerobot.cameras.opencv  # noqa: F401  (registers the camera type)
from lerobot.cameras.opencv import camera_opencv
from lerobot.cameras.opencv.camera_opencv import OpenCVCamera, _parse_mdns_a_record, resolve_stream_url
from lerobot.cameras.opencv.configuration_opencv import Cv2Rotation, OpenCVCameraConfig
from lerobot.robots.so_follower import SO101FollowerConfig

URL = "rtsp://feet.local:8554/cam"


def mdns_reply(name, ip):
    labels = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"
    header = struct.pack(">HHHHHH", 0, 0x8400, 0, 1, 0, 0)
    return header + labels + struct.pack(">HHIH", 1, 1, 120, 4) + socket.inet_aton(ip)


class UrlTests(unittest.TestCase):
    def test_url_survives_config_and_cli(self):
        self.assertEqual(OpenCVCameraConfig(index_or_path=URL).index_or_path, URL)
        self.assertEqual(OpenCVCameraConfig(index_or_path=Path(URL)).index_or_path, URL)
        cfg = draccus.parse(SO101FollowerConfig, args=[
            "--port=COM1",
            f"--cameras={{wrist: {{type: opencv, index_or_path: '{URL}', width: 480, height: 640, fps: 15, rotation: 90}}}}",
        ])
        self.assertEqual(cfg.cameras["wrist"].index_or_path, URL)
        self.assertEqual(cfg.cameras["wrist"].rotation, Cv2Rotation.ROTATE_90)

    def test_devices_and_files_unchanged(self):
        self.assertEqual(OpenCVCameraConfig(index_or_path=0).index_or_path, 0)
        self.assertEqual(OpenCVCameraConfig(index_or_path=Path("C:/v/a.mp4")).index_or_path, Path("C:/v/a.mp4"))
        self.assertEqual(OpenCVCameraConfig(index_or_path="/dev/video2").index_or_path, "/dev/video2")

    def test_mdns_parse_and_resolve(self):
        self.assertEqual(_parse_mdns_a_record(mdns_reply("feet.local", "169.254.0.7"), "feet.local"), "169.254.0.7")
        self.assertIsNone(_parse_mdns_a_record(mdns_reply("scout.local", "169.254.0.8"), "feet.local"))
        with patch.object(camera_opencv, "_mdns_lookup_ipv4", return_value="169.254.0.7"):
            self.assertEqual(resolve_stream_url(URL), "rtsp://169.254.0.7:8554/cam")
        self.assertEqual(resolve_stream_url("rtsp://10.0.0.5:8554/cam"), "rtsp://10.0.0.5:8554/cam")


class StreamFrameTests(unittest.TestCase):
    def test_stream_frames_resized_then_rotated(self):
        cam = OpenCVCamera(OpenCVCameraConfig(index_or_path=URL, width=480, height=640, fps=15, rotation=90))
        self.assertTrue(cam.is_stream)
        frame = np.zeros((960, 1280, 3), np.uint8)
        frame[:, :640] = (255, 0, 0)  # left half blue (BGR)
        out = cam._postprocess_image(frame)
        self.assertEqual(out.shape, (640, 480, 3))
        # Rotated 90 degrees clockwise: the original left half (blue) ends up on top.
        self.assertTrue((out[:300, :, 2] == 255).all() and (out[340:, :, 2] == 0).all())

    def test_device_frames_still_strict(self):
        cam = OpenCVCamera(OpenCVCameraConfig(index_or_path=0, width=640, height=480, fps=15))
        self.assertFalse(cam.is_stream)
        with self.assertRaises(RuntimeError):
            cam._postprocess_image(np.zeros((960, 1280, 3), np.uint8))


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Check a recorded dataset after a session.

Checks every file reads, frame counts match the metadata, and no camera stream froze; flags
demos that wait long before moving, run long, squeeze the gripper hard, end open, or end back
at the start pose; and saves review.jpg (start, approach, grasp and end of every demo, color
streams) in the dataset folder.

Usage: python check_dataset.py <dataset folder> [--from N]   (check_dataset.ps1 -Name <name>)
"""
import argparse
import collections
import glob
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import pyarrow.parquet as pq


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset", type=Path)
    p.add_argument("--from", dest="first", type=int, default=0, help="only report demos from this index on")
    a = p.parse_args()
    root = a.dataset
    info = json.loads((root / "meta" / "info.json").read_text())
    fps = info["fps"]
    image_keys = [k for k, v in info["features"].items() if v["dtype"] in ("image", "video")]
    color_keys = [k for k in image_keys if not k.endswith(("_depth", "_ir_left", "_ir_right"))]
    print(f"{info['total_episodes']} demos, {info['total_frames']} frames at {fps} fps")
    print("streams:", ", ".join(k.split(".")[-1] for k in image_keys))

    lengths = {}
    for f in glob.glob(str(root / "meta" / "episodes" / "**" / "*.parquet"), recursive=True):
        t = pq.read_table(f, columns=["episode_index", "length"]).to_pydict()
        lengths.update(zip(t["episode_index"], t["length"]))

    state, action, frames, sheet_frames = {}, {}, collections.Counter(), {}
    frozen = collections.defaultdict(dict)
    last_hash, run = {}, collections.Counter()
    for f in sorted(glob.glob(str(root / "data" / "**" / "*.parquet"), recursive=True)):
        pf = pq.ParquetFile(f)
        for g in range(pf.num_row_groups):
            t = pf.read_row_group(g, columns=["episode_index", "frame_index", "observation.state", "action"]).to_pydict()
            eps = t["episode_index"]
            frames.update(eps)
            for e, k, s, ac in zip(eps, t["frame_index"], t["observation.state"], t["action"]):
                state.setdefault(e, {})[k] = s
                action.setdefault(e, {})[k] = ac
            if max(eps) < a.first:
                continue
            imgs = pf.read_row_group(g, columns=image_keys).to_pydict()
            for key in image_keys:
                for i, (e, k) in enumerate(zip(eps, t["frame_index"])):
                    cell = imgs[key][i]
                    data = cell["bytes"] or (root / cell["path"]).read_bytes()
                    h = hashlib.md5(data).digest()
                    run[key, e] = run[key, e] + 1 if last_hash.get((key, e)) == h else 0
                    last_hash[key, e] = h
                    frozen[e][key] = max(frozen[e].get(key, 0), run[key, e])
                    if key in color_keys:
                        sheet_frames[e, k, key] = data

    n = info["total_episodes"]
    missing = [e for e in range(n) if e not in frames or e not in lengths]
    mismatch = [e for e in frames if lengths.get(e) != frames[e]]
    print("files:", "OK" if not missing and not mismatch and sum(frames.values()) == info["total_frames"]
          else f"PROBLEM missing {missing} mismatched {mismatch}")

    flagged = 0
    rows = []
    for e in sorted(state):
        if e < a.first:
            continue
        s = np.array([state[e][k] for k in sorted(state[e])])
        ac = np.array([action[e][k] for k in sorted(action[e])])
        notes = []
        moving = np.abs(s[:, :4] - s[0, :4]).max(1) > 5
        wait = (np.argmax(moving) if moving.any() else len(s)) / fps
        if wait > 1.5:
            notes.append(f"waited {wait:.1f}s")
        if len(s) / fps > 15:
            notes.append("long")
        if len(s) > 15 and np.abs(s[-1, :4] - s[0, :4]).max() < 15:
            notes.append("ended at start pose (failed?)")
        if ((s[:, 5] - ac[:, 5]) > 18).sum() > 7:
            notes.append("squeezed hard")
        if s[-1, 5] > 45:
            notes.append("ended with gripper open")
        if np.abs(ac[0] - s[0]).max() > 25:
            notes.append(f"arms not matched at start ({np.abs(ac[0] - s[0]).max():.0f} deg)")
        stuck = {k.split('.')[-1]: v for k, v in frozen[e].items() if v > 2}
        if stuck:
            notes.append(f"frozen frames {stuck}")
        flagged += bool(notes)
        print(f"demo {e:3d} {len(s) / fps:5.1f}s grip {s[0, 5]:3.0f}->{s[-1, 5]:3.0f}" + (f"  <-- {', '.join(notes)}" if notes else ""))

        grip = s[:, 5]
        opened = int(np.argmax(grip))
        closed = min(len(s) - 1, opened + int(np.argmax(np.r_[grip[opened:] < grip[-1] + 4, True])))
        tiles = []
        for k in (0, max(0, closed - 12), min(len(s) - 1, closed + 4), len(s) - 1):
            for key in color_keys:
                img = cv2.imdecode(np.frombuffer(sheet_frames[e, k, key], np.uint8), cv2.IMREAD_COLOR)
                img = cv2.resize(img, (int(img.shape[1] * 150 / img.shape[0]), 150))
                tiles.append(img)
        cv2.putText(tiles[0], f"{e}", (4, 16), 0, 0.5, (255, 255, 0), 1)
        rows.append(np.hstack(tiles))
    print(f"{flagged} demo(s) to look at")
    if rows:
        out = root / "review.jpg"
        cv2.imwrite(str(out), np.vstack(rows))
        print(f"saved {out}")


if __name__ == "__main__":
    main()

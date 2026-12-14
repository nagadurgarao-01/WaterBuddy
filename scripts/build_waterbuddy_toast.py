"""Bake the illustrated WaterBuddy key poses into premultiplied motion frames."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE, STEPS = 384, 8


def main():
    sheet = Image.open(ASSETS / "waterbuddy_toast.png").convert("RGBA")
    poses = []
    for i in range(8):
        col, row = i % 4, i // 4
        cell = sheet.crop((round(col * sheet.width / 4), round(row * sheet.height / 2),
                           round((col+1) * sheet.width / 4), round((row+1) * sheet.height / 2)))
        # Register the torso independently of the stepping feet and glass.
        center = [221, 234, 224, 239, 220, 241, 238, 231][i]
        cell = cell.crop((center-216, -7, center+216, 425)).resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        poses.append(np.asarray(cell.convert("RGBa")).copy())

    y, x = np.mgrid[:SIZE, :SIZE].astype("float32")
    grid = np.dstack((x, y))
    # Rotate just the raised hand around the wrist with a soft joint.
    weight = np.clip((x - 268) / 36, 0, 1) * np.clip((229 - y) / 40, 0, 1)
    angle = .35 * weight
    dx, dy = x-294, y-183
    wave_map = np.dstack((294+dx*np.cos(angle)-dy*np.sin(angle), 183+dx*np.sin(angle)+dy*np.cos(angle)))
    poses.append(cv2.remap(poses[7], wave_map, None, cv2.INTER_LINEAR))
    pairs = [(0,1),(1,2),(2,3),(3,0),(0,4),(4,5),(5,6),(5,7),(7,8),(7,0)]
    atlas = Image.new("RGBA", (SIZE*STEPS, SIZE*len(pairs)))
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for row, (i,j) in enumerate(pairs):
        a, b = poses[i], poses[j]
        ga, gb = (cv2.cvtColor(p, cv2.COLOR_RGBA2GRAY) for p in (a,b))
        forward, back = flow.calc(ga, gb, None), flow.calc(gb, ga, None)
        for k in range(STEPS):
            u = k / (STEPS-1)
            first = cv2.remap(a, grid-u*forward, None, cv2.INTER_LINEAR)
            second = cv2.remap(b, grid-(1-u)*back, None, cv2.INTER_LINEAR)
            rgba = cv2.addWeighted(first, 1-u, second, u, 0)
            tile = Image.frombytes("RGBa", (SIZE, SIZE), rgba.tobytes()).convert("RGBA")
            atlas.paste(tile, (k*SIZE, row*SIZE))
    atlas.save(ASSETS / "waterbuddy_motion.webp", quality=95, method=4)


if __name__ == "__main__":
    main()

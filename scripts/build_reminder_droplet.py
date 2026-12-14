"""Build the small runtime atlas for interactive reminders."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE = 208


def stride(sheet, row, rows):
    """Anchor four key poses to their feet and interpolate around the loop."""
    cells, bounds = [], []
    for i in range(4):
        cell = sheet.crop((round(i*sheet.width/4), round(row*sheet.height/rows),
                           round((i+1)*sheet.width/4), round((row+1)*sheet.height/rows)))
        box = cell.getchannel("A").point(lambda a: 255 if a > 64 else 0).getbbox()
        cells.append(cell)
        bounds.append(box)
    scale = (SIZE-14) / max(b[3]-b[1] for b in bounds)
    poses = []
    for cell, (left, top, right, bottom) in zip(cells, bounds):
        # Align at the body, so a foot reaching ahead does not move the face.
        torso = cell.crop((0, top+(bottom-top)//3, cell.width, top+(bottom-top)//2))
        x0, _, x1, _ = torso.getchannel("A").point(lambda a: 255 if a > 64 else 0).getbbox()
        sprite = Image.new("RGBA", (SIZE, SIZE))
        layer = cell.resize((round(cell.width*scale), round(cell.height*scale)), Image.Resampling.LANCZOS)
        sprite.alpha_composite(layer, (round(SIZE/2-(x0+x1)*scale/2), round(SIZE-5-bottom*scale)))
        poses.append(np.asarray(sprite.convert("RGBa")))
    y, x = np.mgrid[:SIZE, :SIZE].astype("float32")
    grid = np.dstack((x,y))
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    for i, a in enumerate(poses):
        b = poses[(i+1) % 4]
        gray_a, gray_b = (cv2.cvtColor(p, cv2.COLOR_RGBA2GRAY) for p in (a,b))
        fwd, back = flow.calc(gray_a, gray_b, None), flow.calc(gray_b, gray_a, None)
        for u in (0, .25, .5, .75):
            first = cv2.remap(a, grid-u*fwd, None, cv2.INTER_LINEAR)
            second = cv2.remap(b, grid-(1-u)*back, None, cv2.INTER_LINEAR)
            pixels = cv2.addWeighted(first, 1-u, second, u, 0)
            yield Image.frombytes("RGBa", (SIZE,SIZE), pixels.tobytes()).convert("RGBA")


def main():
    sheet = Image.open(ASSETS / "waterbuddy_motion.webp")
    tile = sheet.width // 8
    def pose(row, col):
        box = (col*tile, row*tile, (col+1)*tile, (row+1)*tile)
        return sheet.crop(box).resize((SIZE,SIZE), Image.Resampling.LANCZOS)

    running = Image.open(ASSETS / "waterbuddy_run.png").convert("RGBA")
    sad = Image.open(ASSETS / "waterbuddy_sad_walk.png").convert("RGBA")
    rows = ([pose(r,c) for r in range(4) for c in (0,2,4,6)],
            [pose(r,c) for r in (5,6) for c in range(8)],
            stride(sad, 0, 1), stride(running, 0, 2), stride(running, 1, 2))
    atlas = Image.new("RGBA", (SIZE*16, SIZE*len(rows)))
    for row, frames in enumerate(rows):
        for col, frame in enumerate(frames):
            atlas.paste(frame, (col*SIZE, row*SIZE))
    atlas.save(ASSETS / "waterbuddy_reminder.webp", quality=96, method=4)


if __name__ == "__main__":
    main()

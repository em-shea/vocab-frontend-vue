"""Draws the seal on the back of the hero cards: src/assets/sprites/card-back-seal.png.

好 in LXGW WenKai (the study font), white on a red block inside a loose rim,
with uneven edges and patches where the ink didn't take, like a real stamp.
The same seed always gives the same seal.

  pip install pillow numpy opencv-python-headless fonttools brotli
  npm install --prefix /tmp/seal @fontsource/lxgw-wenkai-tc
  python scripts/card-back-seal.py /tmp/seal/node_modules/@fontsource/lxgw-wenkai-tc/files
"""
import glob
import io
import os
import sys

import cv2
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

S = 1080  # drawn at this size, saved at half
RED = (201, 63, 31)
MARGIN, RIM, SPACE, RADIUS = 36, 40, 34, 34
GAPS = [('t', .30, .045), ('r', .62, .07), ('b', .22, .05), ('l', .36, .05)]  # side, start, length
rng = np.random.default_rng(8)


def font(folder):
    for path in sorted(glob.glob(f'{folder}/*-700-normal.woff2')):
        f = TTFont(path)
        if ord('好') in f.getBestCmap():
            f.flavor = None
            data = io.BytesIO()
            f.save(data)
            data.seek(0)
            return ImageFont.truetype(data, 1400)
    sys.exit('No font file with 好 in ' + folder)


def character(face, size=745, thicken=3, squarest=.94):
    box = face.getbbox('好')
    im = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(im).text((-box[0], -box[1]), '好', fill=255, font=face)
    ratio = im.height / im.width
    w, h = (size, round(size * max(ratio, squarest))) if ratio <= 1 else (round(size * max(1 / ratio, squarest)), size)
    out = np.zeros((S, S), np.float32)
    y, x = (S - h) // 2, (S - w) // 2
    out[y:y + h, x:x + w] = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    return cv2.dilate(out, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (thicken * 2 + 1,) * 2))


def square(inset, radius):
    im = Image.new('L', (S, S), 0)
    ImageDraw.Draw(im).rounded_rectangle([inset, inset, S - 1 - inset, S - 1 - inset], radius, fill=255)
    return np.asarray(im, np.float32) / 255


def noise(scale):
    n = cv2.GaussianBlur(rng.standard_normal((S, S)).astype(np.float32), (0, 0), scale)
    return n / n.std()


def seal(char):
    rim = square(MARGIN, RADIUS) * (1 - square(MARGIN + RIM, RADIUS - RIM // 2))
    block = square(MARGIN + RIM + SPACE, RADIUS // 2)
    depth = MARGIN + RIM + SPACE // 2
    for side, start, length in GAPS:
        a, b = int(S * start), int(S * (start + length))
        cut = {'t': np.s_[:depth, a:b], 'b': np.s_[S - depth:, a:b], 'l': np.s_[a:b, :depth], 'r': np.s_[a:b, S - depth:]}
        rim[cut[side]] = 0
    ink = np.maximum(rim, block * (1 - char))
    # Uneven edges: blur the shape, then cut it at a level that wanders.
    field = cv2.GaussianBlur(ink, (0, 0), 7)
    field += .085 * noise(14) + .075 * noise(5) + .045 * noise(2.2)
    ink_on = np.clip((field - .5) * 9 + .5, 0, 1)
    ink_on = ink_on * (cv2.dilate(ink, np.ones((25, 25))) > .5)  # no stray dots off the seal
    # Ink that didn't take: fine specks, in clusters.
    missed = np.clip((noise(2.6) + .9 * noise(60) - 3) * 4, 0, 1)
    return np.clip(ink_on - missed, 0, 1)


alpha = seal(character(font(sys.argv[1])))
out = np.zeros((S, S, 4), np.uint8)
out[..., :3] = RED
out[..., 3] = (alpha * 255).astype(np.uint8)
target = os.path.join(os.path.dirname(__file__), '../src/assets/sprites/card-back-seal.png')
Image.fromarray(out).resize((S // 2, S // 2), Image.LANCZOS).save(target)

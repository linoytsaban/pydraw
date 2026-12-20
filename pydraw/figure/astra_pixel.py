"""A small portrait plate. The kit supplies the canon, outlines and local colours."""
import re

import numpy as np
from PIL import Image, ImageDraw

from . import build_figure, style_pixel as px
from .attire import hat_shapes, parse
from .layout import Person, Pose
from ..pixelart import resize_rgb


def portrait(text, scene, seed, size):
    # Keep the sitter stable through controlled edits. Reserve more pixels
    # for the eyes than a distant sprite, even in a small preview.
    n = max(96, min(192, size // 3))
    raincoat = "raincoat" in text
    text = re.sub(r"\braincoat\b", "coat", text)
    person = Person.from_text(text, seed, scene, stable=True)
    pose = Pose.from_text(text, seed, stable=True)
    if not re.search(r"\b(?:left|right|profile|quarter|turned|side view)\b", text):
        pose.yaw = np.clip(pose.yaw, -13, 13)
    pose.yaw = float(np.clip(pose.yaw, -32, 32))
    fig = build_figure(text, "pixel", n, seed, scene=scene, person=person, pose=pose)
    img, info = px.portrait(px.person_from_fig(fig), n, return_info=True, fig=fig)
    g, layout = info["G"], info["L"]
    h = layout["H"]
    y, x = np.indices((n, n))
    side = layout["light"]
    u, v = x / n - 0.5, y / n - 0.46
    # Four distinct value bands frame the face, with space on the lit side.
    r = np.hypot(u - side * 0.07, v)
    bg = g.mask(px.BG)
    tint = np.array((255, 222, 163))
    base = img[0, 0].astype(float)
    costume = parse(text)
    cap = costume.get("hat") in ("sailor", "beanie", "cap", "peaked")
    if cap:
        # Hair cannot poke above the projected crown.
        bg |= y < layout["top"] + 0.15 * h
    for radius, strength in ((1, -0.25), (0.54, -0.12), (0.433, 0.28), (0.414, 0.4)):
        img[bg & (r < radius)] = np.clip(base + strength * (tint - base), 0, 255)
    # Directional shoulder planes and a ribbed crew neckline.
    cloth = g.mask(px.C0, px.C1)
    neck_x = layout["neck_cx"]
    collar = np.hypot((x - neck_x) / h, (y - layout["shoulder_y"]) / h * 1.55)
    img[cloth & ((x-neck_x)*side < -h*0.24)] = info["pal"][px.C0]
    img[cloth & (collar < 0.32)] = info["pal"][px.C0]
    shine = cloth & (collar > 0.34) & (collar < 0.36)
    img[shine] = img[shine] * 0.68 + tint * 0.32
    # A graduated iris, with a bright catchlight held out of the shadow.
    iris = g.mask(px.E1)
    for key in ("eye-1", "eye+1"):
        eye = layout["feat"][key]
        ex, ey = eye["x"], eye["y"]
        mask = iris & (abs(x - ex) < 0.11 * h) & (abs(y - ey) < 0.09 * h)
        img[mask & (y > ey)] = img[mask & (y > ey)] * 0.7 + tint * 0.3
        glint = np.hypot(x - ex - side * 0.019*h, y - ey + h * 0.016) < max(1, 0.013*h)
        img[glint & g.mask(px.K, px.E1, px.W)] = (255, 250, 239)
        cheek = np.hypot(x - ex, (y - ey - h * 0.096) * 2.7) < 0.076 * h
        blush = cheek & g.mask(px.S1, px.S2)
        img[blush] = img[blush] * 0.74 + np.array([229, 88, 65]) * 0.26
    image = Image.fromarray(img)
    draw = ImageDraw.Draw(image)
    if raincoat:
        # A turned up collar and a zipper on the centre line.
        left = layout["neck_cx"]
        top = layout["shoulder_y"]
        fabric = tuple(int(c) for c in info["pal"][px.C1])
        for direction in (-1, 1):
            points = [(left + h * direction * a, top + h * b)
                      for a, b in ((0, 0.18), (0.19, -0.09), (0.26, -0.035), (0.21, 0.18))]
            draw.polygon(points, fill=fabric, outline=(55, 41, 38))
        draw.line((left, top + h * 0.18, left, n), fill=(50, 45, 38), width=max(1, n // 60))
    if layout["P"]["smile"]:
        m = layout["feat"]["mouth"]
        w = 0.111 * h
        mx, my = m["x"], m["y"]
        draw.chord((mx-w, my-w*0.54, mx+w, my+w*0.59), 348, 192,
                   fill=(123, 47, 47), outline=(53, 27, 32))
        draw.chord((mx-w*0.84, my-w*0.3, mx+w*0.84, my+w*0.3), 0, 180, fill=(255, 240, 219))
    # Use the kit's projected crown and band, so the cap follows head roll.
    if cap:
        shapes, _ = hat_shapes(fig.layout, costume["hat"], 0.1)
        for name, points, role in shapes:
            base = np.array(costume["hat_col"]) * (238 if role == "crown" else 203)
            draw.polygon([tuple(p) for p in points], fill=tuple(base.astype(int)), outline=(30, 28, 40))
    return resize_rgb(image, size), fig

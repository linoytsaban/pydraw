"""Feather rows and concentric facial discs for a perched owl."""

import numpy as np
from .drawing import F, blur, mix, rgb, sstep, tint
from .landscape import Pen
from .woodland import backdrop, particles


def eyes(st, u, v):
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    spoke = 0.09 * np.sin(78 * a + 1.3 * r) + 0.062 * np.cos(133 * a - 2 * r)
    eye = rgb("fda712") * (0.83 + 0.31 * v + spoke)[..., None]
    eye = mix(eye, rgb("532828"), sstep(0.842, 1.0, r))
    eye = mix(eye, rgb("080812"), sstep(0.697, 0.659, r))
    eye += np.exp(-(((v + 0.36 - 0.15 * r * r) / 0.227) ** 2))[..., None] * rgb("113366")
    glint = np.exp(-((u + 0.32) ** 2 + (v + 0.36) ** 2) * 41)
    glint += np.exp(-((u + 0.09) ** 2 + (v + 0.191) ** 2) * 171)
    return eye + glint[..., None] * 1.8


def plumage(st, base, light, dark, x, y):
    p = np.abs(x)
    shape = np.hypot(x / 0.228, (y - 0.583) / 0.321)
    wing = np.hypot((p - 0.216 + 0.186 * (y - 0.557)) / 0.077, (y - 0.631) / 0.263)
    wing = np.minimum(wing, np.hypot((p - 0.161) / 0.078, (y - 0.517) / 0.153))
    long = np.minimum(wing, shape)
    # A half-step offset on alternating rows, and drooping feather tips.
    column = x * 18 + 0.42 * np.sin(28 * y)
    t = y * 22 - 0.36 * np.cos(6.28 * column)
    feathers = 0.37 + 0.21 * np.cos(t * 6.28) + 0.161 * np.sin(column * 6.28)
    feathers += 0.23 * st.noise(574, 82, 148, 3)
    mark = sstep(0.705, 0.914, feathers) * sstep(0.53, 0.774, y)
    feathers = np.clip(feathers, 0, 1)
    coat = mix(base, light, (0.92 - 0.75 * p / 0.28) + 0.139 * feathers)
    coat = mix(coat, dark, mark)
    bars = 0.56 + 0.185 * np.sin(142 * y - 43 * p + 1.76 * feathers) + 0.147 * st.noise(575, 114, 38, 2)
    coat = mix(coat, mix(base, dark, bars), sstep(1.041, 0.84, wing))
    coat *= (0.68 + 0.29 * np.sqrt(np.maximum(0, 1 - long * long)) - 0.25 * sstep(0.699, 0.938, y))[..., None]
    return coat, sstep(1.02, 0.978, long)


def render(st):
    obj = st.items("owl")[0]
    snowy = st.has("snowy owl|white owl|arctic owl")
    st.notes.update(animal="owl", plumage="snowy" if snowy else "barred")
    base = rgb("c7cedc") if snowy else tint(obj.get("color") if obj.get("color_explicit") else None, "905436")
    light = rgb("fff5d9") if not snowy else rgb("ffffff")
    dark = rgb("333753") if snowy else rgb("231c27")
    x, y = st.x - 0.5, st.y
    img = backdrop(st)
    if st.has("moon|moonlit|moonlight|lunar|crescent"):
        d = np.hypot(x - 0.297, y - 0.155)
        disk = sstep(0.107, 0.104, d)
        if st.has("crescent"):
            disk *= sstep(0.102, 0.105, np.hypot(x - 0.334, y - 0.135))
        moon = rgb("fff5cf") - (sstep(0.641, 1.97, st.noise(572, 32, 32, 4)) * 0.133)[..., None]
        img += np.exp(-d * 7.13)[..., None] * rgb("92b0c8") * 0.71
        img = mix(img, moon, disk)
    pen = Pen(img)
    pen.line(
        [(0, 0.972), (0.364, 0.851), (0.588, 0.837), (0.797, 0.856), (0.933, 0.792), (1, 0.764)],
        rgb("20192a"),
        0.069,
    )
    pen.line(
        [(0, 0.953), (0.364, 0.831), (0.588, 0.817), (0.797, 0.835), (0.933, 0.768), (1, 0.742)],
        rgb("755040"),
        0.014,
    )
    pen.line([(0.098, 0.926), (0.126, 0.764), (0.082, 0.629), (0.037, 0.609)], rgb("231c2b"), 0.016)
    pen.line([(0.09, 0.671), (0.122, 0.56)], rgb("231c2b"), 0.007)
    pen.line([(0.872, 0.799), (0.821, 0.657), (0.875, 0.546)], rgb("231c2b"), 0.013)
    if st.has(r"snow\w*|winter"):
        pen.line(
            [(0, 0.924), (0.361, 0.811), (0.588, 0.801), (0.797, 0.818), (0.933, 0.757), (1, 0.728)],
            rgb("b4cdee"),
            0.027,
        )
    body, coverage = plumage(st, base, light, dark, x, y)
    coverage *= sstep(0.884, 0.806, y)
    img = mix(pen.array(), body, coverage)
    slope = st.rng(577).uniform(-0.139, 0.139)
    u = (x + 0.012) * np.cos(slope) + (y - 0.36) * np.sin(slope)
    v = -(x + 0.012) * np.sin(slope) + (y - 0.36) * np.cos(slope)
    u, v = u.astype(F), v.astype(F)
    p = np.abs(u)
    d = np.hypot(u / 0.308, v / 0.254)
    r = np.hypot((p - 0.126) / 0.162, v / 0.192)
    disk = np.minimum(d, r)
    a = np.arctan2(v, p - 0.126)
    tip = np.clip((-v - 0.113) / 0.161, 0, 1)
    tufts = np.abs(p - 0.20 - 0.094 * tip) / (0.017 + 0.085 * (1 - tip))
    tufts = np.hypot(tufts, np.maximum(0, -v - 0.266) / 0.029)
    tufts = np.maximum(tufts, (v + 0.195) / 0.124)
    if not snowy:
        disk = np.minimum(disk, tufts)
    wisps = st.noise(578, 142, 169, 3)
    ragged = 0.016 * wisps
    filaments = np.cos(194 * a + 3.75 * r + 1.01 * wisps)
    brow = sstep(-0.024, 0.006, -v - 0.05 + 0.36 * p) * sstep(0.089, 0.032, -v - 0.05 + 0.36 * p)
    scallop = 0.412 + 0.257 * np.cos(40 * r + 0.861 * wisps) + 0.21 * filaments
    mask = sstep(1.04, 0.839, r + ragged)
    face = mix(base, dark, (0.27 + 0.14 * wisps + 0.107 * filaments))
    face = mix(face, mix(base, light, 0.426 + 0.417 * scallop), mask)
    face = mix(face, dark, sstep(0.64, 0.419, r) * 0.93)
    face = mix(face, light, brow * (0.764 + 0.114 * wisps))
    face *= (0.963 - 0.17 * u / 0.31 - 0.14 * v / 0.26 + 0.066 * filaments)[..., None]
    e = 0.079
    for side in (-1, 1):
        ex, ey = (u - 0.123 * side) / e, v / e
        eye = eyes(st, ex, ey)
        face = mix(face, eye, sstep(1.021, 0.986, np.hypot(ex, ey)))
    beak = np.maximum(0, 0.046 - 0.36 * (v - 0.03))
    inside = sstep(0.005, -0.003, p - beak) * sstep(0.031, 0.078, v) * sstep(0.192, 0.174, v)
    tip = mix(rgb("eda643"), rgb("452121"), sstep(-0.037, 0.031, u))
    tip *= sstep(0.196, 0.062, v)[..., None]
    face = mix(face, tip, inside)
    img = mix(img, face, sstep(1.016, 0.975, disk + ragged))
    pen = Pen(img)
    for side in (-1, 1):
        for k in range(3):
            a = 0.491 + 0.104 * side + 0.029 * k
            b = 0.839 - 0.009 * side
            pen.oval(a, b, 0.015, 0.036, rgb("b46629"))
            pen.oval(a - 0.003, b - 0.006, 0.011, 0.026, rgb("dda246"))
            pen.poly([(a - 0.009, b + 0.021), (a + 0.01, b + 0.022), (a - 0.006, b + 0.054)], dark)
    img = blur(pen.array(), 0.476)
    if st.has("night|moon|moonlight|moonlit"):
        img = mix(img, img * rgb("a0bdfa"), sstep(0.09, 0.22, v) + 0.23 * sstep(0.18, 0.0, v))
    return particles(st, img)

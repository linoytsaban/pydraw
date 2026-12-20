"""The Studio camera on a still life. Vessels and fruit share a lit tabletop."""

import numpy as np
from .drawing import F, blur, mix, rgb, sstep, tint
from .pottery import Item, cast, SINE, COSINE
from ..figure.studio.field import vnoise
from ..figure.studio.model import grade
from ..figure.studio.photography import paper


DEFAULT = dict(
    apple="bc1820",
    pear="a9b32c",
    orange="f37409",
    lemon="ffd81d",
    teapot="285eb6",
    cup="e1dbcb",
    vase="357e82",
)
TABLE = set(DEFAULT) | {"tea", "coffee"}


def layout(st):
    """Use object order, count, explicit colours and relative positions from prepare()."""
    rng = st.rng(832)
    items = []
    cup = st.items("cup")
    for i, entry in enumerate(st.entities):
        kind = entry["concept"]
        if kind not in TABLE:
            continue
        if kind in ("tea", "coffee"):
            if cup and entry["word"] in ("coffee", "tea"):
                continue
            kind = "cup"
        named = entry.get("color") if entry.get("color_explicit") else None
        pigment = tint(named, DEFAULT[kind])
        if kind == "lemon" and named in ("yellow", None):
            pigment = rgb("ffd114")
        if kind == "apple" and named == "green":
            pigment = rgb("79b332")
        for _ in range(entry["count"]):
            obj = Item(i, kind, pigment)
            obj.yaw = rng.uniform(-0.38, 0.38) if obj.fruit else rng.uniform(-0.09, 0.09)
            obj.leaves = not st.has("without leaves|without a leaf|no leaves") and (
                st.has("leaf|leaves") or (obj.kind in ("pear", "apple") and len(items) == 0)
            )
            items.append(obj)
    if st.astra:
        from .drawing import left_to_right
        order = left_to_right([it.entity for it in items], st.relations)
        items.sort(key=lambda it: order.index(it.entity))
    for a, rel, b in (() if st.astra else st.relations):
        if rel not in ("right_of", "left_of"):
            continue
        ia = [k for k, it in enumerate(items) if it.entity == a]
        ib = [k for k, it in enumerate(items) if it.entity == b]
        if ia and ib and ((ia[0] < ib[0]) == (rel == "right_of")):
            items[ia[0]], items[ib[0]] = items[ib[0]], items[ia[0]]
    major = max(items, key=lambda o: o.height * o.radius)
    others = [o for o in items if o is not major]
    ground = 0.752
    if len(items) == 1:
        major.scale = min(
            0.244, 0.51 / major.height, 0.35 / (2.55 if major.kind == "teapot" else major.radius)
        )
        major.x = 0.447 if major.kind == "cup" else 0.491
        ground = 0.693 if major.kind == "teapot" else 0.752
    elif not major.fruit and all(o.fruit for o in others) and not (
        st.astra and any(r in ("left_of", "right_of") for _, r, _ in st.relations)
    ):
        # Behind a crescent of smaller fruit, with room for the spout.
        scale = min(0.148, 0.49 / major.height, 0.46 / len(others))
        major.scale = scale
        flip = 1 if items[0] is major else -1
        major.x = 0.5 - (0.096 if major.kind == "teapot" else 0.114) * flip
        major.z = -0.145
        for k, obj in enumerate(others):
            obj.scale = scale * rng.uniform(0.69, 0.78)
            u = k / max(1, len(others) - 1)
            obj.x = 0.5 + flip * (
                (0.212 if len(others) == 1 else 0.282) - u * min(0.219 * (len(others) - 1), 0.55)
            )
            obj.z = (0.035 + 0.21 * u) + 0.026 * rng.uniform(-1, 1)
        ground = 0.727
    else:
        widths = np.array([{"teapot": 4.89, "cup": 2.87}.get(obj.kind, 2.17 * obj.radius) for obj in items])
        factor = min(0.85 / sum(widths), 0.52 / major.height)
        total = widths.sum() * factor
        for k, obj in enumerate(items):
            obj.scale = factor * rng.uniform(0.94, 1.01)
            obj.x = (1 - total) / 2 + factor * (widths[:k].sum() + widths[k] / 2)
            if obj.kind == "cup":
                obj.x -= 0.25 * factor
            obj.z = (0.066 if k % 2 == 0 else -0.088) + rng.uniform(-0.027, 0.027)
        ground = 0.634 + min(0.16, 0.73 * factor)
    for a, rel, b in st.relations:
        if rel == "in_front_of" or rel == "behind":
            for it in items:
                if it.entity in (a, b):
                    it.z = 0.175 if ((it.entity == a) == (rel == "in_front_of")) else -0.14
    if st.astra:
        st.notes["centers"] = [float(obj.x) for obj in items]
    st.notes["objects"] = [obj.kind for obj in items]
    return items, ground


def shadow(x, y, z, items, side, skip=None):
    """Project the volume of each neighbor towards the table or another object."""
    light, contact = np.ones_like(x), np.ones_like(x)
    for obj in items:
        if obj is skip:
            continue
        r = obj.scale * obj.radius
        h = obj.scale * obj.height * 0.455
        dx, dy, dz = (obj.x - x) / r, (h - y) / h, (obj.z - z) / r
        vy = 0.705 * r / h
        d = np.maximum(0, (dx * side + dy * vy + dz * 0.45) / (1 + vy * vy + 0.45**2))
        miss = np.sqrt((dx - side * d) ** 2 + (dy - vy * d) ** 2 + (dz - 0.45 * d) ** 2)
        soft = 0.068 + 0.155 * d
        light *= 0.036 + 0.964 * sstep(1 - soft, 1 + soft, miss)
        contact *= 1 - 0.91 * np.exp(-(dx * dx + dz * dz) * 1.28 - np.abs(y / h) * 1.9)
    return light, contact


def room(st, items, ground):
    x, y = st.x, st.y
    z = (y - ground) / SINE
    side = st.side
    u = 0.5 + side * (x - 0.5)
    plaster = st.noise(801, 5, 7, 6, 0.63)
    light = np.exp(-(((u - 0.77) / 0.58) ** 2 + ((y - 0.3) / 0.49) ** 2))
    background = paper(st.words)
    wall = background[1] if background else rgb("163036")
    wall = wall * (0.056 + 0.68 * light + 0.017 * plaster)[..., None]
    if st.has("window|sunlight|golden hour|sunlit|morning"):
        panes = x + side * 0.55 * y
        grid = ((np.mod(panes, 0.45) < 0.392) & (np.mod(y + 0.075 * x, 0.405) < 0.36)).astype(F)
        panes = blur(grid * sstep(0.59, 0.71, u + 0.46 * y), st.n * 0.015)
        wall += panes[..., None] * rgb("e09654") * 0.34
    stone = st.has("marble|stone")
    noise = st.noise(802, 14, 99, 4)
    if st.astra and st.has("tablecloth|table cloth"):
        # Foreshorten a woven check toward the rear edge of the table.
        repeat = 0.119 + 0.071 * z
        warp = np.sin(6.283 * (x - 0.5) / repeat)
        weft = np.sin(47 * z / (1 + 0.31 * z))
        check = (sstep(-0.12, 0.12, warp) + sstep(-0.12, 0.12, weft)) * 0.5
        wood = mix(rgb("fff4dd"), rgb("b73537"), check) * (0.87 + 0.025 * noise)[..., None]
        st.notes["surface"] = "tablecloth"
    elif stone:
        vein = np.abs(0.6 * np.sin(5 * x + 3 * y) + 0.33 * st.noise(803, 5, 4, 6, 0.56))
        intensity = 0.80 + 0.044 * noise - 0.43 * np.exp(-vein * 28)
        wood = rgb("b9aea4") * intensity[..., None]
    else:
        knot = np.hypot((x - 0.204) * 1.41, (z - 0.365) * 7.5)
        grain = (
            3.6 * np.sin(6 * z + st.noise(803, 3, 8, 3)) + 168 * z + 0.51 * noise + 17 * np.exp(-knot * 2.7)
        )
        grain += 0.59 * np.sin(grain * 1.8)
        fiber = st.noise(804, 11, 384, 2)
        strength = 0.61 + 0.079 * np.sin(grain) + 0.085 * noise + 0.075 * fiber
        join = np.abs(np.mod(z + 0.034 * x, 0.612) - 0.306)
        strength *= 0.48 + 0.52 * sstep(0.0, 0.008, join)
        wood = mix(rgb("402215") ** 2, rgb("a86f3d") ** 2.12, np.clip(strength, 0, 1.18))
    shadowing, contact = shadow(x, 0 * x, z, items, side)
    incoming = np.exp(-(((u - 0.75) / 0.91) ** 2 + ((y - 0.76) / 0.49) ** 2))
    bounce = rgb("93b7ec") * 0.086
    desk = wood * (bounce + rgb("ffda9f") * (incoming * shadowing)[..., None])
    desk += ((0.026 + 0.007 * noise) * incoming * shadowing)[..., None]
    desk *= contact[..., None]
    back = ground - 0.171
    return mix(wall, desk, sstep(back - 0.003, back + 0.003, y)), np.where(y > back, z, -8.0)


def diffuse_color(st, obj, coords, parts):
    x, y, z = coords
    u = np.arctan2(x, z)
    key = st.seed % 249
    pores = vnoise(x * 91, y * 91, z * 91 + key) - 0.5
    cells = vnoise(x * 17, y * 17, z * 17 + key) - 0.5
    mottling = vnoise(x * 4.8, y * 4.8, z * 4.8 + key) - 0.5
    paint = np.broadcast_to(obj.pigment**2.2, (len(x), 3)).copy()
    if obj.fruit:
        paint *= (1 + 0.16 * cells + 0.13 * pores + 0.17 * mottling)[:, None]
        if obj.kind == "apple":
            # Fine radial striping, bloom, and lenticels around the poles.
            stripe = vnoise(28 * np.sin(u), 28 * np.cos(u), y * 2.4 + key)
            roots = sstep(0.65, 1.0, stripe + 0.3 * cells)
            paint = mix(paint, rgb("efa32a") ** 2.2, roots * 0.11)
            paint = mix(paint, rgb("fae19c"), sstep(0.386, 0.48, pores) * 0.38)
        if obj.kind == "pear":
            paint = mix(paint, rgb("612d18") ** 2, sstep(0.31, 0.46, pores) * 0.92)
        if obj.kind in ("lemon", "orange"):
            paint *= 1 + 0.34 * pores[:, None]
        paint[parts == 1] = rgb("552b0c") ** 2.2
        veins = 0.5 + 0.5 * np.cos(94 * z + 18 * x)
        leaves = mix(rgb("174a0d") ** 2, rgb("8fb425") ** 2, 0.48 + 0.12 * veins + 0.33 * mottling)
        paint[parts == 2] = leaves[parts == 2]
    else:
        paint *= (1 + 0.076 * pores + 0.095 * cells)[:, None]
        if st.has(r"speckled|stoneware|handmade"):
            paint[pores > 0.365] *= 0.24
        if st.has("striped|stripes"):
            paint[np.cos(y * 15) > 0.3] = rgb("fff8ef") ** 2.2
        if st.has(r"floral|decorated|blue and white|porcelain"):
            band = y - obj.height * 0.41
            petals = np.cos(7 * np.arctan2(band * 2.6, 0.83 * np.sin(5 * u)))
            pattern = np.hypot(band * 3.3, 0.9 * np.sin(5 * u)) < 0.42 + 0.16 * petals
            pattern |= np.abs(band - 0.35 * np.sin(u * 10)) < 0.019
            pattern |= np.abs(np.abs(band) - 0.39) < 0.022
            paint[pattern] = rgb("ecf4e7") ** 2 if obj.pigment[2] > obj.pigment[0] else rgb("193b8c") ** 2
        lip = (obj.kind == "cup") & (y > 1.853)
        lip |= (obj.kind == "vase") & (y > 3.558)
        lip |= (obj.kind == "teapot") & ((np.abs(y - 2.076) < 0.024) | (y > 2.391))
        paint[lip] = rgb("d2943e") ** 2.1
        paint[parts == 3] = rgb("4d2209") ** 2.2 if st.has("tea") else rgb("210c04") ** 2.2
    return paint, pores


def shade(st, obj, coords, parts, normal, z, items, x):
    """Warm window and cool fill. Reflect the window and bounce light off the table."""
    local_x, height, local_z = coords
    paint, pores = diffuse_color(st, obj, coords, parts)
    y = height * obj.scale
    shadowing, contact = shadow(x, y, z, items, st.side, obj)
    key = np.array([st.side, 0.705, 0.45], F)
    key /= np.linalg.norm(key)
    view = np.array([0, SINE, COSINE], F)
    nx, ny, nz = normal.T
    normal = normal.copy()
    micro = 0.066 if obj.kind in ("orange", "lemon") else 0.018 if obj.fruit else 0.004
    normal[:, 0] += micro * pores
    normal[:, 1] += micro * (vnoise(local_x * 102, height * 102, local_z * 102) - 0.5)
    ndl = normal @ key
    eye = np.clip(normal @ view, 0, 1)
    occ = 0.21 + 0.79 * sstep(-0.16, 0.69, height)
    if obj.kind in ("cup", "vase"):
        inside = (local_x * nx + local_z * nz < 0) & (height > obj.height * 0.51)
        occ[inside] *= 0.49
    if obj.kind in ("apple", "orange", "pear"):
        occ *= 1 - 0.66 * np.exp(-(local_x**2 + local_z**2) * 15) * sstep(0.91, 1.48, height)
    light = np.maximum(0, (ndl + 0.087) * 0.926) ** 1.32 * shadowing
    cool = 0.082 + 0.131 * np.maximum(0, ny) + 0.058 * np.maximum(0, -st.side * nx)
    lighting = light[:, None] * rgb("ffdda3") * 1.82 + cool[:, None] * rgb("77bafa")
    lighting += (np.maximum(0, -ny) ** 2 * 0.61)[:, None] * rgb("ee7830")
    color = paint * lighting * occ[:, None]
    reflection = 2 * eye[:, None] * normal - view
    rx, ry, rz = reflection.T
    # Two panes in the bright window, a large diffuse panel opposite it.
    u = st.side * rx - 0.92 * rz
    v = ry - 0.48
    glass = sstep(0.485, 0.415, abs(u - 0.182)) * sstep(0.46, 0.385, abs(v))
    glass *= 0.18 + 0.82 * sstep(0.038, 0.067, abs(u - 0.19))
    glass *= 0.2 + 0.8 * sstep(0.038, 0.067, abs(v + 0.018))
    glass *= sstep(0.02, 0.31, rz)
    rough = np.exp(-5.3 * ((reflection - key) ** 2).sum(axis=1))
    if obj.fruit:
        shine = 0.096 * rough + 0.056 * glass + 0.095 * rough**3
        if obj.kind in ("lemon", "orange"):
            shine *= (0.44 + 1.53 * np.maximum(0, pores)) ** 2
        shine[parts > 0] *= 0.47
    else:
        shine = 0.67 * glass + 0.21 * rough + 1.48 * rough**10
    color += (shine * shadowing * occ)[:, None] * rgb("ffedcf")
    fresnel = 0.021 + 0.54 * (1 - eye) ** 4
    bounce = mix(rgb("553829"), rgb("82a2ce"), sstep(-0.34, 0.15, ry))
    bounce += (0.34 * sstep(0.54, 0.83, -st.side * rx) * sstep(-0.08, 0.39, ry))[:, None] * rgb("a9e5ff")
    color += (fresnel * occ)[:, None] * bounce
    color += (sstep(0.7, 1.0, -nx * st.side) * sstep(-0.13, 0.81, ny) * 0.083)[:, None] * rgb("a2cdff")
    if obj.kind == "cup":
        coffee = parts == 3
        r = np.hypot(local_x, local_z)
        foam = sstep(0.738, 0.981, r + 0.13 * pores)
        liquid = mix(rgb("1d0c08") ** 2, rgb("572306") ** 2, 0.4 + 0.4 * pores)
        liquid += foam[:, None] * rgb("bd6b2d") ** 2
        glare = sstep(0.43, 0.67, local_x * st.side - local_z * 0.43)
        liquid += (0.012 + 0.21 * glare)[:, None] * rgb("9fb1bb")
        color[coffee] = liquid[coffee]
    return color * (0.24 + 0.76 * contact[:, None])


def render(st):
    items, ground = layout(st)
    img, depth = room(st, items, ground)
    for obj in items:
        index, z, normals, coords, parts = cast(st, obj, ground)
        hit = z > depth[index]
        rows, cols = (a[hit] for a in index)
        radiance = shade(st, obj, coords, parts, normals, z, items, st.x[index])
        img[rows, cols] = radiance[hit]
        depth[rows, cols] = z[hit]
    if st.has("steaming|hot|steam|mist"):
        for obj in items:
            if obj.kind not in ("teapot", "cup"):
                continue
            cx = obj.x + (2.4 * obj.scale if obj.kind == "teapot" else 0)
            cy = ground - obj.scale * (2.1 if obj.kind == "teapot" else 1.8) * COSINE + obj.z * SINE
            distance = np.maximum(0, cy - st.y)
            turbulence = st.noise(830, 18, 18, 4)
            smoke = np.zeros_like(distance)
            for i in range(6):
                width = obj.scale * (0.025 + 0.49 * distance)
                u = (
                    st.x
                    - cx
                    + obj.scale
                    * (0.112 * (i - 2.5) + 0.18 * np.sin(32 * distance + i * 0.66) + 0.122 * turbulence)
                )
                smoke += np.exp(-((u / width) ** 2))
            smoke *= sstep(0.0, 0.04, distance) * np.exp(-8 * distance)
            img += smoke[..., None] * rgb("e0eaff") * 0.18
    im = grade(np.maximum(img, 0), 4.28 - depth, aperture=0, seed=st.seed % 2**32, expo=0.97)
    return np.array(im, dtype=F) / 255

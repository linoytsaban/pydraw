"""Project the same relief and finish functions onto arbitrary PyDraw object masks."""

import re
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from .canvas import Image
from .fields import sat
from .coatings import FINISH, wet, dew, material, finish, color
from .gbuf import gbuffer

# Protect material phrases from becoming additional entities in the layout.
_SPECIAL = (
    r"\b(?:made (?:out )?of |covered (?:with|in) )?(?:"
    + "|".join(FINISH)
    + r"|wet|dewy|dew|droplets?|raindrops?|emerald|rain-soaked)\b"
)


def body(text):
    cleaned = re.sub(_SPECIAL, " ", text.lower())
    return " ".join(cleaned.split())


def scopes(text):
    return re.split(
        r"\b(?:and|beside|next to|near|behind|in front of|under|above|to the (?:left|right) of|on top of)\b|,",
        text.lower(),
    )


def render(text, seed, size, variation):
    from PIL import Image as PILImage

    from . import optics, ornament

    balls = optics.plan(text)
    if balls:
        return optics.render(text, seed, size, variation, balls)
    clauses = scopes(text)
    patterns = [ornament.parse(s) for s in clauses]
    clean = body(text)
    for clause, pattern in zip(clauses, patterns):
        if pattern.design:
            clean = clean.replace(body(clause), body(pattern.host), 1)
    g = gbuffer(clean, seed, size, variation)
    out = g.rgb.astype("f") / 255
    base = out.copy()
    designs = []
    assignments = []
    used = {}
    for oid, o in g.objects.items():
        hit = g.obj == oid
        ys, xs = np.nonzero(hit)
        if len(xs) < 10:
            continue
        # A local chart allows the same pattern to wrap a small cup or a large animal.
        sl = np.s_[
            max(0, ys.min() - 3) : ys.max() + 4, max(0, xs.min() - 3) : xs.max() + 4
        ]
        mask = hit[sl]
        if min(mask.shape) < 3:
            continue
        names = [o.get("word"), o["concept"]]
        match = [
            p
            for p in patterns
            if any(
                w and re.search(r"\b" + re.escape(w) + r"(?:s|es)?\b", p.host)
                for w in names
            )
        ]
        k = used.get(o["concept"], 0)
        used[o["concept"]] = k + 1
        pattern = match[min(k, len(match) - 1)] if match else None
        words = (
            pattern.host
            if pattern
            else (patterns[0].host if len(patterns) == 1 else "")
        )
        kind = finish(words)
        seed_i = (int(seed) + int(oid) * 65537) % 2**32
        yy, xx = np.indices(mask.shape, dtype="f")
        span = max(mask.shape)
        x, y = (
            (xx - mask.shape[1] * 0.5) * 2 / span,
            (yy - mask.shape[0] * 0.5) * 2 / span,
        )
        dist = distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
        height = gaussian_filter(np.sqrt(dist / span) * 0.51, max(1, span * 0.012))
        pigment = base[sl].copy()
        if "emerald" in words:
            pigment = (
                color(words, [0.04, 0.76, 0.5]) * (0.19 + 1.8 * g.value[sl])[..., None]
            )
        if kind == "natural" and o.get("material") == "scales":
            kind = "scales"
        if kind == "scales":
            pigment = pigment * 1.24
        normal = gaussian_filter(g.normal[sl], (1, 1, 0))
        coat = material(x, y, pigment, height, mask, kind, seed_i, words, normal)
        if kind in ("gold", "silver", "copper", "opal", "wood"):
            local = g.value[sl]
            contrast = local - gaussian_filter(local, max(1, span * 0.024))
            coat *= sat(0.79 + 1.35 * contrast + 0.3 * local)[..., None]
            # Keep the original inlaid eyes, seams and narrow ink marks.
            marks = sat((-contrast - 0.105) * 6) * sat(1.15 - local * 2)
            coat = coat * (1 - marks[..., None]) + pigment * marks[..., None]
        if kind == "natural" and not wet(words):
            coat = 0.68 * pigment + 0.32 * coat
        if pattern and pattern.design:
            coat, tag = ornament.decorate(pattern, seed_i, dist, normal, coat)
            if tag:
                designs.append((o["concept"], pattern.method, tag))
        coat = dew(coat, mask.astype("f"), seed_i, words)
        out[sl][mask] = coat[mask]
        assignments.append((o["concept"], kind, wet(words)))
    recipe = dict(text=text, seed=seed, size=size, style="surface", variation=variation)
    g.scene["surface"] = dict(
        recipe=recipe, layers=assignments, layout=clean, designs=designs
    )
    pixels = (sat(out) * 255 + 0.5).astype("uint8")
    if len(pixels) != size:
        pixels = np.asarray(
            PILImage.fromarray(pixels).resize((size, size), PILImage.Resampling.LANCZOS)
        )
    return Image(
        pixels,
        g.scene,
        g.trace + ["surface: " + str(assignments)] + [str(d) for d in designs],
        packed=True,
    )

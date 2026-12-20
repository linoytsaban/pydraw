"""Nasal profile in the plane of symmetry, with paired lateral cartilages."""

import numpy as np
from .field import ell, sstep, smin, smax

ROOT_Y = 0.055
ROOT_DEPTH = 0.353
TIP_Y = -0.126
BRIDGE = ROOT_Y - TIP_Y
PROJECTION = 0.089
ALA_WIDTH = 0.050
NOSTRIL_X = 0.033


def base_height(p):
    """Vertical anchor of the alar cartilage, independent of tip rotation."""
    return ROOT_Y - BRIDGE * p["nose_len"]


def landmarks(p, ax):
    base = base_height(p)
    tip = base + 0.012 * p["nose_turn"]
    radial = ax / p["nose_w"]
    dx = radial - NOSTRIL_X
    aperture = base - 0.034 + 0.20 * dx - 11.5 * dx * dx
    aperture += 0.0034 * p["nose_turn"]
    return radial, tip, aperture


def relief(p, front, x, y):
    """Blend one continuous dorsum with the orbital and maxillary planes."""
    radial, tip, aperture = landmarks(p, np.abs(x))
    base = base_height(p)
    turn = p["nose_turn"]
    t = (ROOT_Y - y) / (ROOT_Y - tip)
    # A rounded root blends into a sloping dorsum. Turn the slope to zero
    # over the cartilage at the tip, then roll in towards the philtrum.
    ascending = 0.5 * (t + np.sqrt(t * t + 0.011))
    # The top of the dome leaves the bridge at a shallow angle.
    height = 0.5 * (1.0 + ascending - np.sqrt((1.0 - ascending) ** 2 + 0.033))
    projection = PROJECTION * p["nose_proj"] + 0.020 * (p["nose_tip"] - 1)
    crest = ROOT_DEPTH + 0.004 * p["brow"] + projection * height
    crest -= 0.006 * np.exp(-(((t - 0.04) / 0.301) ** 2))
    crest += 0.0097 * p["nose_hump"] * np.exp(-(((t - 0.49) / 0.275) ** 2))
    # Flatten the bony plane just before the paired cartilages. The
    # supratip break is deeper on an upturned, less convex nose.
    crest -= (0.0036 + 0.0036 * turn) * np.exp(-(((y - tip - 0.044) / 0.031) ** 2))
    crest += 0.0033 * p["nose_tip"] * np.exp(-(((y - tip - 0.002) / 0.036) ** 2))
    # Let the bridge end just inside the cartilage. Its broader planes
    # support the wings, but never fill in the openings below the lobule.
    crest -= (projection - 0.013) * sstep(tip + 0.017, base - 0.041, y) ** 1.31
    # One dome on either side of the tip. Give the cartilage a medium
    # breadth while retaining a comparatively slender bony bridge.
    width = 0.0317 + 0.0084 * sstep(0.075, 0.71, t)
    dome = np.exp(-(((y - tip) / 0.034) ** 2))
    width += 0.0063 * p["nose_tip"] * dome
    support = sstep(-0.32, 0.04, t) * sstep(base - 0.059, base - 0.037, y)
    z = front + support * (crest - front) * np.exp(-((radial / width) ** 2))
    # The sidewall fans out from the edge of the bridge to the
    # upper cheek. It supports a continuous slope above the alar crease.
    sidewall = np.exp(-(((radial - 0.051) / 0.024) ** 2) - ((y - base - 0.047) / 0.052) ** 2)
    z += 0.0089 * sidewall
    z += 0.0126 * np.exp(-(((radial - ALA_WIDTH) / 0.024) ** 2) - ((y - base + 0.009) / 0.030) ** 2)
    # The connection to the cheek turns in before the wing rounds
    # forward. Its upper end fades gently into the nasal sidewall.
    recess = radial - ALA_WIDTH - 0.022 + 0.39 * (y - base) + 6.3 * (y - base) ** 2
    z -= 0.0051 * np.exp(-((recess / 0.013) ** 2) - ((y - base + 0.002) / 0.042) ** 2)
    return z


def dimensions(p):
    """Anchor the two lower lateral cartilages on the end of the dorsum."""
    base = base_height(p)
    tip = base + 0.012 * p["nose_turn"]
    apex = ROOT_DEPTH + 0.004 * p["brow"] + PROJECTION * p["nose_proj"] + 0.019 * (p["nose_tip"] - 1)
    wing = 0.375 + 0.189 * (apex - 0.444)
    return base, tip, apex, wing


def opening(p, radial, y, z):
    """Oblique nares. Negative distance is air inside the nose."""
    base, _, _, wing = dimensions(p)
    # Local axes from the external aperture towards the nasal cavity.
    dy = y - (base - 0.032 + 0.005 * p["nose_turn"])
    dz = z - (wing + 0.020)
    across = radial - NOSTRIL_X + 0.27 * dz
    up = 0.801 * dy + 0.599 * dz - 0.10 * across
    along = 0.801 * dz - 0.599 * dy
    d = ell(across, up, along, (0.0, 0.0, 0.0), (0.0141, 0.0101, 0.034))
    return d, along


def cartilage(p, ax, y, z, skin):
    """A paired dome, lateral wings, columella and two real nasal openings."""
    base, tip, apex, wing = dimensions(p)
    radial = ax / p["nose_w"]
    bulb = p["nose_tip"]
    dome_x = radial / bulb
    # The domes meet over the septum with a shallow central break.
    # The long axis of the lobule tips up from the columella.
    # This turns the underside into the philtrum on a gradual slope.
    radius = 0.049
    angle = 0.235 + 0.065 * p["nose_turn"]
    local_y = y - angle * (z - (apex - 0.033))
    centre = (0.010, tip + 0.0002, apex - radius)
    size = (0.0271, 0.0312, radius)
    right = ell(dome_x, local_y, z, centre, size)
    left = ell(-dome_x, local_y, z, centre, size)
    dome = smin(right, left, 0.017)
    # The ala tucks in behind the tip, flaring toward the nasolabial fold.
    flank = z - wing
    flare = radial + 0.234 * flank
    ala = ell(flare, y - 0.112 * flank, z, (ALA_WIDTH, base - 0.013, wing), (0.0218, 0.0264, 0.0366))
    # A sloping strip between the openings supports a slightly hanging base.
    dz = z - (wing + 0.014)
    septum = ell(radial, y - 0.412 * dz, dz, (0.0, base - 0.025, 0.0), (0.0126, 0.019, 0.036))
    nose = smin(smin(dome, septum, 0.019), ala, 0.021)
    # The groove between the wing and lobule crosses the lateral
    # cartilage on a diagonal and ends above the nostril.
    groove = radial - 0.036 + 0.28 * (y - base)
    nose += 0.0033 * np.exp(-((groove / 0.009) ** 2) - ((y - base + 0.002) / 0.020) ** 2)
    face = smin(skin, nose, 0.0155)
    air, _ = opening(p, radial, y, z)
    return smax(face, -air, 0.0055)


def nostrils(p, ax, y, z):
    """Ambient light falls off with distance into the two apertures."""
    d, along = opening(p, ax / p["nose_w"], y, z)
    return sstep(0.009, -0.001, d) * sstep(0.020, -0.009, along)

"""SDF portrait pilot: one sculpted distance field, raymarched and lit on CPU with numpy.

Pure code: every number below is a hand-set proportion in head units (chin ~ -0.45, crown ~ 0.57).
"""

import numpy as np
from PIL import Image

from .acting import Muscles
from .strands import Camera
from . import eyes, lips, skin, ear, nose, hair as grooming, wardrobe, beard as facial_hair
from .field import F, ell, rcone, smax, smin, fbm, vnoise, normalize, sstep


def coordinates(x, y, z):
    """Fast path for a ray batch, or broadcast a point, line or volume."""
    if (
        isinstance(x, np.ndarray)
        and isinstance(y, np.ndarray)
        and isinstance(z, np.ndarray)
        and x.shape == y.shape == z.shape
    ):
        return x, y, z
    return np.broadcast_arrays(x, y, z)


# ---------------------------------------------------------------- the subject
IDENT = dict(
    face_w=1.0,
    jaw_w=1.0,
    face_len=1.0,
    chin=0.0,
    cheek=1.0,
    brow=0.0,
    nose_len=1.0,
    nose_w=1.0,
    nose_proj=1.0,
    nose_hump=0.0,
    nose_tip=1.0,
    nose_turn=0.0,
    lip_full=1.0,
    mouth_w=1.0,
    cupid=1.0,
    lip_balance=0.0,
    eye_size=1.0,
    eye_open=1.0,
    eye_tilt=0.0,
    eye_shape=0.0,
    hood=0.0,
    silver_hair=None,
    silver_beard=False,
    blush=0.0,
    gloss=0.0,
    bag=0.18,
    under_eye=0.21,
    inner_fold=0.36,
    lid_arc=0.0,
    hairline=0.0,
    cheek_pad=0.0,
    brow_height=0.0,
    brow_tail=0.0,
    brow_peak=1.38,
    brow_spread=0.0,
    crease=1.0,
    lash=1.0,
    rest_curve=0.0,
    lip_tint=0.0,
    pout=1.0,
    brow_arch=1.0,
    eye_sep=1.0,
    age=0.0,
    weight=0.0,
    smile=0.0,
    freckles=1.0,
    chin_width=1.0,
    chin_length=0.0,
    ramus=0.0,
    ear_size=1.0,
    cheek_width=0.0,
    fold_depth=1.0,
    cheek_y=0.0,
    eye_depth=0.0,
    brow_thickness=1.0,
    angle=0.0,
    mouth_y=0.0,
    axis_bend=0.0,
    chin_shift=0.0,
    side_balance=0.0,
    brow_balance=0.0,
    mouth_bias=0.0,
    socket_tilt=0.0,
    dimples=False,
    cleft=False,
    beauty_mark=None,
)


class Head:
    def __init__(
        self,
        yaw=25.0,
        pitch=-4.0,
        roll=2.0,
        hair="long",
        gaze=(0.0, 0.0),
        skin=(0.86, 0.66, 0.55),
        hair_col=(0.30, 0.19, 0.12),
        iris=(0.40, 0.26, 0.15),
        cloth=(0.55, 0.60, 0.66),
        sex="f",
        ident=None,
        part=0.07,
        seed=0,
        light_side=None,
        wavy=False,
        spec=None,
        curls=False,
        fringe=None,
        garment="crew",
        torso_yaw=None,
        beard=None,
        beard_col=None,
        glasses=None,
        lipstick=None,
    ):
        self.curls = curls or hair == "curly"
        self.fringe = fringe
        self.wavy = (wavy or self.curls) and hair in ("long", "bob", "ponytail")
        self.light, self.paper, self.pattern = "studio", None, None
        self.light_side = light_side or (1 if yaw >= 0 else -1)
        self.yaw, self.pitch, self.roll = np.radians(yaw), np.radians(pitch), np.radians(roll)
        self.hair, self.part, self.seed = hair, part, seed
        self.p = dict(IDENT, **(ident or {}))
        p = self.p

        def lin(c):
            return np.array(c, F) ** 2.2  # inputs are sRGB

        hc = np.array(hair_col, F)
        g_ = 0 if p.get("hair_dye") else 0.75 * sstep(0.45, 0.95, p["age"])
        hc = hc * (1 - g_) + np.array([0.56, 0.54, 0.52], F) * g_
        self.skin, self.hair_col, self.iris, self.cloth = map(lin, (skin, hc, iris, cloth))
        # Palette swatches are display colours. The brightest skin still
        # absorbs part of the incident light. Reserve the top of the
        # film curve for the specular image of the source.
        lightness = sstep(0.125, 0.74, self.skin.mean())
        self.skin *= 1.105 - 0.615 * lightness
        self.skin *= np.array([0.993, 1.034, 1.114], F) - lightness * np.array([0.0, 0.187, 0.237], F)
        self.lipstick = lin(lipstick) if lipstick is not None else None
        self.beard = beard
        self.beard_col = lin(beard_col) if beard_col is not None else self.hair_col
        self.sex = sex
        self.garment = garment
        torso_angle = np.radians(yaw * 0.35 if torso_yaw is None else torso_yaw)
        self.torso = F(np.cos(torso_angle)), F(np.sin(torso_angle))
        self.turn = F(np.sin(self.yaw - torso_angle))
        front = F(np.cos(self.yaw - torso_angle))
        width = 0.137 + 0.018 * (self.sex == "m")
        self.mastoids = [
            (side * width * front - 0.052 * self.turn, -0.235, -0.052 * front - side * width * self.turn)
            for side in (-1, 1)
        ]
        cy, sy = np.cos(self.yaw), np.sin(self.yaw)
        cp, sp = np.cos(self.pitch), np.sin(self.pitch)
        cr, sr = np.cos(self.roll), np.sin(self.roll)
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
        Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
        self.R = (Ry @ Rx @ Rz).astype(F)  # local -> world
        self.Rn = self.R.T  # world -> local
        ex = 0.122 * p["eye_sep"]
        self.E = [np.array([s * ex, 0.046, 0.2785 + p["eye_depth"]], F) for s in (-1, 1)]
        self.er = 0.0601 * p["eye_size"]
        self.earrings = None
        self.frames = None
        if glasses is not None:
            from .spectacles import Frames

            self.frames = Frames(glasses, ex)
        self.action = Muscles(spec, p, seed)
        self.aim(gaze)
        self.grid = self.relief_grid = None
        self.locks = grooming.make_locks(self)

    def aim(self, gaze):
        """Set the eyes and the eyelids together, before tracing."""
        self.gaze = gaze
        self.eye_shift = np.clip(gaze[1], -0.34, 0.34) * self.er
        # The upper lid follows the descending cornea farther than the
        # lower one, and its lashes travel down over the eye with it.
        self.downcast = float(sstep(-0.002, -0.014, self.eye_shift))

    def to_local(self, x, y, z):
        # head pivots around the top of the neck
        p = self.p
        px, py, pz = x, y + 0.30, z + 0.02
        R = self.Rn
        lx = R[0, 0] * px + R[0, 1] * py + R[0, 2] * pz
        ly = R[1, 0] * px + R[1, 1] * py + R[1, 2] * pz - 0.30
        lz = R[2, 0] * px + R[2, 1] * py + R[2, 2] * pz - 0.02
        ly = np.where(ly < 0.05, 0.05 + (ly - 0.05) / (0.958 * p["face_len"]), ly)  # lower face length
        # identity widths: face below the brow, jaw below the mouth (coordinate warp, near-Lipschitz)
        if p["axis_bend"] or p["chin_shift"]:
            lx = lx - self.centreline(ly, lz)
        return lx / self.width(ly), ly, lz

    def centreline(self, y, z):
        """A shallow C or S curve from the nasal root to the chin.

        The lower jaw can settle a little off-centre even with a
        straight nose. The skull behind the ears is left stationary.
        """
        across = sstep(0.096, 0.32, z)
        tip = np.maximum(0, 1 - ((y + 0.126) / 0.188) ** 2) ** 2
        jaw = sstep(-0.128, -0.384, y)
        return across * (self.p["axis_bend"] * tip + self.p["chin_shift"] * jaw)

    def width(self, ly):
        p = self.p
        sx = 1 + (p["face_w"] - 1) * sstep(0.39, 0.02, ly)
        # A prominent jaw broadens the chin without giving the whole
        # cheek the same width from ear to mouth. The temporal hollow,
        # cheekbone and buccal pad describe three softer changes of plane.
        jaw = p["jaw_w"] - 1
        base = 0.084 * p["weight"] - 0.048
        sx += (base + jaw * (0.78 if jaw > 0 else 1)) * sstep(-0.052, -0.366, ly)
        temple = sstep(0.227, 0.107, ly) * sstep(0.002, 0.102, ly)
        cheek = sstep(0.081, -0.031, ly - p["cheek_y"]) * sstep(-0.130, -0.04, ly - p["cheek_y"])
        hollow = sstep(-0.065, -0.158, ly) * sstep(-0.303, -0.166, ly)
        sx -= 0.019 * temple
        sx += p["cheek_width"] * sstep(0.095, -0.049, ly) * sstep(-0.236, -0.058, ly)
        sx += (0.004 + 0.035 * (p["cheek"] - 1)) * cheek
        sx -= (0.008 + 0.016 * p["age"] - 0.028 * p["weight"] - 0.024 * p["cheek_pad"]) * hollow
        # The angle is broadest below and in front of the ear. A jaw
        # narrows quickly again on its way to the mental protuberance.
        jaw_y = self.jaw_height(0.18, ly)
        flare = sstep(-0.123, -0.228, jaw_y) * sstep(-0.318, -0.223, jaw_y)
        sx += (-0.013 + 0.010 * p["angle"]) * flare
        sx -= (0.034 - 0.073 * (p["chin_width"] - 1)) * sstep(-0.179, -0.393, jaw_y)
        return np.clip(sx, 0.767, 1.17)

    def to_world(self, lx, ly, lz):
        """Inverse of to_local for points attached to facial features."""
        x = lx * self.width(ly) + self.centreline(ly, lz)
        y = np.where(ly < 0.05, 0.05 + (ly - 0.05) * (0.958 * self.p["face_len"]), ly)
        pivot = np.array([0.0, -0.30, -0.02], F)
        return (np.stack(np.broadcast_arrays(x, y, lz), axis=-1) - pivot) @ self.R.T + pivot

    def jaw_height(self, ax, y):
        # Lower the mandibular border locally under the jowl. The centre
        # moves with the jaw opening and remains attached to the chin.
        drop = self.action.drop
        if self.p["age"] > 0:
            jowl = np.exp(-(((ax - 0.181) / 0.063) ** 2))
            # Let the jowl hang from the bank of the mandible. Keep
            # the curvature of the soft pad over the end of the chin.
            drop += 0.026 * self.p["age"] * jowl * sstep(-0.456, -0.332, y)
        # The breadth of the mental protuberance affects the shape
        # of the lower border too. Stretch just the chin below the lips.
        flat = (0.027 * (self.p["chin_width"] - 1) - 0.0021) * sstep(0.006, 0.161, ax)
        length = (self.p["chin_length"] + flat) * sstep(-0.286, -0.432, y)
        return y + drop * sstep(-0.173, -0.35, y) + length

    # -- parts (local coords) --
    def skin_head(self, x, y, z):
        """The head alone, in local coordinates, with broadcastable inputs."""
        x, y, z = coordinates(x, y, z)
        if not x.ndim:
            return self.skin_head(x[None], y[None], z[None])[0]
        ax = np.abs(x)
        m = self.sex == "m"
        p = self.p
        age, wt = p["age"], p["weight"]
        # Rounded jaw and chin under a single cheek envelope.
        skull = ell(x, y, z, grooming.CENTRE, grooming.RADII)
        a = self.action
        jaw_y = self.jaw_height(ax, y)
        jaw = ell(x, jaw_y, z, (0, -0.108, 0.071), (0.269 + 0.038 * wt, 0.273, 0.226))
        # The lower border turns a corner under the ear before the chin.
        angle = 0.181 + 0.007 * p["angle"] + 0.001 * m
        mandible = rcone(
            ax,
            jaw_y,
            z,
            (angle, -0.204 - 0.018 * p["angle"] - p["ramus"], 0.039),
            (0.064, -0.342, 0.226),
            0.061,
            0.052,
        )
        jaw = smin(jaw, mandible, 0.111)
        d = smin(skull, jaw, 0.106)
        # Excavate the orbits before joining the facial surface. Otherwise
        # the union of cranium and maxilla pushes the eyelids forward and
        # can erase their relief, particularly for deep-set eyes. Leave
        # the bone under the temples, arch and cheeks as the transition.
        socket = sstep(0.271, 0.181, ax) * sstep(0.21, 0.095, y) * sstep(-0.108, -0.012, y)
        d = d + 0.054 * socket * sstep(0.110, 0.262, z)
        # The soft minimum can only change d inside the blend band of
        # this ellipsoid. Avoid evaluating the detailed face on the neck,
        # occiput or top of the head. Preserve the full relief on the rim.
        mask = ell(
            x, jaw_y, z, (0, -0.035, 0.139 + 0.093 * sstep(-0.173, -0.386, jaw_y)), (0.305, 0.404, 0.36)
        )
        active = mask < d + 0.055
        if active.any():
            front_at = self.relief if self.relief_grid is None else self.relief_grid
            front = front_at(x[active], y[active])
            plane = smax(mask[active], (z[active] - front) * 0.62, 0.039)
            d[active] = smin(d[active], plane, 0.055)
        # The tip can overhang the upper lip. A 2-D height field cannot
        # represent the top and underside of the nostril at the same point.
        base = nose.base_height(p)
        reach = np.maximum(d, 0.0)
        near = (ax < 0.12 + reach) & (np.abs(y - base) < 0.089 + reach) & (np.abs(z - 0.403) < 0.139 + reach)
        if near.any():
            d[near] = nose.cartilage(p, ax[near], y[near], z[near], d[near])
        if a.opening:
            # Only the anterior part of the head intersects the cavity.
            inside = (ax < a.half_width + 0.009) & (y < -0.099) & (y > -0.49) & (z > 0.16)
            if inside.any():
                u, h, _ = self.mouth(x[inside], y[inside])
                top, base = lips.borders(a, u, h)
                d[inside] = lips.carve(a, x[inside], y[inside], z[inside], d[inside], top, base)
        # Evaluate the small folds only near the pinna. The broad distance
        # bound keeps incoming rays from jumping across the whole ear.
        bound = ell(ax, y, z, (0.31, -0.04, -0.048), (0.106, 0.190, 0.121))
        near = bound < d + 0.040
        if near.any():
            d[near] = ear.pinna(d[near], ax[near], ear.height(y[near], p), z[near], age)
        return d

    def relief(self, x, y):
        """Front facial surface. It depends on the pose muscles but not depth."""
        ax = np.abs(x)
        p, a = self.p, self.action
        age, wt = p["age"], p["weight"]
        jaw_y = self.jaw_height(ax, y)

        def bell(v):
            return np.exp(-v * v)

        # Forehead, cheek and jaw share a curved dental arch in plan.
        width = 0.321 - 0.034 * sstep(-0.04, -0.26, y) - 0.117 * sstep(-0.235, -0.491, jaw_y)
        side = ax / width
        front = 0.369 - 0.151 * side**2 - 0.106 * side**6
        front -= 0.192 * (np.maximum(0, y - 0.085) / 0.354) ** 2
        front -= 0.051 * bell((y + 0.33) / 0.206)
        # The mental protuberance curves back under the chin before it
        # meets the underside of the mandible.
        front -= 0.042 * (np.minimum(0, (jaw_y + 0.343) / 0.085) ** 2)
        front += (
            (0.029 + 0.022 * p["chin"])
            * bell((jaw_y + 0.359) / 0.057)
            * bell(x / (0.103 * p["chin_width"])) ** 1.075
        )
        if p["cleft"]:
            # The two pads of the mentalis meet in a shallow groove.
            front -= 0.009 * bell(x / 0.012) * bell((jaw_y + 0.36) / 0.024)
        # Orbital hollow, superciliary arch and malar fat pad
        ex = ax - self.E[1][0]
        ey = y - 0.046
        front -= 0.032 * bell(ex / 0.104) * bell((ey - 0.012) / 0.066)
        # Below the orbit the maxilla recedes laterally from the nose.
        # The malar pads build back up on that inclined plane. Even in a
        # grin they should not form a ledge in front of the corneal apex.
        front -= 0.031 * bell((ax - 0.137) / 0.112) * bell((y + 0.086) / 0.106)
        front -= 0.018 * bell(x / 0.052) * bell((y - 0.049) / 0.041)  # nasal root
        brow_y = (
            0.070
            + 0.75 * p["brow_height"]
            + a.inner
            + np.clip(x / 0.048, -1.0, 1.0) * a.brow_tilt
            + (a.outer - a.inner) * sstep(-0.075, 0.085, ex)
        )
        if a.raised_brow:
            brow_y += 0.016 * np.maximum(0, np.clip(x / 0.07, -1, 1) * a.raised_brow)
        front += (
            (0.018 + 0.011 * p["brow"])
            * bell((ex - 0.012) / 0.121)
            * bell((ey - brow_y + 0.0051 * np.cos(38 * ex)) / 0.046)
        )
        front -= 0.0119 * bell((ex + 0.059) / 0.029) * bell((ey - 0.012) / 0.073)
        front += 0.0041 * bell(x / 0.041) * bell((y - 0.125) / 0.048)
        front += (
            (0.0185 - 0.0035 * age)
            * p["cheek"]
            * bell((ax - 0.171) / 0.092)
            * bell((y + 0.051 - p["cheek_y"] - 0.22 * ex) / 0.088)
        )
        # The zygoma continues into the lateral orbital wall. A slight
        # difference in cheek depth also changes the direction of the light.
        front += p["side_balance"] * x * bell((y + 0.059) / 0.136)
        front += 0.006 * bell((ax - 0.096) / 0.088) * bell((y + 0.101) / 0.134)
        front += 0.008 * bell((ex - 0.079) / 0.047) * bell((ey - 0.004) / 0.071)
        front -= (
            (0.0117 - 0.024 * wt)
            * bell((ax - 0.185) / 0.057)
            * bell((y + 0.185 - 0.32 * (ax - 0.18)) / 0.082)
        )
        # The masseter descends from the zygomatic arch to a broad
        # attachment on the back of the mandible. Leave a hollow in front.
        front += (0.011 + 0.010 * p["angle"]) * bell((ax - 0.217) / 0.052) * bell((y + 0.206) / 0.073)
        front -= (0.008 + 0.016 * age) * bell((ax - 0.24) / 0.057) * bell((y - 0.09) / 0.084)
        front += 0.0046 * bell((ax - 0.232) / 0.065) * bell((y + 0.023) / 0.073)
        # Tear trough runs down and out under the eye.
        trough_y = -0.003 - 0.51 * (ax - 0.067)
        front -= (
            (0.0016 + 0.0026 * age + 0.0024 * p["bag"])
            * bell((ax - 0.11) / 0.060)
            * bell((y - trough_y) / 0.015)
        )
        # A smile lifts the malar pad and draws the mouth corners back.
        smile = p["smile"]
        tug = max(smile, 0.0)
        if a.crooked:
            # Shortening one zygomaticus lifts both the corner of
            # the mouth and the pad below the corresponding eye.
            smile = smile * (0.78 + 0.39 * np.clip(x / 0.08, -1, 1) * a.crooked)
        if p["dimples"]:
            front -= (0.004 + 0.010 * tug) * lips.dimple(a, x, y)
        if a.wink:
            # The closed side gathers a small mound of cheek under the eye.
            pinch = np.maximum(0, a.wink * np.sign(x))
            front += 0.009 * pinch * bell((ax - 0.169) / 0.068) * bell((y + 0.019) / 0.051)
        front += 0.0088 * smile * bell((ax - 0.146) / 0.089) * bell((y + 0.074 - 0.36 * ex) / 0.083)
        # The cheek rises diagonally on an oblique plane into the temple.
        # A broader pad below it crowds the corner of a smile.
        front += (
            (0.0052 + 0.0027 * smile)
            * bell((ax - 0.204) / 0.063)
            * bell((y + 0.054 - 0.65 * (ax - 0.175)) / 0.066)
        )
        front += (
            (0.0037 + 0.0043 * smile)
            * bell((ax - 0.136) / 0.061)
            * bell((y + 0.142 - 0.43 * (ax - 0.13)) / 0.074)
        )
        front -= (
            (0.0035 + 0.0082 * smile)
            * bell((ax - a.half_width) / 0.033)
            * bell((y + 0.238 - a.corner) / 0.030)
        )
        # A smile compresses the skin along the cheek-side of the muzzle.
        crease = 0.070 - 0.83 * (y + 0.144) - 1.64 * (y + 0.144) ** 2 + 0.013 * tug
        fold = 0.0019 + 0.0064 * age + 0.0074 * tug
        front -= fold * p["fold_depth"] * bell((ax - crease) / 0.014) * bell((y + 0.197) / 0.063)
        front += (
            (0.0039 + 0.010 * age + 0.0041 * tug)
            * bell((ax - crease - 0.034) / 0.033)
            * bell((y + 0.176) / 0.058)
        )
        # Soft fat below the mouth corners and cheek hollows in older heads.
        front += 0.020 * age * bell((ax - 0.16) / 0.055) * bell((y + 0.275) / 0.080)
        corner_x = a.half_width + 0.014 - 0.21 * (y + 0.259)
        front -= 0.011 * age * bell((ax - corner_x) / 0.013) * bell((y + 0.290) / 0.058)
        front -= 0.015 * age * bell((ax - 0.194) / 0.069) * bell((y + 0.153) / 0.077)
        front += (
            (0.0034 + 0.022 * wt + 0.022 * p["cheek_pad"])
            * bell((ax - 0.16) / 0.094)
            * bell((y + 0.162) / 0.116)
        )
        # In front of the masseter the cheek runs diagonally from the
        # zygoma to a small mound below the corners of the mouth.
        hollow_y = y + 0.177 - 0.69 * (ax - 0.16)
        front -= (
            (0.0045 - 0.0031 * p["cheek_pad"] + 0.005 * age)
            * bell(hollow_y / 0.041)
            * bell((ax - 0.187) / 0.055)
        )
        front += 0.0084 * bell((ax - 0.119) / 0.044) * bell((jaw_y + 0.278) / 0.052)
        # The hollow alongside the muzzle curves behind the muscle
        # that closes the lips. It is broader than a skin crease.
        front -= (
            (0.0042 + 0.0049 * age)
            * bell((ax - 0.109 + 0.42 * (y + 0.219)) / 0.052)
            * bell((y + 0.239) / 0.078)
        )
        front -= (
            (0.0056 + 0.0049 * age)
            * bell((ax - 0.108) / 0.031)
            * bell((jaw_y + 0.342 - 0.28 * (ax - 0.094)) / 0.039)
        )
        # Model the eye and its surrounding lid as one connected surface.
        # No subtraction through the side of a sphere at the tear duct.
        upper, lower = self.lids(ex, np.sign(x))
        above, below = ey - upper, lower - ey
        margin = smax(above, below, 0.008)
        # The bony orbit runs back towards the ear. The exposed dome is
        # rounder in front where the cornea sits, not inclined all the
        # way across the pupil like the side plane of the skull.
        bevel = 0.271 * ex * (0.24 + 0.76 * sstep(0.04, 1.04, np.abs(ex) / self.er))
        cap = self.E[1][2] + self.er - bevel - (0.879 * ex * ex + ey * ey) / (2.57 * self.er)
        orbital = bell(ex / 0.082) * bell(ey / 0.066)
        lid_region = orbital * sstep(1.1, 0.69, np.abs(ex) / self.er)
        front += 0.010 * orbital
        # The rim rolls away from the eye and tucks under the brow.
        hem = (0.0045 + 0.0014 * sstep(-0.008, 0.009, ey)) * bell((margin - 0.0068) / 0.0096)
        rim = sstep(-0.0007, 0.0046, margin) * (0.0028 + hem)
        # The nasal end of the upper lid descends in a curved fold.
        # It softens the join between the tear lake and the bridge.
        nasal = (ex + self.er) - 0.21 * (ey + 0.009) - 1.44 * (ey + 0.006) ** 2
        inner = p["inner_fold"] * bell((ey - 0.009) / 0.031)
        rim += inner * (0.0039 * bell(nasal / 0.012) - 0.0017 * bell((nasal + 0.013) / 0.007))
        # Let the muscle of the lower lid continue towards the cheek,
        # turning along the orbital rim rather than tracing the shape of
        # the eyeball. Taper the contact with the canthi at both ends.
        below_rim = sstep(0.006, 0.039, below)
        cap += (0.0040 + 0.0055 * tug) * below_rim * bell((ex + 0.009) / 0.053)
        blend = sstep(0.059 - 0.017 * below_rim, 0.003, margin)
        blend *= sstep(1.50, 0.89, np.abs(ex) / self.er)
        front += blend * (cap + rim - front)
        fold_distance = eyes.fold(self, ex / self.er, np.sign(x))
        hood = self.p["hood"]
        # Closing the eye unfolds the skin that tucked into the upper
        # crease. Suppress the second dark line above the closed lids.
        slack = 1 - 0.87 * a.eye_closure(np.sign(x)) ** 2
        front -= (
            slack
            * p["crease"]
            * (0.0048 + 0.001 * hood)
            * lid_region
            * bell((above - fold_distance) / 0.0045)
        )
        front += (
            slack
            * (0.0092 + 0.0031 * age + 0.0061 * hood)
            * lid_region
            * bell((above - fold_distance - 0.011) / 0.013)
        )
        # The lateral canthus tethers the lower lid to the orbit.
        canthus = ey - 0.003 - 0.22 * (ex - self.er)
        front -= 0.0032 * bell((ex - self.er) / 0.016) * bell(canthus / 0.0048)
        front += 0.0041 * bell((ex - self.er) / 0.033) * bell((canthus - 0.023) / 0.018)
        # The tear duct forms a rounded, fleshy return towards the bridge.
        front += 0.0032 * bell((ex + self.er - 0.004) / 0.012) * bell((ey + 0.007) / 0.013)
        front += (
            (0.0034 + 0.0028 * age + 0.0022 * tug) * lid_region * bell((below - 0.013 + 0.055 * ex) / 0.010)
        )
        front -= (
            (0.0011 + 0.0029 * age + 0.0011 * tug) * lid_region * bell((below - 0.023 + 0.082 * ex) / 0.0066)
        )
        # Continue the underside of the moving lower lid gently onto
        # the infraorbital rim, without moving the corneal surface.
        apron = bell((below - 0.035) / 0.023) * bell(ex / 0.076)
        front += (0.0015 - 0.0014 * age) * apron * sstep(0.001, 0.02, below)
        # A narrow crescent of fat and a deeper trough below the lower lid.
        bag = ey + 0.046 - 0.021 * ((ex - 0.009) / 0.064) ** 2
        eye_bag = p["bag"] * bell((ex - 0.005) / 0.058) * sstep(0.015, -0.011, ey)
        front += 0.0124 * eye_bag * bell(bag / 0.017)
        front -= 0.0054 * eye_bag * bell((bag + 0.019) / 0.008)
        # Orbicularis oris, philtral columns and labiomental fold
        front += 0.0284 * bell(x / 0.128) * bell((y + 0.229 - p["mouth_y"]) / 0.098)
        # The philtral columns flare slightly from the base of the nose
        # to the peaks of the Cupid's bow. Anchor each end to the moving
        # features so a long nose cannot cut across the upper lip.
        root = nose.base_height(p) - 0.036
        mouth = -0.251 + a.mouth_y + 0.019 * a.upper_lip + min(0.023, 0.57 * a.opening)
        v = (root - y) / max(0.029, root - mouth)
        columns = bell((v - 0.60) / 0.54)
        peak = 0.011 + 0.012 * np.clip(v, 0.0, 1.0)
        front += (0.0027 + 0.0022 * a.cupid) * bell((ax - peak) / 0.011) * columns
        front += 0.0042 * bell((ax - 0.018) / 0.034) * bell((v - 0.89) / 0.49)
        front -= 0.0037 * bell((ax - 0.044) / 0.031) * bell((y - root + 0.012) / 0.014)
        front -= 0.0027 * bell(x / 0.011) * columns
        # Track the actual pad edge rather than the pivoting jawbone.
        fold_y = y + 0.251 + a.chin_fold - a.mouth_y
        fold_y -= 0.0065 * (1.0 - bell(x / 0.053))
        front -= (0.0068 + 0.0010 * p["chin"]) * bell(x / 0.077) * bell(fold_y / 0.021)
        # The mentalis curls forward below the fold and its insertion
        # blends into the two columns descending from the mouth corners.
        front += 0.0021 * bell((ax - 0.048) / 0.026) * bell((jaw_y + 0.352) / 0.038)
        front -= 0.0021 * bell((ax - 0.098) / 0.024) * bell((jaw_y + 0.330) / 0.051)
        front += 0.0045 * bell((ax - 0.115) / 0.045) * bell((jaw_y + 0.317) / 0.061)
        front -= 0.264 * a.drop * sstep(-0.212, -0.371, y)
        front += 0.0049 * bell((ax - 0.071) / 0.056) * bell((jaw_y + 0.347) / 0.066)
        front = nose.relief(p, front, x, y)
        lip_shape, _, _ = lips.relief(a, x, y)
        front += lip_shape * p["pout"]
        return front

    def lids(self, ex, side=0.0):
        """Lid heights relative to eye centre. Positive ex points to the ear."""
        a = self.action
        u = ex / self.er
        # The two canthi need not sit on a perfectly level line.
        tilt = (0.0035 + 0.0084 * self.p["eye_tilt"]) * u + side * self.p["socket_tilt"]
        arch = (1 - u * u) * self.p["eye_open"]
        # Upper arch peaks towards the nose, lower arch towards the temple.
        upper = 0.0189 - 0.0069 * self.downcast + 0.93 * a.upper - 0.0047 * self.p["age"] + a.lid_tilt * side
        lower = -0.0212 + 0.0011 * self.downcast + 0.78 * a.lower - 0.001 * self.p["age"]
        if a.raised_brow:
            upper += 0.0041 * np.maximum(0, side * a.raised_brow)
        v = np.clip(u, -1, 1)
        # The outer corner pulls up while the medial end rounds into a
        # small tear lake. Change rim tension independently of eye size.
        shape = self.p["eye_shape"]
        high = arch * (
            upper + 0.80 * self.eye_shift - (0.0073 - 0.0024 * shape + 0.0015 * self.p["lid_arc"]) * v
        )
        low = arch * (lower + 0.48 * self.eye_shift - (0.0069 + 0.0012 * self.p["lid_arc"]) * v)
        duct = 0.0037 * np.exp(-(((u + 0.812) / 0.165) ** 2))
        # The lower tarsus hangs appreciably lower on the outer half.
        # When cheeks rise, the pad under the medial half rolls up first.
        cheek = max(0.0, self.p["smile"])
        low -= (0.0025 + 0.0013 * cheek) * np.exp(-(((v - 0.233) / 0.587) ** 2)) * (1 - v * v)
        low += (0.00042 + 0.0009 * cheek) * np.exp(-(((v + 0.52) / 0.31) ** 2)) * (1 - v * v)
        # Top lid drapes over the globe and drops quickly toward each
        # corner. Keep the small inner fold at the tear lake distinct.
        high -= 0.0016 * np.exp(-(((v - 0.042) / 0.742) ** 2)) * (1.0 - v * v)
        high += 0.0008 * np.exp(-(((v + 0.351) / 0.314) ** 2)) * (1.0 - v * v)
        high -= 0.0036 * self.p["inner_fold"] * np.exp(-(((u + 0.73) / 0.145) ** 2))
        mid = (high + low) * 0.5 - duct - 0.0007 * v * v
        # The lifted cheek bows the middle of the lash line on a smile.
        # The canthi stay anchored to the bone even as the lids close.
        sealed = a.eye_closure(side)
        mid += sealed * (-0.010 + 0.0105 * cheek) * (1.0 - v * v)
        # A strong contraction of the cheek bows the nearly closed
        # fissure upwards, most strongly near the centre of the globe.
        squint = min(1.0, 1.68 * a.closure) * max(0.0, cheek - 0.56)
        mid += (0.0091 - 0.0028 * v) * squint * (1.0 - v * v) ** 1.56
        # The lateral canthus gathers as the orbicularis contracts.
        lift = max(0, self.p["smile"]) * (1 - v * v)
        mid += lift * (0.0015 + 0.0020 * v)
        if a.wink:
            mid += 0.009 * np.maximum(0, a.wink * side) * (1 - v * v)
        half = 0.5 * (high - low) * (1 - sealed) * (1 + (0.198 + 0.238 * shape) * v * v)
        # Beyond a corner the two surfaces cross. Keep the lid relief local
        # even for a fully closed eye.
        half = np.where(arch < 0, 0.020 * arch, half)
        return tilt + mid + half, tilt + mid - half

    def mouth(self, x, y):
        return lips.seam(self.action, x, y)

    def parts(self, x, y, z, surface_grid=None):
        lx, ly, lz = self.to_local(x, y, z)
        sh = self.skin_head(lx, ly, lz)
        body, cloth = wardrobe.distances(self, x, y, z, sh)
        skin = smin(sh, body, wardrobe.NECK_BLEND)
        hair = grooming.distance(self, lx, ly, lz, sh, surface_grid, np.minimum(skin, cloth))
        facial = None
        if self.beard and self.beard != "stubble":
            face_hair = facial_hair.distance(self, lx, ly, lz, sh)
            facial = face_hair < hair
            hair = np.minimum(hair, face_hair)
        return skin, hair, cloth, (lx, ly, lz, facial)

    def sdf(self, x, y, z, surface_grid=None):
        """Signed distance estimate at a point or an array of world-space points."""
        x, y, z = coordinates(x, y, z)
        if not x.ndim:
            return self.sdf(x[None], y[None], z[None], surface_grid)[0]
        # Keep large temporary distance fields in cache even on a large
        # print. Every query is independent of adjacent rays.
        block = 98304
        if x.ndim > 1:
            return self.sdf(x.ravel(), y.ravel(), z.ravel(), surface_grid).reshape(x.shape)
        if x.size > block:
            return np.concatenate(
                [
                    self.sdf(x[i : i + block], y[i : i + block], z[i : i + block], surface_grid)
                    for i in range(0, x.size, block)
                ]
            )
        s, h, c, local = self.parts(x, y, z, surface_grid)
        d = np.minimum(s, np.minimum(h, c))
        if self.frames:
            d = np.minimum(d, self.frames.sdf(*local[:3], d))
        if self.earrings:
            d = np.minimum(d, self.earrings.sdf(x, y, z, d))
        return d


# ---------------------------------------------------------------- renderer
def render(
    head,
    W=512,
    H=512,
    ss=1,
    seed=0,
    clay=False,
    cam=(0.0, -0.32, 4.6),
    fov=0.215,
    expo=1.0,
    aperture=0.10,
    gbuf=False,
    skin_shadow_k=4.08,
    accelerate=True,
):
    Ws, Hs = W * ss, H * ss
    # Cache only the trace and occlusion field. Surface classification
    # and finite-difference normals still evaluate the exact expressions.
    if accelerate:
        from .strand_grid import tracing_copy

        trace = tracing_copy(head)
    else:
        trace = head
    if accelerate and Ws * Hs >= 448**2:
        from .strand_grid import SceneGrid

        broad = SceneGrid(trace)
    else:
        broad = None
    ro = np.array(cam, F)
    j, i = np.mgrid[0:Hs, 0:Ws].astype(F)
    u = (i + 0.5) / Ws * 2 - 1
    v = 1 - (j + 0.5) / Hs * 2
    dx, dy, dz = normalize(u * fov, v * fov * Hs / Ws, -np.ones_like(u))
    dx, dy, dz = dx.ravel(), dy.ravel(), dz.ravel()
    N = dx.size
    t = np.full(N, cam[2] - 0.77 if broad is not None else 3.2, F)
    hit = np.zeros(N, bool)
    alive = np.ones(N, bool)
    for _ in range(160):
        idx = np.nonzero(alive)[0]
        if idx.size == 0:
            break
        px = ro[0] + dx[idx] * t[idx]
        py = ro[1] + dy[idx] * t[idx]
        pz = ro[2] + dz[idx] * t[idx]
        if broad is not None and idx.size >= 2048:
            d = broad(px, py, pz)
            near = d < 0.033
            if near.any():
                d[near] = trace.sdf(px[near], py[near], pz[near])
        else:
            d = trace.sdf(px, py, pz)
        t[idx] += d * 0.8
        # Terminate within a fraction of a sample for the thin
        # margins of the lip and nostril, also at print resolutions.
        h = d < min(3.5e-4, 0.78 * fov / Ws) * t[idx]
        hit[idx[h]] = True
        far = t[idx] > 6.5
        alive[idx[h | far]] = False

    img = np.zeros((N, 3), F)
    # background: warm dark grey, lighter behind the lit side
    bgv = 0.05 + 0.05 * np.clip(-u.ravel() * 0.6 + v.ravel() * 0.3 + 0.5, 0, 1)
    img[:] = np.stack([bgv * 1.05, bgv * 0.98, bgv * 0.9], 1)

    k = np.nonzero(hit)[0]
    px, py, pz = ro[0] + dx[k] * t[k], ro[1] + dy[k] * t[k], ro[2] + dz[k] * t[k]
    s_, h_, c_, (lx, ly, lz, facial) = head.parts(px, py, pz, trace.grid)
    eye_x = np.abs(lx) - head.E[1][0]
    eye_y = ly - head.E[1][1]
    upper, lower = head.lids(eye_x, np.sign(lx))
    eye_opening = (eye_y > lower) & (eye_y < upper) & (np.abs(eye_x) < head.er) & (lz > 0.235)
    mat = np.array([0, 2, 3], dtype=np.int8)[np.argmin(np.stack([s_, h_, c_]), 0)]
    mat[(mat == 0) & eye_opening] = 1
    if head.frames:
        surface = np.minimum(s_, np.minimum(h_, c_))
        frame = head.frames.sdf(lx, ly, lz, surface) < surface
        mat[frame] = 5
    if head.earrings:
        surface = np.minimum(s_, np.minimum(h_, c_))
        if head.frames:
            surface = np.minimum(surface, head.frames.sdf(lx, ly, lz, surface))
        jewel = head.earrings.sdf(px, py, pz, surface) < surface
        mat[jewel] = 7

    # normals (tetrahedron)
    eps = 6e-4
    nx = ny = nz = 0
    for a, b, c in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        f = head.sdf(px + a * eps, py + b * eps, pz + c * eps, trace.grid)
        nx, ny, nz = nx + a * f, ny + b * f, nz + c * f
    nx, ny, nz = normalize(nx, ny, nz)

    # Skin bump in the head frame so the relief rotates with the face.
    sk = mat == 0
    ax, ay, az = lx[sk], ly[sk], lz[sk]
    fine_x = fbm(ax * 160, ay * 160, az * 160, 3) - 0.44
    fine_y = fbm(ax * 160 + 9, ay * 160, az * 160, 3) - 0.44
    slope_x, slope_y, wrinkle_dark = skin.folds(head, ax, ay, az)
    up, vp, pore_depth = skin.pores(head, ax, ay, az)
    bump_x = 0.195 * fine_x + slope_x + up
    bump_y = 0.195 * fine_y + slope_y + vp
    for row, axis in zip(head.R, (nx, ny, nz)):
        axis[sk] += row[0] * bump_x + row[1] * bump_y
    nx, ny, nz = normalize(nx, ny, nz)

    # lights (world)
    L1 = np.array(normalize(0.728 * head.light_side, 0.516, 0.622), F)
    L2 = np.array(normalize(-0.75 * head.light_side, 0.05, 0.45), F)
    L3 = np.array(normalize(-0.55 * head.light_side, 0.35, -0.75), F)  # rim from behind right
    key = np.array([1.00, 0.935, 0.858], F) * 1.46 * expo
    fill = np.array([0.724, 0.839, 1.0], F) * 0.174
    rim = np.array([0.9, 0.85, 0.8], F) * 0.9

    # A large pane of sky or a small, high hard key changes both the
    # direction of the shadow rays and the ratio of direct to bounced light.
    ambient = 1.0
    if head.light == "daylight":
        L1 = np.array(normalize(0.823 * head.light_side, 0.382, 0.56), F)
        key = np.array([1.06, 1.035, 1.00], F) * 1.94 * expo
        fill = np.array([0.148, 0.163, 0.198], F)
        skin_shadow_k = 3.37
        ambient = 0.83
    elif head.light == "noir":
        L1 = np.array(normalize(0.88 * head.light_side, 0.57, 0.44), F)
        key *= 1.37
        fill *= 0.39
        ambient = 0.41
        skin_shadow_k = 6.4

    if head.pattern:
        from .photography import PORTRAIT_LIGHTS, portrait_key

        L1 = portrait_key(head)
        _, _, power, fill_power, bounce, skin_shadow_k = PORTRAIT_LIGHTS[head.pattern]
        key = np.array([1.0, 0.934, 0.864], F) * 1.48 * power * expo
        fill = np.array([0.119, 0.147, 0.186], F) * fill_power
        ambient = bounce
        if head.pattern == "clamshell":
            # A second broad white reflector below the lens.
            L2 = np.array(normalize(0.0, -0.68, 0.77), F)
        elif head.pattern == "rembrandt":
            key *= np.array([1.095, 0.978, 0.889], F)

    def softshadow(L, kk, active=None):
        res = np.ones(k.size, F)
        tt = np.full(k.size, 0.006, F)
        ox, oy, oz = px + nx * 0.002, py + ny * 0.002, pz + nz * 0.002
        # A blocked ray stays black. Once above the crown there is no occluder.
        if active is None:
            active = np.arange(k.size)
        for _ in range(48):
            if not active.size:
                break
            t_ray = tt[active]
            sy = oy[active] + L[1] * t_ray
            sx = ox[active] + L[0] * t_ray
            sz = oz[active] + L[2] * t_ray
            if broad is not None and _ >= 3:
                d = broad(sx, sy, sz)
                near = t_ray < 0.065
                if near.any():
                    d[near] = trace.sdf(sx[near], sy[near], sz[near])
            else:
                d = trace.sdf(sx, sy, sz)
            res[active] = np.minimum(res[active], kk[active] * d / t_ray)
            tt[active] += np.clip(d, 0.004, 0.08)
            # Once a ray has cleared the silhouette and points away,
            # further steps in empty space cannot cast a shadow. Keep
            # the shoulder margin a little wider than the tracing grid.
            gone = ((np.abs(sx) > 0.975) & (sx * L[0] > 0)) | ((np.abs(sz) > 0.947) & (sz * L[2] > 0))
            active = active[(res[active] > 0) & (sy < 1.0) & ~gone]
        res = np.clip(res, 0, 1)
        return res * res * (3 - 2 * res)

    def ao():
        occ = np.zeros(k.size, F)
        sc = 1.0
        for i_ in range(5):
            hh = 0.01 + 0.03 * i_
            field = broad if broad is not None and i_ >= 2 else trace.sdf
            d = field(px + nx * hh, py + ny * hh, pz + nz * hh)
            occ += (hh - d) * sc
            sc *= 0.75
        return np.clip(1 - 2.2 * occ, 0, 1)

    # Smaller inverse light radius broadens the penumbra on skin.
    original_k = np.where(mat == 3, F(3.22), F(8.1))
    sh1 = softshadow(L1, np.where(sk, F(skin_shadow_k), original_k))
    occ = ao()
    ndl1 = nx * L1[0] + ny * L1[1] + nz * L1[2]
    ndl2 = nx * L2[0] + ny * L2[1] + nz * L2[2]
    ndl3 = nx * L3[0] + ny * L3[1] + nz * L3[2]
    vx, vy, vz = -dx[k], -dy[k], -dz[k]
    ndv = np.clip(nx * vx + ny * vy + nz * vz, 0, 1)

    # albedo
    alb = np.zeros((k.size, 3), F)
    ax = np.abs(lx)
    scale = Ws / (2 * fov * (cam[2] - 0.32))
    sk_al = skin.pigment(head, lx, ly, lz, footprint=1.0 / scale)
    if head.beard:
        facial_hair.pigment(head, sk_al, lx, ly, lz)
    lipw, oral, mouth_line = lips.pigment(head, sk_al, lx, ly, lz)
    oral &= sk
    wet_line, eyelid_ink = eyes.line_lids(head, sk_al, lx, ly, lz, upper, lower)
    sk_al[sk] *= 1 - np.clip(wrinkle_dark + 0.217 * pore_depth, 0, 0.74)[:, None]
    nostril = nose.nostrils(head.p, ax, ly, lz)
    sk_al *= (1 - 0.83 * nostril * (lz > 0.343))[:, None]
    valleys = skin.creases(head, lx, ly, lz)
    crevices = ear.folds(ax, ear.height(ly, head.p), lz, head.p["age"])
    sk_al *= ((1 - valleys) * (1 - 0.73 * crevices))[:, None]
    # Media can draw the features directly. Small changes in skin normal
    # around the nose should never acquire a full black outline.
    feature = np.maximum.reduce(
        [eyelid_ink, mouth_line, 0.93 * nostril * (lz > 0.343), 0.59 * valleys, crevices]
    )
    alb[sk] = sk_al[sk]
    if oral.any():
        alb[oral] = lips.enamel(head.action, lx[oral], ly[oral], lz[oral])
        pore_depth = pore_depth[~oral[sk]]
        sk[oral] = False
        mat[oral] = 4

    ey = mat == 1
    alb[ey], iris_mask, iy, cornea = eyes.color(
        head, lx[ey], ly[ey], lz[ey], upper[ey], lower[ey], camera_x=float(ro[0])
    )

    # hair
    hr = mat == 2
    alb[hr] = head.hair_col
    beard = hr & facial if facial is not None else np.zeros_like(hr)
    # Front hairline: taper pigmentation into short roots at the temples.
    edge = grooming.hairline(head, lx, ly, lz)
    roots = sstep(0.17, 0.29, lz) * sstep(-0.020, 0.003, ly - edge) * sstep(0.030, 0.0, ly - edge)
    root_noise = vnoise(lx * 330, ly * 12, lz * 37)
    root_mix = (0.38 * roots * root_noise)[hr, None]
    alb[hr] += root_mix * (head.skin - alb[hr])
    if head.hair == "buzz":
        clipped = hr & ~beard
        follicle = vnoise(lx[clipped] * 405, ly[clipped] * 405, lz[clipped] * 405)
        fade = sstep(0.40, 0.027, ly[clipped])
        density = sstep(-0.006, 0.050, (ly - edge)[clipped] + 0.013 * (follicle - 0.5))
        gap = (0.051 + 0.35 * fade) * (0.28 + 1.38 * follicle)
        transmission = 1 - (0.275 + 0.725 * density) * (1 - gap)
        alb[clipped] += transmission[:, None] * (head.skin - alb[clipped])
    if beard.any():
        alb[beard] = facial_hair.surface(head, sk_al[beard], lx[beard], ly[beard], lz[beard])
    # cloth
    cl = mat == 3
    alb[cl] = wardrobe.fabric(head, *wardrobe.to_torso(head, px[cl], py[cl], pz[cl]))

    if head.frames:
        alb[frame] = head.frames.color
    if head.earrings:
        alb[jewel] = head.earrings.color * (0.72 if head.earrings.finish == "pearl" else 0.34)
    if clay:
        alb[:] = 0.36
    # lighting
    col = np.zeros((k.size, 3), F)
    # A broad key with a small amount of unoccluded skylight. Diffuse
    # illumination passes through the skin before it picks up local pigment.
    wrapped = np.clip((ndl1 + 0.205) / 1.205, 0.0, 1.0)
    wrapped *= 0.72 + 0.28 * sstep(0.035, 0.57, wrapped)
    diffuse = np.repeat((np.maximum(ndl1, 0) * sh1)[:, None], 3, axis=1)
    irradiance = wrapped * (0.882 * sh1 + 0.118 * occ)
    diffuse[sk] = skin.scatter(irradiance[sk], t[k[sk]], k[sk], (Hs, Ws), scale)
    # The whites share the shadow cast by the nose and upper orbit.
    # Keep a weak reflection of the room under an overhanging lid.
    eye_light = sh1[ey] * (0.13 + 0.818 * wrapped[ey])
    diffuse[ey] = (0.048 * ambient + eye_light)[:, None]
    diffuse[sk] *= np.array([0.956, 0.945, 0.958], F)
    # Blood absorbs some of the short wavelengths where direct light
    # passes through the skin into a shadow. A little warm scatter
    # travels further along the cheek than the direct component.
    band = np.exp(-(((ndl1[sk] - 0.096) / 0.32) ** 2)) * sh1[sk]
    diffuse[sk] *= 1 + band[:, None] * np.array([0.133, -0.041, -0.043], F)
    col += alb * key[None, :] * diffuse
    col += (
        alb
        * fill[None, :]
        * (1 - 0.112 * (sk | ey)[:, None])
        * np.clip(ndl2 * 0.5 + 0.5, 0, 1)[:, None]
        * occ[:, None]
    )
    # bounce from below (warm, from clothes/chest)
    col += (
        alb
        * np.array([0.199, 0.132, 0.103])[None, :]
        * ambient
        * np.clip(-ny * 0.5 + 0.2, 0, 1)[:, None]
        * occ[:, None]
    )
    # sky / ambient
    sky = np.clip(0.738 + 0.607 * ny, 0.0, 1.0)
    col += alb * np.array([0.052, 0.061, 0.077])[None, :] * ambient * (sky * occ)[:, None]
    # rim
    rimt = np.clip(ndl3, 0, 1) * (1 - ndv) ** 2
    # The far side of a nose or lip cannot see a lamp behind the head.
    # Only trace the back light where it can actually contribute.
    grazing = np.flatnonzero((rimt > 0.008) & (sk | ey))
    rimt *= softshadow(L3, np.full_like(nx, 5.0), grazing)
    col += alb * rim[None, :] * rimt[:, None] * 2.0
    if not clay:
        # A warm, diffuse glow through the thin ear rim and nostril wings.
        thin = np.exp(-(((np.abs(lx) - 0.331) / 0.046) ** 2) - ((ly + 0.038) / 0.126) ** 2)
        thin += (
            0.28
            * np.exp(-(((np.abs(lx) - 0.048) / 0.021) ** 2) - ((ly + 0.141) / 0.025) ** 2)
            * sstep(0.2, 0.32, lz)
        )
        bounce = thin * sk * (0.20 + 0.56 * (1 - ndv) + 0.31 * rimt)
        bounce *= 0.32 + 0.36 * ambient + 0.39 * sh1
        col += alb * bounce[:, None] * np.array([0.489, 0.109, 0.041], F)
        # The colour temperature of the shadow changes gradually across
        # the terminator. A small edge sheen comes from fine vellus hairs.
        halo = (1 - ndv) ** 3.3 * sk * (1 - 0.68 * lipw)
        col += halo[:, None] * [0.0121, 0.0117, 0.0115]

    # specular
    hx, hy, hz = normalize(L1[0] + vx, L1[1] + vy, L1[2] + vz)
    ndh = np.clip(nx * hx + ny * hy + nz * hz, 0, 1)
    fres = 0.04 + 0.96 * (1 - ndv) ** 5
    oil = 0.54 + 0.68 * np.exp(-((lx / 0.08) ** 2)) * sstep(-0.19, -0.103, ly) + 0.42 * lipw
    oil += 0.32 * np.exp(-(((np.abs(lx) - 0.164) / 0.067) ** 2) - ((ly + 0.040) / 0.05) ** 2)
    pore = 0.4 + 1.2 * vnoise(lx * 420, ly * 420, lz * 420)
    # Wide skin reflection and the sharper, broken lobe of its oil film.
    # The T-zone stops at the brow ridge. Broad reflections fade as
    # skin loses oil, while the eye rim and lip keep their own wet gloss.
    oil *= 1 - 0.41 * sstep(0.112, 0.225, ly)
    oil *= 1 - 0.43 * head.p["age"] * (1 - lipw)
    oil *= 1.0 + 0.684 * head.p["gloss"]
    roughness = 0.29 * head.p["age"] - 0.73 * head.p["gloss"] - 0.27 * lipw
    spec_sk = skin.reflection(ndh, ndv, oil, roughness, pore) * sh1
    spec_sk[sk] *= 1.14 * (1 - 0.34 * pore_depth)
    # A broken highlight on the rolled lower lip runs across the
    # fine grooves of the vermilion instead of a single bright dot.
    spec_sk += lipw * sh1 * ((ndh**132) * 0.081 * pore + (ndh**26) * 0.024)
    spec_ey = np.zeros_like(ndh)
    spec_ey[ey] = eyes.glass(head, iris_mask, cornea, vx[ey], vy[ey], vz[ey])
    # Only the fill can reflect fully from an eye in deep shadow.
    spec_ey[ey] *= np.minimum(1.0, 0.37 * ambient + 0.77 * sh1[ey])
    spec_sk += wet_line * (0.051 * ambient + 0.107 * sh1) * (0.67 + 0.34 * pore)
    # hair: Kajiya-Kay along strands flowing from the crown
    # Guide tangents are head-local, shading normals are world-space.
    tangent = grooming.direction(head, lx, ly, lz)
    if beard.any():
        tangent[:, beard] = facial_hair.direction(lx[beard], ly[beard], lz[beard])
    tx, ty, tz = np.einsum("ij,jn->in", head.R, tangent)
    dotn = tx * nx + ty * ny + tz * nz
    tx, ty, tz = normalize(tx - nx * dotn, ty - ny * dotn, tz - nz * dotn)
    th = tx * hx + ty * hy + tz * hz
    sinth = np.sqrt(np.clip(1 - th * th, 0, 1))
    azim = np.arctan2(lx, lz + 0.1)
    strand = 0.55 + 0.45 * vnoise(azim * 90, ly * 3, 0) + 0.25 * (vnoise(azim * 400, ly * 8, 3) - 0.5)
    spec_hr = (sinth**85) * 0.065 * sh1 * strand + (sinth**16) * 0.017 * strand
    if head.hair == "buzz":
        spec_hr[hr & ~beard] *= 0.42
    spec = np.where(sk, spec_sk, np.where(ey, spec_ey, np.where(hr, spec_hr, (ndh**8) * 0.02 * sh1)))
    if head.frames:
        spec[frame] = 0.36 * (ndh[frame] ** 57) * sh1[frame] + 0.13 * fres[frame]
    if head.earrings:
        spec[jewel] = 0
        col[jewel] += head.earrings.reflect(
            nx[jewel],
            ny[jewel],
            nz[jewel],
            vx[jewel],
            vy[jewel],
            vz[jewel],
            ndh[jewel],
            head.light_side,
            sh1[jewel],
        )
    col += spec[:, None] * key[None, :] * 0.6
    # Forward transmission through the edges of translucent fibres.
    # Silver fibres are less opaque than dark ones. Blending some broad
    # sky into their shadows also preserves the underlying flow.
    if hr.any():
        density = strand[hr]
        wrap = np.clip(0.61 + ndl2[hr] * 0.4, 0, 1)
        col[hr] += alb[hr] * (0.072 * wrap + 0.026)[:, None]
        col[hr] *= (0.69 + 0.43 * density)[:, None]
    # Corneal light reaches the lower iris, even under a shaded upper lid.
    scatter = 0.434 * ambient + 0.684 * sh1[ey]
    col[ey] += alb[ey] * (scatter * iris_mask * np.clip(0.126 - 0.214 * iy, 0, 1))[:, None]

    if oral.any():
        # Scatter through translucent enamel softens the shadow of the
        # upper lip. Use the curved dental arch for the broad incident
        # light so the teeth turn into shade with the rest of the head.
        axis = 6.66 * lx[oral]
        tx, ty, tz = head.Rn @ L1
        arc = (axis * tx - 0.086 * ty + tz) / np.sqrt(1.007 + axis * axis)
        enamel = np.clip(arc, 0.0, 1.0) * (0.319 + 0.681 * sh1[oral])
        bounce = (0.272 * ambient + 0.091 * sh1[oral])[:, None]
        col[oral] = alb[oral] * (bounce + 0.397 * key * enamel[:, None])
    img[k] = col
    depth = np.where(hit, t, 12.0).reshape(Hs, Ws)

    def full(v, fill=0.0):
        a = np.full((N,) + v.shape[1:], fill, F)
        a[k] = v
        return a.reshape((Hs, Ws) + v.shape[1:])

    img = img.reshape(Hs, Ws, 3)
    g = dict(
        camera=Camera(cam, fov, Ws, Hs), color=img, depth=depth, mat=full(mat.astype(F), -1), albedo=full(alb)
    )
    if not clay:
        from .strands import eyelashes

        # Local ambient shadow at creases and a soft lift on rounded
        # surfaces. Keep teeth and lids in the same continuous surface.
        normal = full(np.stack([nx, ny, nz], 1))
        bend = skin.curvature(normal, g["mat"], scale)
        warmth = np.array([0.217, 0.277, 0.309], F)
        img *= 1 + 0.107 * np.maximum(0, bend[..., None]) + warmth * np.minimum(0, bend[..., None])
        del bend

        eyelashes(g, head)
        if head.frames:
            head.frames.transmit(head, g, np.stack((dx, dy, dz)))
    if gbuf:
        iris = np.zeros_like(lipw)
        iris[ey] = iris_mask
        light = np.clip(ndl1, -1, 1) * sh1
        g.update(
            beard=full(beard) > 0,
            lip=full(lipw * sk),
            iris=full(iris),
            features=full(feature * sk),
            hit=hit.reshape(Hs, Ws),
            normal=full(np.stack([nx, ny, nz], 1)) if clay else normal,
            light=full(light, -1),
            shadow=full(sh1, 1),
            ao=full(occ, 1),
            spec=full(spec),
            local=full(np.stack([lx, ly, lz], 1)),
        )
        return g
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
        depth = depth.reshape(H, ss, W, ss).mean((1, 3))
    return grade(img, depth, focus=cam[2] - 0.33, aperture=aperture, expo=expo, seed=seed)


def grade(img, depth, focus=4.27, aperture=0.10, expo=1.0, seed=0):
    """Photographic finish (after winter-mail's LENS + GRADE passes):
    contact darkening is in the renderer; here lens focus, bloom pyramid,
    vignette, filmic curve, colour lift and film grain."""
    from .optics import blur

    H, W = depth.shape
    sc = W / 512.0
    # Accumulate bloom and evaluate focus levels one at a time, instead
    # of holding ten full-resolution RGB images throughout this function.
    scales = (1.0, 2.2, 4.8, 10.0, 20.0, 40.0)
    weights = (0.219, 0.181, 0.177, 0.175, 0.139, 0.109)
    bloom = np.zeros_like(img)
    for radius, weight in zip(scales, weights):
        layer = blur(img, radius * sc)
        bloom += weight * layer
        if radius == 20.0:
            hot = np.maximum(0, layer - 0.38)
    del layer
    c = img
    if aperture:
        # Circle of confusion in pixels at 512 wide.
        coc = aperture * 400.0 * np.abs(1.0 - focus / np.maximum(depth, 0.1))
        coc = blur(coc, 2 * sc)[..., None]
        maximum = coc.max()
        # Keep foreground separate from background at a sharp boundary.
        fg = (depth < 11.0).astype(F)[..., None]

        def masked(mask, sigma):
            return blur(img * mask, sigma) / np.maximum(blur(mask, sigma), 1e-4)

        ranges = ((0.41, 2.61), (2.3, 5.72), (5.1, 12.97), (11.21, 27.0))
        for radius, (lo, hi) in zip(scales, ranges):
            if maximum <= lo:
                break
            sigma = sc * radius
            f = sstep(lo, hi, coc)
            plane = masked(fg, sigma) * fg + masked(1 - fg, sigma) * (1 - fg)
            c = c * (1 - f) + plane * f
            del plane
    c = c * 0.985 + 0.045 * bloom + 0.03 * hot
    yy, xx = np.mgrid[0:H, 0:W]
    uvx, uvy = xx / W - 0.5, yy / H - 0.5
    vign = 1.0 - 0.729 * (uvx * uvx + uvy * uvy)
    x = c * expo * vign[..., None] * 1.04
    x = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    x = x ** (1 / 2.11)
    x = x * np.array([1.009, 1.0, 0.992]) + np.array([0.003, 0.007, 0.018])
    rng = np.random.default_rng(seed)
    x = x + (rng.random((H, W, 1)) - 0.5) * 0.013
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8))

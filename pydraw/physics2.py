"""Wave 12 physics post-pass, part 2: growth, liquids, effects, sky and ground (see pydraw/physics.py), plus the
pixel renderer's drawing of non-solid effects (puffs, lightning, simulated ground)."""
import numpy as np

from .registry import CONCEPTS
from .physics import composite, _drop, _word_at


def _find(scene, toks, concepts=None, words=None):
    for i, e in enumerate(scene["entities"]):
        w = (e.get("word") or e["concept"]).split()[-1]
        if (concepts and e["concept"] in concepts) or (words and (w in words or w.rstrip("s") in words)):
            return i, e
    return None, None


def _host_after(scene, toks, idx_word, exclude=()):
    """the first entity named at or after token position idx_word (the host of 'X from / covering Y')"""
    best = None
    for i, e in enumerate(scene["entities"]):
        if i in exclude or e["concept"].startswith("sim "):
            continue
        j = _word_at(toks, e, idx_word)
        if j is not None and (best is None or j < best[0]):
            best = (j, i, e)
    return best


def _col(name):
    from .understanding import COLORS
    return tuple(COLORS[name]) if name in COLORS else None


FROST_WORDS = {"frost", "frosty", "frosted", "rime", "hoarfrost", "icy"}
GLASS_HOSTS = {"window", "windshield", "windscreen", "pane"}


def h_frost(scene, toks, text, trace):
    if not any(t in FROST_WORDS for t in toks) and "ice crystals" not in text:
        return
    hi, h = _find(scene, toks, concepts=GLASS_HOSTS, words=GLASS_HOSTS)
    if h is None:
        return
    name = composite("frost", dict(host="window", seed=0, cover=.32), h["concept"], trace)
    if name:
        h.update(concept=name, count=1)
        for k in range(len(scene["entities"]) - 1, -1, -1):
            if scene["entities"][k]["concept"] in ("frost", "ice", "icicle"):
                _drop(scene, k)
        trace.append("physics: frost grown on the window glass (DLA from the frame)")


IVY_WORDS = {"ivy", "creeper", "creepers", "ivies"}
IVY_HOSTS = {"wall", "house", "building", "fence", "cottage", "castle", "tower", "barn", "church", "facade"}


def h_ivy(scene, toks, text, trace):
    if not any(t in IVY_WORDS for t in toks):
        return
    from pydraw3d.sim.build import get_model
    hi, h = _find(scene, toks, concepts=IVY_HOSTS, words=IVY_HOSTS)
    if h is None or get_model(h["concept"]) is None:
        # rule (combos): any building-sized thing can carry ivy (cabin, hut, ruins, temple...), the tallest one wins
        best = None
        for i, e in enumerate(scene["entities"]):
            c = CONCEPTS.get(e["concept"], {})
            if e["concept"].startswith("sim ") or c.get("animal") or e["concept"] == "person" or (e.get("word") or "").rstrip("s") in IVY_WORDS:
                continue
            if c.get("height", 0) >= 1.5 and get_model(e["concept"]) is not None and (best is None or c["height"] > best[0]):
                best = (c["height"], i, e)
        hi, h = (best[1], best[2]) if best else (None, None)
    if h is None and ("wall" in toks or "walls" in toks or any(t in ("covered", "covering", "overgrown", "covers") for t in toks)):
        # rule (combos): ivy needs something to climb. "a sign on a wall covered in ivy" - the parse drops the wall into
        # the place, so the ivy entity itself becomes the wall it grows on, standing behind what was "on" it
        ii, iv = _find(scene, toks, words=IVY_WORDS)
        if iv is not None and get_model("wall") is not None:
            iv.update(concept="wall", word="wall", count=1, size=max(iv.get("size") or 1.0, 1.7))   # a backdrop wall, taller than the sign
            scene["relations"] = [(b, "in_front_of", a) if (a == ii and r == "on") else (a, "in_front_of", b) if (b == ii and r == "on")
                                  else (a, r, b) for a, r, b in scene["relations"]]
            scene["actions"] = [x for x in scene.get("actions", []) if x.get("object") != ii]
            hi, h = ii, iv
            for e in scene["entities"]:
                if e.get("wall"):   # a thing "on a wall" stands in front of the ivy wall, not on the room's back wall
                    e["wall"] = False
            if scene.get("place") == "room" and not any(t in ("room", "inside", "indoors", "kitchen", "bedroom", "office", "hall") for t in toks):
                scene["place"] = "field"   # an ivy-covered wall is outdoors unless the prompt says otherwise
            trace.append("physics: ivy with nothing to climb -> an ivy-covered wall behind the scene")
    if h is None:
        return
    cover = .95 if any(t in ("covering", "covered", "overgrown", "covers") for t in toks) else .7
    name = composite("ivy", dict(host=h["concept"], seed=0, host_color=_col(h.get("color")), cover=cover), h["concept"], trace)
    if name:
        h.update(concept=name, count=1, color=None)
        for k in range(len(scene["entities"]) - 1, -1, -1):
            e = scene["entities"][k]
            if (e.get("word") or e["concept"]).rstrip("s") in IVY_WORDS or e["concept"] in ("ivy", "vine"):
                _drop(scene, k)
        trace.append("physics: ivy grown over the %s (space colonisation)" % h["concept"])


def h_web(scene, toks, text, trace):
    if not ("cobweb" in toks or "spiderweb" in toks or "web" in toks or "webs" in toks):
        return
    if "cobweb" not in toks and "spiderweb" not in toks and not any(t in ("spider", "spiders", "dew", "orb", "dewy", "silk") for t in toks):
        return
    name = composite("web", dict(seed=0, spider=int("cobweb" not in toks)), None, trace, setting="field", row="front")
    if not name:
        return
    i, e = _find(scene, toks, concepts={"spider"})
    if e is not None:
        e.update(concept=name, count=1)
    else:
        scene["entities"].insert(0, {"concept": name, "word": "web", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                     "pose": None, "facing": None, "stack": False, "color_explicit": False})
        scene["relations"] = [(a + 1, r, b + 1) for a, r, b in scene["relations"]]
    trace.append("physics: orb web as a sagging spring network")


def h_melt(scene, toks, text, trace):
    if not any(t in ("melting", "melted", "melts", "dripping", "drippy") for t in toks):
        return
    i, e = _find(scene, toks, concepts={"candle", "melting candle"}, words={"candle"})
    if e is None:
        return
    name = composite("melt", dict(seed=0), "candle" if "candle" in CONCEPTS else e["concept"], trace)
    if name:
        e.update(concept=name, count=min(e.get("count", 1), 3))
        trace.append("physics: candle wax flowing down and freezing into drips")


PASTA = {"spaghetti", "pasta", "noodles", "linguine", "fettuccine", "tagliatelle"}


def h_rods(scene, toks, text, trace):
    if not any(t in PASTA for t in toks):
        return
    i, e = _find(scene, toks, concepts={"noodles", "spaghetti", "pasta"}, words=PASTA)
    if e is None:
        return
    pi, pe = _find(scene, toks, concepts={"plate", "dish"})
    spec = dict(seed=0, sauce=int(any(t in ("sauce", "tomato", "bolognese", "marinara", "meatballs", "meatball") for t in toks)),
                meatballs=int(any(t in ("meatballs", "meatball") for t in toks)),
                plate_color=_col(pe.get("color")) if pe is not None else None)
    name = composite("rods", spec, "plate", trace, setting="table")
    if name:
        e.update(concept=name, count=1)
        if pe is not None:
            _drop(scene, pi)
        trace.append("physics: spaghetti strands dropped as rods onto a plate")


def h_crumple(scene, toks, text, trace):
    if not any(t in ("crumpled", "crumple", "crumpling", "scrunched", "wadded", "balled") for t in toks) and "paper ball" not in text:
        return
    words = {"paper", "ball", "napkin", "letter", "note", "newspaper", "receipt", "sheet"}
    i, e = _find(scene, toks, concepts=words, words=words)
    if e is None:
        return
    name = composite("crumple", dict(seed=0), None, trace, setting="table", row="front")
    if name:
        e.update(concept=name, count=min(e.get("count", 1), 4))
        trace.append("physics: a paper sheet squeezed into a crumpled ball (mass-spring + self-collision)")


def h_reef(scene, toks, text, trace):
    if not ("reef" in toks or "coral" in toks or "corals" in toks):
        return
    i, e = _find(scene, toks, concepts={"coral", "coral reef", "reef"}, words={"coral", "reef"})
    if e is None:
        return
    name = composite("reef", dict(seed=0), e["concept"], trace, setting="underwater")
    if name:
        e.update(concept=name, count=1)
        trace.append("physics: corals grown (space colonisation, reaction-diffusion, DLA)")


LIQUIDS = {"water": None, "milk": (250, 250, 245), "juice": (250, 160, 40), "wine": (120, 20, 40), "tea": (170, 100, 40),
           "coffee": (80, 50, 30), "lemonade": (245, 240, 170), "beer": (230, 170, 50), "oil": (220, 190, 60)}
POURERS = {"jug", "pitcher", "kettle", "teapot", "bottle", "carafe", "jar", "pot"}


def h_pour(scene, toks, text, trace):
    if not any(t in ("pouring", "poured", "pours", "pour", "streaming") for t in toks):
        return
    hi, h = _find(scene, toks, concepts=POURERS, words=POURERS)
    if h is None:
        return
    from pydraw3d.sim.build import get_model
    if get_model(h["concept"]) is None:
        return
    liq = next((t for t in toks if t in LIQUIDS), "water")
    name = composite("pour", dict(host=h["concept"], seed=0, host_color=_col(h.get("color"))), h["concept"], trace,
                     setting="table", default_color=LIQUIDS[liq])
    if name:
        h.update(concept=name, count=1, color=None, color_explicit=False)
        for k in range(len(scene["entities"]) - 1, -1, -1):
            c = scene["entities"][k]["concept"]
            if c in LIQUIDS or (c in ("glass", "wine glass", "cup") and "into" in toks):
                _drop(scene, k)
        if scene.get("place") in ("water", "sea", "lake", "river", "ocean"):
            scene["place"] = None   # rule: 'water' was the poured liquid, not the setting
        trace.append("physics: %s poured from the %s (ballistic stream, thinning)" % (liq, h["concept"]))


def h_splash(scene, toks, text, trace):
    if not any(t in ("splash", "splashing", "splashes", "raindrop") for t in toks):
        return
    i, e = _find(scene, toks, concepts={"puddle", "pond"}, words={"puddle"})
    if e is None or (e.get("attrs") or {}).get("stood_in"):   # night characters 2: someone splashing IN the puddle
        return
    name = composite("splash", dict(seed=0), e["concept"], trace, setting="street")
    if name:
        e.update(concept=name, count=1)
        trace.append("physics: drop impact: crown jets, droplets and wave-equation ripples")


FX_WORDS = {"smoke": "smoke", "smoking": "smoke", "smoky": "smoke", "steam": "steam", "steaming": "steam",
            "steamy": "steam", "vapor": "steam", "vapour": "steam"}
WARM = ("cup", "mug", "coffee", "tea", "teapot", "kettle", "bowl", "soup", "pot", "coffee cup", "teacup")


def h_fx(scene, toks, text, trace):
    js = [k for k, t in enumerate(toks) if t in FX_WORDS]
    if not js:
        return
    fx = FX_WORDS[toks[js[0]]]
    ents = scene["entities"]
    smoke_e = {k for k, e in enumerate(ents) if (e.get("word") or "") in FX_WORDS or e["concept"] in ("smoke", "steam")}
    best = _host_after(scene, toks, js[0] + 1, exclude=smoke_e) or _host_after(scene, toks, 0, exclude=smoke_e)
    if best is None:
        return
    _, hi, h = best
    if fx == "smoke" and h["concept"] in WARM:
        fx = "steam"
    from pydraw3d.sim.build import get_model
    if get_model(h["concept"]) is None:
        return
    host = h["concept"]
    if host == "chimney" and "house" in CONCEPTS:
        # rule: a chimney is seen on its house (the house model has one; a lone chimney stack reads as a box)
        host = "house"
    name = composite("fx", dict(host=host, fx=fx, seed=0), host, trace)
    if name:
        h["concept"] = name
        for k in sorted(smoke_e, reverse=True):
            if k != hi:
                _drop(scene, k)
        trace.append("physics: %s rising from the %s (buoyant curl-noise particles)" % (fx, h["concept"]))


def h_sky_ground(scene, toks, text, trace):
    fx = scene.setdefault("sim_fx", [])
    if "lightning" in toks and "bolt" not in toks[toks.index("lightning") + 1:toks.index("lightning") + 2]:
        fx.append("lightning")
        if not scene.get("weather"):
            scene["weather"] = "rain"
        trace.append("physics: lightning channel by dielectric breakdown")
    if any(t in ("cracked", "cracks", "parched", "drought", "cracking") for t in toks) and \
            any(t in ("floor", "ground", "earth", "mud", "soil", "clay", "desert", "riverbed", "lakebed", "land") for t in toks) \
            and not scene["entities"]:
        fx.append("cracks")
        scene["place"] = "desert"
        scene["room"] = None
        if "cracks" not in scene.setdefault("features", []):
            scene["features"].append("cracks")
        trace.append("physics: drying-mud crack network (relaxed Voronoi + second generation)")
    if any(t in ("dune", "dunes") for t in toks):
        fx.append("dunes")
        if scene.get("place") in (None, "field", "desert"):
            scene["place"] = "desert"
        if "dunes" not in scene.setdefault("features", []):
            scene["features"].append("dunes")
        if not any(t in ("day", "noon", "morning", "midday", "night", "sunset", "sunrise", "dusk", "dawn", "evening") for t in toks):
            # rule: dune relief only shows under a low sun (raking light); with no time asked, it is late afternoon
            scene["time"] = "sunset"
        trace.append("physics: dune field from the Werner slab model")


HANDLERS = [h_frost, h_ivy, h_web, h_melt, h_rods, h_crumple, h_reef, h_pour, h_splash, h_fx, h_sky_ground]


# ------------------------------------------------------------------ pixel-renderer effects
CHIMNEY_HOSTS = {"house", "cabin", "cottage", "log cabin", "farmhouse", "barn", "hut", "chalet", "lodge", "factory", "bakery",
                 "campfire", "bonfire", "fire", "fire pit", "fireplace", "candle", "torch"}


def draw_puffs(cv, ctx, inst, res):
    """smoke / steam particles above a pixel-art host: translucent soft discs, lit from above"""
    X, r, op, col = res["X"], res["r"], res["op"], res["col"]
    import re as _re
    from pydraw.atmos import on as _aon
    hm = _re.search(r"host=([a-z ]+?)(:|$)", str(getattr(inst, "concept", "")))
    if getattr(cv, "ss", 2) == 1 and _aon("chimney") and hm and "smoke" in str(inst.concept) and hm.group(1) in CHIMNEY_HOSTS:
        # rule (night pixel2, chimney): smoke "from the chimney" rises from the host's chimney (atmos.chimney_smoke);
        # the free-standing puff cloud laid out beside the house read as a grey blob in the sky
        cv.chimney_hosts = set(getattr(cv, "chimney_hosts", set())) | {hm.group(1)}
        return
    f = -1 if getattr(inst, "facing", None) == "left" else 1
    cid = cv.cur_id
    cv.cur_id = None
    for i in np.argsort(X[:, 2])[::-1]:
        if op[i] < .03:
            continue
        x = inst.x + X[i, 0] * inst.h * f
        y = inst.y - X[i, 1] * inst.h
        R = max(.8, r[i] * inst.h)
        k = .45 if col[0] > 200 else 1.0   # rule: steam is thin and translucent, smoke is dense
        cv.ellipse(x, y, R, R * .9, tuple(min(255, int(v * 1.05)) for v in col), alpha=min(.5, op[i] * .35) * k)
        cv.ellipse(x - R * .2, y - R * .25, R * .6, R * .5, tuple(min(255, int(v * 1.2)) for v in col), alpha=min(.4, op[i] * .25) * k)

    cv.cur_id = cid


def draw_bolt(cv, ctx, scene, rng, W, y0, u):
    """pixel lightning: the DBM channel, a thick glowing core on the main path, thin branches"""
    from pydraw3d.sim.growth import dbm_lightning
    from pydraw3d.sim.build import cached
    cells, parent, main = cached(("bolt", 0), lambda: dbm_lightning(seed=0))
    sx = (y0 * .97) / 150
    ox = rng.uniform(.3, .7) * W - 45 * sx
    P = [(c[1] * sx + ox, c[0] * sx) for c in cells]
    ms = set(main)
    from pydraw.atmos import on as _aon
    # rule (night pixel round 3, bolt2): on a grey day-storm sky the wide glow read as a smoke worm: thin it
    day = scene.get("time") == "day" and getattr(cv, "ss", 2) == 1 and _aon("bolt2")
    for i, p in enumerate(parent):
        if p >= 0 and i in ms and not day:
            cv.capsule(P[p][0], P[p][1], P[i][0], P[i][1], 2.2 * u, (170, 180, 255), alpha=.35)
    br = day and _aon("bolt3")
    for i, p in enumerate(parent):
        if p >= 0 and not br:   # (bolt3: by day the whole bolt is stamped after the finish, below)
            cv.capsule(P[p][0], P[p][1], P[i][0], P[i][1], (.7 if i in ms else .3) * u, ((235, 242, 255) if day else (255, 255, 235)) if i in ms else (215, 220, 255))
    if day:
        # the pixel palette had no near-white for a few bolt pixels on a grey storm sky (it came out yellow-green):
        # the main channel is stamped back after the pixel finish, like writing (typography.restamp)
        st = getattr(cv, "text_stamps", None)
        if st is None:
            st = cv.text_stamps = []
        # rule (night pixel2, bolt3): the thin side branches snapped to pale yellow too - stamp them a cooler, dimmer
        # blue-white so the bolt stays one electric colour (main channel brightest)
        for i, p in enumerate(parent):
            if p >= 0 and (i in ms or br):
                (ax, ay), (bx, by) = P[p], P[i]
                n = int(max(abs(bx - ax), abs(by - ay))) + 1
                for k in range(n + 1):
                    x, y = int(ax + (bx - ax) * k / n), int(ay + (by - ay) * k / n)
                    for xx in ((x, x + 1) if br and i in ms else (x,)):   # the main channel 2 px wide
                        if 0 <= xx < cv.w and 0 <= y < cv.h and not cv.ids[y][xx]:
                            st.append((xx, y, (240, 246, 255) if i in ms else (196, 206, 238), 0))


def ground_fx(cv, ctx, scene, trace):
    """pixel ground for 'cracks' (mud plates) and 'dunes' (wind-blown sand), drawn in perspective from the same
    simulated maps the 3D world uses"""
    from pydraw3d.sim.growth import drying_cracks, werner_dunes
    from pydraw3d.sim.build import cached
    W, H, y0 = cv.w, cv.h, int(ctx.y0)
    fs = scene.get("features", [])
    if "cracks" in fs:
        M, _ = cached(("cracks", 0), lambda: drying_cracks())
        n = M.shape[0]
        mud = (200, 160, 112)
        for y in range(max(y0 + 1, 0), H):
            Z = W * .9 / max(y - y0, .5)
            if Z > 40:
                continue
            fade = min(1.0, 8.0 / Z)
            row = cv.px[y]
            for x in range(W):
                X = (x - W / 2) * Z / W
                v = M[int(Z * .25 * n) % n, int(X * .25 * n) % n]
                c = mud if v < .35 else tuple(m * (.35 + .4 * (1 - v)) for m in mud)
                a = .95 * fade
                p = row[x]
                p[0] += (c[0] - p[0]) * a
                p[1] += (c[1] - p[1]) * a
                p[2] += (c[2] - p[2]) * a
        trace.append("physics: pixel ground = drying-crack map in perspective")
    if "dunes" in fs:
        from pydraw3d.sim.worldfx import dunes as dune_h
        sand = np.array([228, 186, 124], float)
        top_lim = max(0, y0 - W // 4)
        Zs = 1.5 * 1.025 ** np.arange(190)
        sun = -1.0 if ctx.sun[0] < W / 2 else 1.0
        # rule: a column caster: march each pixel column from near to far over the simulated dune height map,
        # painting only what rises above everything nearer, shaded by the slope facing the sun (raking light)
        for x in range(W):
            X = (x - W / 2) * Zs / W
            h = dune_h(X, Zs, 30.0) * 2.2 * np.clip((Zs - 3) / 10, 0, 1)
            e = .2
            gx = (dune_h(X + e, Zs, 30.0) - dune_h(X - e, Zs, 30.0)) / (2 * e) * 2.2
            ys = (y0 + (1.0 - h) * W / Zs).astype(int)
            ymax = H
            for k in range(len(Zs)):
                if ys[k] < ymax:
                    # rule (pixel look): three flat bands - sunlit face, plain sand, slip-face shadow
                    sl = gx[k] * sun
                    band = 2 if sl > .12 else 0 if sl < -.12 else 1
                    c = (np.array([170, 108, 78]), sand, np.array([246, 206, 140]))[band]
                    haze = min(1.0, Zs[k] / 120)
                    c = c * (1 - haze * .5) + np.array([240, 205, 170]) * haze * .5
                    for yy in range(max(ys[k], top_lim), min(ymax, H)):
                        p = cv.px[yy][x]
                        p[0], p[1], p[2] = c
                    ymax = max(ys[k], top_lim)
                if ymax <= top_lim:
                    break
        trace.append("physics: pixel ground = Werner dune field, column-cast")

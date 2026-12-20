"""Opt-in ray-marched adult portraits. Uses the same prompt grammar as fig2d."""

from dataclasses import dataclass
import re
import numpy as np

from .. import style_for, value
from ..layout import Person, Pose
from ...canvas import Image


def subject(person, pose, seed, text):
    from .model import Head
    from .photography import GARMENT, swatch
    from .lips import lipstick
    from .identity import proportions
    from .wardrobe import style as garment
    from .beard import cut
    from .acting import accents, expression, pose_controls, wink_side

    male = person.sex > 0.5
    hair = {
        "bald": "none",
        "bob": "bob",
        "short": "short",
        "buzz": "buzz",
        "curly": "curly",
        "bun": "bun",
        "ponytail": "ponytail",
        "long": "long",
    }.get(person.hair_style, "short" if male else "long")
    from .grammar import braid_sides, silvering

    plaits = braid_sides(text, seed)
    if plaits:
        hair = "braids"
    curls = hair == "curly"
    if hair in ("ponytail", "bun"):
        curls = bool(re.search(r"\b(?:curly|coily|curled|curls|ringlets)\b", text, re.I))
    if hair == "curly":
        from .grammar import feature_phrases, hair_description

        if re.search(r"\b(?:bob|shoulder.length)\b", text, re.I):
            hair = "bob"
        elif re.search(r"\blong\b(?! (?:face|beard))", hair_description(feature_phrases(text)[0]), re.I):
            hair = "long"
    hair_rgb, shade = value.hair_rgb(person.hair_color, seed, person.age, person.skin)
    # Adapt the flatter art palette to fibres with warm specular
    # highlights. Keep vivid dye an explicit choice of the prompt.
    if shade in ("blonde", "blond", "golden"):
        hair_rgb *= np.array([0.87, 0.865, 1.097], np.float32)
    elif shade in ("grey", "gray", "silver", "white", "platinum"):
        hair_rgb = 0.93 * hair_rgb.mean() + 0.07 * hair_rgb
    elif shade in ("red", "ginger", "copper", "auburn", "brown", "chestnut"):
        if not re.search(
            r"\b(?:bright|vivid|dyed|neon|fiery) (?:\w+[ -]){0,3}(?:haired|hair|bob|curls|bun|ponytail|locks)\b",
            text,
            re.I,
        ):
            hair_rgb = 0.76 * hair_rgb + 0.135 * hair_rgb.mean()
    if shade in ("blonde", "blond", "brown", "red", "auburn", "grey", "gray"):
        if mod := re.search(
            rf"\b(dark|light) {shade}(?:[ -](?:curly|long|wavy|short|straight)){{0,2}}[ -](?:hair|haired|braids?|bob|curls|ponytail|bun)\b",
            text,
            re.I,
        ):
            hair_rgb *= 0.658 if mod[1].lower() == "dark" else 1.21
            hair_rgb = np.clip(hair_rgb, 0, 1)
    beard_rgb = (
        value.hair_rgb(person.beard_color, seed, person.age, person.skin)[0] if person.beard_color else None
    )
    silver_hair, silver_beard = silvering(text)
    # Dark base fibres remain between the silver hairs. Use a neutral
    # undertone when the prompt doesn't name the underlying hair colour.
    pepper = np.array([0.214, 0.200, 0.193], np.float32)
    if silver_hair == "mixed":
        hair_rgb, shade = pepper, "salt and pepper"
    if silver_beard:
        beard_rgb = pepper
    iris, eye_color = value.eye_rgb(person.eye_color, seed)
    cloth, _ = value.cloth_rgb(person.cloth_color, seed)
    if fabric := GARMENT.search(text):
        if fabric[1] or fabric[2].lower() not in value.CLOTH:
            cloth = 0.919 * swatch(fabric)
    elif not person.cloth_color:
        # Keep the seed's hue in the wardrobe. Muted dyes leave the
        # brightest colours for the face unless a colour was requested.
        cloth = 0.54 * cloth + 0.325 * cloth.mean()
    spec = expression(text, person, seed)
    identity = proportions(person, seed, text)
    identity["hair_dye"] = bool(person.hair_color or silver_hair)
    identity["silver_hair"] = silver_hair
    identity["silver_beard"] = silver_beard
    identity["plaits"] = plaits
    identity["smile"] = float(np.clip(-spec.p["corner"] / 0.15, -1.0, 1.35)) or 0.0
    identity["mouth_w"] *= 1 + 0.54 * (spec.p["mouth_w"] - 1)
    part = np.random.default_rng(seed + 601).uniform(-0.105, 0.105)
    if hair == "braids":
        part = 0.0
    if hair == "short" or person.fringe == "side":
        part = (0.091 + 0.66 * abs(part)) * (1 if part >= 0 else -1)
    if re.search(r"\b(?:middle|cent(?:er|re)) part(?:ed|ing)?\b", text, re.I):
        part = 0.0
    elif side := re.search(r"\b(?:part(?:ed|ing)? on (?:the )?)(left|right)\b", text, re.I):
        part = 0.112 if side[1].lower() == "left" else -0.112
    glasses = person.glasses or re.search(
        r"\b(?:sunglasses|shades|sun glasses|eyeglasses|specs)\b", text, re.I
    )
    if re.search(
        r"\b(?:without|no)(?: \w+){0,3} (?:glasses|spectacles|sunglasses|eyeglasses|shades|specs)\b",
        text,
        re.I,
    ):
        glasses = False
    head = Head(
        seed=seed,
        glasses=text if glasses else None,
        lipstick=lipstick(text),
        beard=cut(person, text),
        beard_col=beard_rgb,
        garment=garment(text),
        torso_yaw=pose.torso_yaw,
        part=part,
        curls=curls,
        fringe=person.fringe,
        wavy=person.wavy,
        sex="m" if male else "f",
        hair=hair,
        hair_col=hair_rgb,
        iris=iris,
        cloth=cloth,
        skin=value.skin_rgb(person.skin, seed),
        ident=identity,
        spec=spec,
        light_side=pose.light_side,
        **pose_controls(text, pose, spec),
    )
    head.hair_color = shade if head.hair != "none" else None
    head.eye_color = eye_color
    head.action.wink = wink_side(text, pose.yaw)
    accents(head.action, text, seed)
    return head


@dataclass(frozen=True)
class Portrait:
    """A resolved prompt. Only size and camera sampling remain to be chosen."""

    text: str
    words: str
    framing: str
    person: Person
    pose: Pose
    head: object
    mode: str
    digits: int
    palm: bool
    drop: bool
    raining: bool
    lamp: float | None
    named: bool
    logo: bool
    sweat: bool
    numbered: bool
    source_code: bool
    third: int

    def expose(self, size, samples=1):
        """Build the same surface buffers for plot and for a multi-pass study."""
        cy, fov = camera_for(self.head, self.framing)
        if self.framing == "tight" or self.third:
            # Translate the camera instead of shifting or cropping pixels.
            centre = 0.129 * np.sin(self.head.yaw) - self.third * 4.34 * fov / 3
            return capture(self.head, size, cy, fov, samples=samples, cam_x=centre)
        return compose(self.head, size, cy, fov, samples=samples, digits=self.digits, palm=self.palm)

    def render(self, size, samples=1):
        if self.source_code:
            from .typeprint import print_portrait

            return print_portrait(self, size, samples)
        return self.develop(self.expose(size, samples))

    def develop(self, g):
        """Apply the requested illumination and medium to the visible surfaces."""
        if self.mode == "stage":
            from . import stage

            return stage.photograph(
                g, logo=self.logo, sweat=self.sweat, numbered=self.digits if self.numbered else 0
            )
        return finish(self.head, g, self.mode, raining=self.raining, drop=self.drop, lamp=self.lamp)

    def metadata(self, size, samples):
        head, pose, person = self.head, self.pose, self.person
        mode, framing = self.mode, self.framing
        digits, palm, drop, named = self.digits, self.palm, self.drop, self.named
        seed = head.seed
        return dict(
            seed=seed,
            mode=mode,
            framing=framing,
            age=person.age,
            emotion=head.action.emotion,
            intensity=head.action.level,
            wink=head.action.wink,
            raised_brow=head.action.raised_brow,
            tooth_gap=head.action.tooth_gap,
            under_eye=head.p["under_eye"],
            blush=head.p["blush"],
            gloss=head.p["gloss"],
            crooked_smile=head.action.crooked,
            dimples=head.p["dimples"],
            cleft_chin=head.p["cleft"],
            beauty_mark=head.p["beauty_mark"],
            yaw=pose.yaw,
            pitch=round(float(-np.degrees(head.pitch)), 5),
            roll=pose.roll,
            hair=head.hair,
            braids=len(head.p["plaits"]),
            hair_color=head.hair_color,
            eye_color=head.eye_color,
            gaze=tuple(map(float, head.gaze)),
            eye_closure=head.action.closure,
            mouth_opening=head.action.opening,
            curls=head.curls,
            wavy=head.wavy,
            beard=head.beard,
            silver_hair=head.p["silver_hair"],
            silver_beard=head.p["silver_beard"],
            glasses=head.frames is not None,
            earrings=f"{head.earrings.finish} {head.earrings.shape}" if head.earrings else None,
            garment=head.garment,
            fingers=digits,
            palm_up=palm,
            droplet=drop,
            source_code=self.source_code,
            third={-1: "left", 0: None, 1: "right"}[self.third],
            stage_logo=self.logo,
            sweating=self.sweat,
            numbered_fingers=self.numbered,
            preset="Elizabeth Holmes" if named else None,
            lipstick=head.lipstick is not None,
            samples=samples,
            light_side=head.light_side,
            backdrop=head.paper[0] if head.paper else None,
            light_angle=self.lamp,
            lighting_pattern=head.pattern,
            torso_yaw=pose.torso_yaw,
            expanded_prompt=self.words,
            recipe=dict(
                text=self.text, seed=seed, size=size, style="studio-hq" if samples == 4 else "studio"
            ),
        )


def compile_prompt(text, seed=0, *, scene=None, style_arg="pixel"):
    """Parse the same words for the public render and the offline viewers.

    Return None to leave groups, non-portraits and children to the other
    renderers. A named still is a text abbreviation with a printable expansion.
    """
    from ... import prepare
    from .direction import pose_for, lamp_angle, composition
    from .grammar import framing_for, hand_pose, expand_name, normalize

    from . import earrings, photography

    # A named dye, a dark complexion, and a charcoal drawing can use the
    # same colour words as the background. Parse only the sitter and
    # medium here. Keep the original scene and prompt intact for replay.
    def separate(words, parsed=None):
        sitter = photography.BACKDROP.sub(" ", photography.NOIR.sub(" ", words))
        sitter = earrings.PIECES.sub(" ", sitter)
        sitter = photography.PATTERN.sub("lighting", sitter)
        if parsed is None or sitter != words:
            parsed = prepare(sitter, seed, 1.0, [])[0]
        return sitter, parsed

    normalized = normalize(text)
    sitter, scene = separate(normalized, scene if normalized == text else None)
    framing, named = framing_for(sitter, scene)
    if framing not in ("portrait", "closeup", "bust"):
        return None
    words = expand_name(normalized) if named else normalized
    if named:
        sitter, scene = separate(words)
        framing, _ = framing_for(sitter, scene)
        if framing not in ("portrait", "closeup", "bust"):
            return None
    seed = int(seed) % 2**32
    person = Person.from_text(sitter, seed, scene, stable=True)
    if person.age < 18:
        return None
    pose = pose_for(sitter, seed)
    head = subject(person, pose, seed, sitter)
    head.earrings = earrings.from_text(head, words)
    drop = bool(re.search(r"\bdrop of python\b", words, re.I))
    palm = drop or bool(
        re.search(
            r"\b(?:palm[ -]up|cupped (?:palm|hand)|cupping (?:her |his |their )?(?:palm|hand))\b", words, re.I
        )
    )
    digits = 5 if palm else hand_pose(words)
    lamp = lamp_angle(words)
    art = photography.GARMENT.sub(" ", sitter)
    mode = medium(art, scene if art == sitter else None, style_arg)
    if mode == "photo":
        if lamp is not None:
            mode = "softbox"
        elif (
            re.search(r"\b(?:conference stage|on (?:the |a )?stage|stage (?:lighting|lights))\b", words, re.I)
            and not drop
        ):
            mode = "stage"
        elif photography.NOIR.search(words):
            mode = "noir"
        elif photography.PATTERN.search(words):
            mode = "photo"
        elif photography.DAY.search(words):
            mode = "daylight"
        elif drop or re.search(r"\b(?:editorial portrait|press lighting)\b", words, re.I):
            mode = "editorial"
    if mode in ("daylight", "noir", "photo", "editorial"):
        head.light = mode
        if mode in ("photo", "noir") and (pattern := photography.PATTERN.search(words)):
            head.pattern = pattern[1].lower()
        head.paper = photography.paper(words)
    if not digits and photography.TIGHT.search(words):
        framing = "tight"
    raining = bool(re.search(r"\b(?:rain|rainy|raining|drizzle|downpour)\b", words, re.I))
    stage = mode == "stage"
    logo = stage and bool(re.search(r"\b(?:droplet|drop) (?:logo|emblem)\b", words, re.I))
    sweat = stage and bool(re.search(r"\b(?:sweat|sweating|perspiring)\b", words, re.I))
    numbered = (
        stage
        and digits > 0
        and not palm
        and bool(re.search(r"\bnumbered (?:fingers|fingertips)\b", words, re.I))
    )
    source_code = bool(
        re.search(
            r"\b(?:(?:in|from|of|using|with) python (?:source )?code|(?:python )?source code portrait)\b",
            words,
            re.I,
        )
    )
    # The hand already occupies its own side of the frame.
    third = 0 if digits else composition(words)
    return Portrait(
        text=text,
        words=words,
        framing=framing,
        person=person,
        pose=pose,
        head=head,
        mode=mode,
        digits=digits,
        palm=palm,
        drop=drop,
        raining=raining,
        lamp=lamp,
        named=named,
        logo=logo,
        sweat=sweat,
        numbered=numbered,
        source_code=source_code,
        third=third,
    )


def recipe_code(recipe):
    """Return a copyable Python call using only the regular plot arguments."""
    return (
        "from pydraw import plot\n\n"
        "image = plot(\n"
        f"    {recipe['text']!r},\n"
        f"    seed={recipe['seed']}, size={recipe['size']}, style={recipe['style']!r},\n"
        ")\n"
        'image.save("portrait.png")'
    )


def try_studio(text, scene, seed, size, style_arg, trace, *, samples=1):
    portrait = compile_prompt(text, seed, scene=scene, style_arg=style_arg)
    if portrait is None:
        return None
    pixels = portrait.render(size, samples)
    head, pose, person = portrait.head, portrait.pose, portrait.person
    mode, framing = portrait.mode, portrait.framing
    digits, palm, drop = portrait.digits, portrait.palm, portrait.drop
    if portrait.source_code:
        trace.append("studio: typeset in the Python source for each surface")
    if portrait.named:
        trace.append(f"studio: expanded prompt {portrait.words}")
    if head.pattern:
        trace.append(f"studio: {head.pattern} lighting")
    if portrait.lamp is not None:
        trace.append(f"studio: softbox {portrait.lamp:g} degrees")

    # The general parser and the portrait parser have different vocabularies.
    # Label the former explicitly so it does not report "hair" as undrawn.
    for i, entry in enumerate(trace):
        if entry.startswith("understand: not drawn, unknown words:"):
            trace[i] = entry.replace("not drawn, unknown words:", "outside the general scene grammar:")
    scene["studio"] = portrait.metadata(size, samples)
    # When the user selects Studio in words, a separate medium can
    # still come from plot(style="ink") etc. Replay the same two inputs.
    from .. import PARSER_STYLE, studio_cue

    if style_arg in PARSER_STYLE and style_arg != "pixel":
        recipe = scene["studio"]["recipe"]
        recipe["style"] = style_arg
        if not studio_cue(text):
            # A caller may have opted in through PYDRAW_EXP. Make the
            # copied call work outside that process as well.
            recipe["text"] = "PyDraw Studio, " + text
    if samples > 1:
        trace.append(f"studio: {samples} camera samples per pixel")
    if drop:
        trace.append("studio: one drop of Python")
    elif palm:
        trace.append("studio: cupped palm")
    elif digits:
        trace.append(f"studio: raised hand with {digits} fingers")
    if head.action.wink:
        trace.append("studio: wink")
    if head.frames:
        trace.append("studio: sunglasses" if head.frames.sun else "studio: glasses")
    if head.earrings:
        trace.append(f"studio: {head.earrings.finish} {head.earrings.shape} earrings")
    if head.beard:
        trace.append(f"studio: facial hair {head.beard}")
    if head.curls:
        trace.append("studio: coiled hair")
    elif head.wavy:
        trace.append("studio: wavy guide locks")
    trace.append(
        f"studio: {head.action.emotion} level {head.action.level}, age {person.age:.0f}, seed {seed}"
    )
    trace.append(
        f"studio: {mode}, {framing}, yaw {pose.yaw:.1f}, {head.hair} hair, smile {head.p['smile']:.1f}"
    )
    return Image(np.asarray(pixels), scene, trace, packed=True)


def medium(text, scene, style_arg):
    probe = re.search(r"\b(clay|depth|normals?|pigment|albedo) (?:pass|map|study|render)\b", text, re.I)
    if probe:
        return {"normals": "normal", "albedo": "pigment"}.get(probe[1].lower(), probe[1].lower())
    style, variant = style_for(text, scene, style_arg)
    mode = {"anime": "cel", "paint": "paint", "ink": "ink"}.get(style, "photo")
    if variant in ("realistic", "realistic portrait"):
        mode = "photo"
    if re.search(r"\b(pixel art|pixel|sprite|8-bit|16-bit)\b", text, re.I):
        mode = "pixel"
    if re.search(r"\b(last light|venetian blinds|window blinds)\b", text, re.I):
        mode = "window"
    if mode == "photo" and re.search(
        r"\b(?:neon|city lights|night street|rainy night|night city)\b", text, re.I
    ):
        mode = "neon"
    if mode == "photo" and re.search(
        r"\b(?:golden hour|dappled (?:sunlight|light|shade)|sunlit leaves|sunlit garden)\b", text, re.I
    ):
        mode = "golden"
    return mode


def camera_for(head, framing):
    """Vertical centre and horizontal half-field slope of a square image."""
    if framing == "tight":
        return -0.038, 0.109
    cam_y, fov = {"closeup": (-0.012, 0.143), "portrait": (-0.105, 0.173), "bust": (-0.25, 0.207)}[framing]
    if framing == "closeup":
        if head.hair == "bun":
            cam_y, fov = 0.036, 0.161
        elif head.curls:
            cam_y, fov = 0.012, 0.159
        elif head.hair not in ("buzz", "none"):
            cam_y, fov = -0.001, 0.147
    if framing == "portrait" and head.hair == "bun":
        cam_y, fov = -0.069, 0.177
    return cam_y, fov


def capture(head, size, cam_y, fov, *, samples=1, cam_x=0.0):
    """Trace a posed head once and return the surfaces needed for all media."""
    from . import model, fibres

    if samples not in (1, 4):
        raise ValueError("Studio supports 1 or 4 samples per pixel")
    camera = (cam_x, cam_y, 4.6)
    factor = 2 if samples == 4 else 1
    g = model.render(head, size, size, ss=factor, seed=head.seed, cam=camera, fov=fov, expo=0.83, gbuf=True)
    fibres.groom(g, head)
    g.update(size=size, seed=head.seed, light_side=head.light_side, curls=head.curls, pattern=head.pattern)
    if head.paper:
        g["paper"] = head.paper[1]
    return g


def develop(g, mode, *, raining=False):
    """Make one RGB Pillow image without changing the captured surfaces."""
    from PIL import Image as PILImage
    from . import model, fibres

    seed, size, side = g["seed"], g["size"], g["light_side"]
    cam = g["camera"]
    cam_y, fov = float(cam.origin[1]), cam.width / (2 * cam.focal)
    if mode in ("photo", "daylight", "noir"):
        from .photography import negative

        pixels = negative(g, mode)
    elif mode == "editorial":
        from .editorial import press

        color = g["color"] if g.get("lit_for_press", False) else press(g)
        pixels = model.grade(color, g["depth"], focus=4.244, expo=0.918, aperture=0.009, seed=seed)
    elif mode == "neon":
        from .cinema import neon

        pixels = neon(g, side, seed, bool(raining))
    elif mode == "golden":
        from .cinema import golden

        pixels = golden(g, side, seed, cam_y, fov)
    else:
        from . import media

        if mode == "window":
            pixels = media.window(g, cam_y, fov, seed)
        else:
            if mode == "paint":
                rgb = media.paint(g, seed)
            elif mode == "pixel":
                from . import sprite

                return sprite.paint(g, size)
            elif mode in ("ink", "cel"):
                rgb = {"ink": media.ink, "cel": media.cel}[mode](g)
            else:
                raise ValueError(f"Unknown Studio medium {mode!r}")
            pixels = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
    result = PILImage.fromarray(np.asarray(fibres.finish(pixels, g)))
    if cam.width > size:
        return result.resize((size, size), PILImage.Resampling.LANCZOS)
    return result


def compose(head, size, cam_y, fov, *, samples=1, digits=0, palm=False):
    """Frame the person and any gesture together before applying a medium."""
    if palm:
        from . import presenting

        g = capture(head, size, -0.093, max(fov, 0.185), cam_x=-0.288, samples=samples)
        presenting.up(g, head)
    elif digits:
        from .gesture import raised

        # Leave the left of frame clear for the palm, including the thumb.
        # Preserve a gap between the thumb and the nose on a near-profile.
        towards_hand = max(0.0, -np.sin(head.yaw))
        offset = -0.232 - 0.241 * towards_hand
        width = max(fov, 0.182 + 0.025 * towards_hand)
        g = capture(head, size, cam_y, width, samples=samples, cam_x=offset)
        raised(g, head, digits=digits)
    else:
        g = capture(head, size, cam_y, fov, samples=samples)
    return g


def finish(head, g, mode, *, raining=False, drop=False, lamp=None):
    """Apply the prompt's lighting and medium to a captured portrait."""
    from .lighting import PROBES, TurnLight

    if mode in PROBES:
        return TurnLight(head, g).probe(mode)
    if lamp is not None:
        rig = TurnLight(head, g)
        g = dict(g, color=rig.illuminate(lamp))
    elif drop:
        g = dict(g)
    if drop:
        from . import editorial

        if mode == "editorial":
            g["color"] = editorial.press(g)
            g["lit_for_press"] = True
        g["color"] = editorial.one_drop(g["color"], g)
    if mode == "softbox":
        return rig.photograph(g["color"])
    return develop(g, mode, raining=raining)


def draw(head, size, mode, cam_y, fov, *, samples=1, raining=False, digits=0, palm=False, drop=False):
    """Render a posed subject. Four samples use a 2 × 2 subpixel grid."""
    g = compose(head, size, cam_y, fov, samples=samples, digits=digits, palm=palm or drop)
    return finish(head, g, mode, raining=raining, drop=drop)

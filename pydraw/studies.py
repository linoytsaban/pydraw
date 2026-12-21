"""Shared examples and replay text for the local demo and the Space."""

EXAMPLES = [
    ["macro of a red butterfly with green cat eyes on its wings", 18, 768],
    ["extreme macro of a green human iris", 18, 768],
    ["macro of a wet poppy", 18, 768],
    ["macro of a peacock feather with a blue dragon eye", 18, 768],
    ["macro of a crimson dahlia with a golden ringed planet", 18, 768],
    ["macro of a copper sunflower", 18, 768],
    ["macro of a wet kiwi slice", 18, 768],
    ["macro of a silver butterfly with blood orange slices", 18, 768],
    ["macro of a wet red poppy beside a blue butterfly", 18, 768],
    ["night study of a ringed planet above a mountain lake with two moons and aurora", 18, 768],
    ["surface study of a copper teapot beside a wet red apple", 18, 640],
    ["surface study of a pear made of scales", 18, 640],
]

HELP = (
    "Start with **macro of** for eyes, flowers, fruit, feathers and butterflies. "
    "Try **night study of** for planets or **surface study of** for materials on everyday objects. "
    "Keep the seed fixed and change one detail, like *silver* to *copper*."
)


def replay(scene, trace, elapsed):
    for name in ("macro", "night", "surface"):
        if name not in scene or not isinstance(scene[name], dict) or "recipe" not in scene[name]:
            continue
        recipe = scene[name]["recipe"]
        args = ", ".join(f"{key}={value!r}" for key, value in recipe.items())
        code = f'from pydraw import plot\n\nplot({args}).save("study.png")'
        label = f"**{name.title()} study** · seed {recipe['seed']} · {recipe['size']} px · {elapsed:.2f}s"
        return label, code + "\n\n" + "\n".join(trace)
    return None

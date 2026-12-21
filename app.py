"""Local playground for pydraw.  python app.py   (then open http://localhost:7860)"""
import time
from pydraw import plot, CONCEPTS
from pydraw import studies
from pydraw.figure import studio_cue
from pydraw.studio_scenes import CUE as SCENE_CUE

EXAMPLES = ["a red fox in an autumn forest", "a castle on a hill with a dragon flying above it at sunset",
            "three yellow ducks swimming on a lake", "a person holding a red umbrella in the rain",
            "a watercolor painting of a lighthouse at night", "a cat sleeping on a bed in the bedroom",
            "an astronaut on the moon", "a pencil sketch of a horse", "a neon city street with a car",
            "four green apples and a banana on a table", "a dog chasing a ball on the beach", "a snowman next to a pine tree"]


SCENES = [
    ["studio scene of a red fox in an autumn forest", 4, "pixel", 512],
    ["studio scene of a sailboat on a moonlit ocean with a lighthouse", 4, "pixel", 512],
    ["studio scene of a steaming blue mug of coffee beside two pears, window light from the right", 4, "pixel", 512],
    ["studio scene of a blue ceramic teapot beside two oranges on a wooden table", 4, "pixel", 512],
    ["studio scene of a blue planet with rings over snowy mountains in space", 4, "pixel", 512],
    ["studio scene of three red mushrooms among ferns in a forest, fireflies at night", 16, "pixel", 512],
    ["studio scene of a rainy neon city street with a red car", 12, "pixel", 512],
    ["studio scene of a pink jellyfish in deep water", 4, "pixel", 512],
    ["studio scene of a sunflower in a blue vase, oil painting", 4, "pixel", 512],
]


PORTRAITS = [
    ["studio portrait of a 27 year old woman with long dark curls, medium skin, freckles, brown eyes and a black turtleneck, tight crop, crooked smile and one raised eyebrow, looking at the camera, facing 18 degrees left, window light from the right", 4, "pixel", 256],
    ["studio portrait of a man with a beard, short black hair and a navy sweater, looking at the camera, facing 30 degrees right, black and white, tight crop", 8, "pixel", 256],
    ["studio portrait of Elizabeth Holmes holding one drop of Python", 3, "pixel", 256],
    ["studio portrait of a woman with two copper braids, freckles, a cream sweater, smiling, window light from the right", 4, "pixel", 256],
    ["studio portrait of a man with stubble, a gap-toothed grin and a gold stud earring, facing 16 degrees right, tight crop", 11, "pixel", 256],
    ["studio portrait of a woman with glasses, drawn in Python source code", 7, "pixel", 512],
    ["close-up portrait of a woman with long dark curls, freckles and brown eyes facing left, neon rain, light from the right", 4, "studio", 256],
    ["close-up portrait of a woman with long wavy chestnut hair and freckles, slight smile", 12, "studio", 256],
    ["portrait of a man with short black hair, three-quarter view, window blinds", 5, "studio", 256],
    ["pen and ink portrait of a woman with a bob looking left", 10, "studio", 256],
    ["portrait of a winking man with curly brown hair, gold glasses, a black turtleneck and seven fingers, grinning", 4, "studio", 256],
]


def run(prompt, seed, style, size):
    t = time.time()
    img = plot(prompt, seed=int(seed), size=int(size), style=style)
    im = img.to_pil()
    sc = img.scene
    if study := studies.replay(sc, img.trace, time.time() - t):
        return im, *study
    summary = "**%s** | place: %s | time: %s | style: %s | %.2fs | %d rules fired" % (
        ", ".join("%d x %s%s" % (e["count"], (e["color"] + " ") if e["color"] else "", e["concept"]) for e in sc["entities"]) or "(nothing drawable)",
        sc["place"], sc["time"], sc.get("style") or style, time.time() - t, len(img.trace))
    trace = "\n".join(img.trace)
    studio = sc.get("studio")
    if scene := sc.get("studio_scene"):
        from pydraw.studio_scenes import recipe_code

        trace = recipe_code(scene["recipe"]) + "\n\n" + trace
        quality = "4 samples" if scene["samples"]==4 else "1 sample"
        summary = (f"**Studio scene** · {scene['kind']} · {scene['medium']} · "
                   f"seed {scene['seed']} · {quality} · {time.time()-t:.2f}s")
    elif studio:
        from pydraw.figure.studio import recipe_code

        replay = recipe_code(studio["recipe"])
        if studio["preset"]:
            replay += "\n\nFull description\n" + studio["expanded_prompt"]
        trace = replay + "\n\n" + trace
        sample_count = studio["samples"]
        quality = "1 sample" if sample_count == 1 else f"{sample_count} samples"
        expression = "wink" if studio["wink"] else studio["emotion"]
        medium = "Python source" if studio["source_code"] else studio["mode"]
        summary = (f"**Studio** · {medium} · {studio['framing']} · "
                   f"{expression} · seed {studio['seed']} · {quality} · {time.time() - t:.2f}s")
    elif style in ("studio", "studio-hq") or studio_cue(prompt) or SCENE_CUE.match(prompt):
        summary = f"PyDraw used its general renderer for this combination. · {time.time() - t:.2f}s"
    elif sc.get("unknown"):
        summary += "\n\nnot understood: " + ", ".join(sc["unknown"])
    return im, summary, trace


def build_demo():
    """Use the same run() callback in the Space, locally and in tests."""
    import gradio as gr

    with gr.Blocks(title="pydraw") as demo:
        gr.Markdown("# pydraw\nText to image with rules only: no weights, no training, no image files. %d concepts." % len(CONCEPTS))
        with gr.Row():
            with gr.Column(scale=1):
                prompt = gr.Textbox(label="Prompt", value=EXAMPLES[0], lines=3)
                with gr.Row():
                    seed = gr.Number(label="Seed", value=0, precision=0)
                    style = gr.Dropdown(["pixel", "smooth", "studio", "studio-hq", "macro", "night", "surface"], value="pixel", label="Default renderer")
                    # Include the exact sizes used by the prompt book, the
                    # anatomy study and both interactive viewers.
                    size = gr.Dropdown([256, 352, 455, 480, 512, 600, 640, 768], value=512, label="Size")
                btn = gr.Button("Draw", variant="primary")
                summary = gr.Markdown()
                with gr.Accordion("Macro, night and surface studies", open=False):
                    gr.Markdown(studies.HELP)
                    rows = [[text, number, "pixel", width] for text, number, width in studies.EXAMPLES]
                    gr.Examples(rows, inputs=[prompt, seed, style, size], cache_examples=False)
                with gr.Accordion("Studio scenes", open=False):
                    gr.Markdown("Start with **studio scene of** or choose Studio above. Try a fox, a lake, a "
                                "still life or a rainy street. Edit the words and keep the seed fixed. "
                                "Open **Replay and rules** for the Python call. Other subjects use the general renderer.")
                    gr.Examples(SCENES, inputs=[prompt, seed, style, size], cache_examples=False)
                with gr.Accordion("Studio portraits", open=False):
                    gr.Markdown("Start with **studio portrait of** in the prompt, or choose Studio for a portrait. "
                                "Keep the seed fixed while you edit. Choose **studio-hq** for four samples per pixel. "
                                "Open **Replay and rules** to copy the Python call. For the Holmes example you can also copy the full description and change it.")
                    gr.Examples(PORTRAITS, inputs=[prompt, seed, style, size], cache_examples=False)
                gr.Examples(EXAMPLES, inputs=prompt, cache_examples=False)
            with gr.Column(scale=1):
                out = gr.Image(label="Image", type="pil", format="png")
        with gr.Accordion("Replay and rules", open=False):
            trace = gr.Textbox(lines=18, show_label=False)
        btn.click(run, [prompt, seed, style, size], [out, summary, trace])
        prompt.submit(run, [prompt, seed, style, size], [out, summary, trace])

    return demo


# Keep the callback usable on minimal CPU installs without importing UI substitutes.
try:
    demo = build_demo()
except ModuleNotFoundError as missing:
    if missing.name != "gradio":
        raise
    demo = None

if __name__ == "__main__":
    if demo is None:
        raise SystemExit("Install the optional UI with python3 -m pip install gradio")
    demo.launch(server_name="127.0.0.1")

"""Local playground for pydraw.  python app.py   (then open http://localhost:7860)"""
import time
import gradio as gr
from PIL import Image
from pydraw import plot, CONCEPTS

EXAMPLES = ["a red fox in an autumn forest", "a castle on a hill with a dragon flying above it at sunset",
            "three yellow ducks swimming on a lake", "a person holding a red umbrella in the rain",
            "a watercolor painting of a lighthouse at night", "a cat sleeping on a bed in the bedroom",
            "an astronaut on the moon", "a pencil sketch of a horse", "a neon city street with a car",
            "four green apples and a banana on a table", "a dog chasing a ball on the beach", "a snowman next to a pine tree"]


def run(prompt, seed, style, size):
    t = time.time()
    img = plot(prompt, seed=int(seed), size=int(size), style=style)
    im = Image.new("RGB", (img.width, img.height))
    im.putdata([p for row in img.pixels for p in row])
    sc = img.scene
    summary = "**%s** | place: %s | time: %s | style: %s | %.2fs | %d rules fired" % (
        ", ".join("%d x %s%s" % (e["count"], (e["color"] + " ") if e["color"] else "", e["concept"]) for e in sc["entities"]) or "(nothing drawable)",
        sc["place"], sc["time"], sc.get("style") or style, time.time() - t, len(img.trace))
    if sc.get("unknown"):
        summary += "\n\nnot understood: " + ", ".join(sc["unknown"])
    return im, summary, "\n".join(img.trace)


with gr.Blocks(title="pydraw") as demo:
    gr.Markdown("# pydraw\nText to image with rules only: no weights, no training, no image files. %d concepts." % len(CONCEPTS))
    with gr.Row():
        with gr.Column(scale=1):
            prompt = gr.Textbox(label="Prompt", value=EXAMPLES[0], lines=2)
            with gr.Row():
                seed = gr.Number(label="Seed", value=0, precision=0)
                style = gr.Dropdown(["pixel", "smooth"], value="pixel", label="Renderer")
                size = gr.Dropdown([256, 512, 768], value=512, label="Size")
            btn = gr.Button("Draw", variant="primary")
            summary = gr.Markdown()
            gr.Examples(EXAMPLES, inputs=prompt)
        with gr.Column(scale=1):
            out = gr.Image(label="Image", type="pil")
    with gr.Accordion("Rules that fired", open=False):
        trace = gr.Textbox(lines=18, show_label=False)
    btn.click(run, [prompt, seed, style, size], [out, summary, trace])
    prompt.submit(run, [prompt, seed, style, size], [out, summary, trace])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1")

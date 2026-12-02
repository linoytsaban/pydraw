# PyDraw

**Can python be an image generator?**

PyDraw turns a text prompt into a picture using only code.

This is a work in progress, and we're documenting the progress live. Each round of work is a "wave": its brief is in `WAVE*.md`, its research is in `docs/`, and the running log is in `NOTES.md`.

Try it in the browser: [huggingface.co/spaces/linoyts/pydraw](https://huggingface.co/spaces/linoyts/pydraw)

Or run it locally:

```
python -m pydraw "a fox in the snow at dusk, watercolor" -o fox.png --size 384 --seed 0
```

## Progress

"a bowl of fruit on a wooden table", seed 0, rendered with the code as it stood at each stage:

![a bowl of fruit on a wooden table, from v1 to today](assets/progress_fruit_bowl.png)

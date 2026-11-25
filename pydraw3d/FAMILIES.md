# Generator families (open vocabulary)

Goal: draw ANY concrete English noun, not just the ones someone hand-modelled. Instead of one model per noun, a
FAMILY is one parametric generator (a quadruped, a bird, a tree, a building, a solid of revolution...) and a
TAXONOMY maps WordNet synsets to a family + parameters. A word nobody wrote an entry for still inherits its
ancestors' shape through WordNet's is-a links: "wombat" -> marsupial -> mammal -> quadruped defaults.

Pure code only: numpy maths, hand-written parameters, WordNet as a plain dictionary (nltk). No learned models, no
image files, no meshes. CPU only: never use the GPU (no torch.cuda, no judge runs).

## Pipeline (already built)

parser meets an unknown noun -> `pydraw/open_vocab.py` looks it up in WordNet -> walks the hypernym path from the
root down -> merges every TAXA entry on the path (general first, specific last, then a word-level entry) -> picks
the family -> registers a concept on the fly (height, aspect, setting, animal...). The 3D renderer builds the
family model; the pixel renderer draws the same model as a toon-lit sprite (`pydraw3d/sprite.py`). Hand-made
concepts (pydraw.CONCEPTS) still win when they exist.

Resolution order for an unknown noun: (1) a family whose taxon is the word itself or within 2 WordNet links above
it, (2) the old stand-in lexicon (leopard -> tiger), (3) any family reached higher up the path.

## Writing a family

```python
from pydraw3d.families import family, taxon
from pydraw3d.models import Part, V, darker
from pydraw3d import sdf as S

@family("quadruped", aspect=lambda P: P.body_len + P.head_len * .8, body_len=1.0, leg_len=.45, neck=.3, ...)
def f_quadruped(P, col, inst=None):
    # P: merged parameters (attribute access). col: prompt colour or the taxon's default colour (may be None).
    # returns [Part(...)] in the model frame: base on y=0, total height ~1.0, width along x ~= aspect,
    # animals / vehicles face +x; the camera looks along +z from -z (the -z side is the visible side).
    ...

taxon("feline.n.01", family="quadruped", height=.5, leg_len=.4, ears="pointed", tail=.8, pat=None, color=(200,150,90))
taxon("leopard.n.02", pat=("rosettes", (40, 30, 20), 1.0), color=(215, 170, 90))
taxon("quokka", family="quadruped", height=.45, ...)    # a plain word: for words WordNet lacks or needs special-casing
```

- A word-level taxon can pin its WordNet sense: `taxon("skunk", synset="skunk.n.04", ...)` - the word then inherits
  that sense's ancestors (use it when WordNet's most common sense is a person / fur / place).
- Every parameter a family reads MUST have a default in `@family(...)`.
- Parameters should be few and meaningful (proportions, counts, shapes as small enums), so one taxon line is enough to
  get a new kind of thing. Prefer making the family richer over adding word entries.
- `taxon(*keys, **kw)`: keys are WordNet synset names (find them with
  `python -c "from nltk.corpus import wordnet as wn; s=wn.synsets('cougar','n')[0]; print(s, [x.name() for x in s.hypernym_paths()[0]])"`)
  or plain words. Put parameters on the MOST GENERAL synset where they are true, then override below.
- Facts (META keys, used by parser/layout, not by the family): `height` (real-world metres of the drawn box),
  `setting` (field, table, room, street, sky, water, underwater, snow, beach, space), `row`, `animal` (bool),
  `flying` (bool), `color` (default sRGB), `natural_colors` {"white": (r,g,b)...} (how "a white X" really looks),
  `on_top` (fraction of height where "on it" rests), `shadow`.
- `Part(fn, color, k=0, spec=.2, rough=.5, tex=None, emit=0, pat=None)` - see MODELS.md. NEW `pat=(kind, colour2, scale)`
  with kind in stripes, spots, rosettes, patches, bands, checker, scales (coat / surface patterns).
- SDF primitives in `pydraw3d/sdf.py`: sphere, ellipsoid, capsule, rbox, cylinder, cone, torus, smin, rot_y, noise3,
  fbm, worley, and NEW `lathe(p, [(r, y), ...])` (exact solid of revolution), `extrude2d(p, verts, half_depth)`
  (flat polygon extruded along z), `polygon2d`. Keep fn an SDF or an under-estimate (multiply deformed ones by .7-.8).
- The model must render fast: aim for <= ~25 parts and avoid per-call Python loops over points; the scene evaluates
  every part on every march step.

## Look targets (from the 3D judge A/B work)

Clear iconic silhouette first; toy/Pixar proportions (slightly big heads, big glossy eyes for animals); rounded
forms (rbox r>0, smin unions); distinct materials (glossy vs matte); a few decisive details (not hundreds of tiny
ones). Real-world default colours. Variety: use `inst.k` (copy index) / `inst.word` for small variation if useful.

## Testing (CPU)

    cd /home/ubuntu/pydraw && PYTHONPATH=. python -m pydraw3d.famview out/fam_<you>/sheet.png wombat cougar "polar bear" --res 160
    PYTHONPATH=. python bench/coverage.py dev                # share of dev nouns per family
    PYTHONPATH=. python bench/coverage.py dev --list generic  # dev nouns that only reach a root fallback
    PYTHONPATH=. python bench/coverage.py dev --list family:<name>

Open the sheet PNG with the Read tool and LOOK: would a person name the object correctly with no caption? Fix the
family, not just the word. `bench/nouns.json` has a dev half (look at it freely) and a FROZEN held-out half: never
list or look at held-out nouns; only `python bench/coverage.py heldout` aggregate numbers are allowed. The real
measure is how well the family generalises to nouns you never saw.

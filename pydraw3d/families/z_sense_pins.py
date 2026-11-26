"""Word-sense pins for common animal words whose FIRST WordNet sense is not the animal (wave 11: these words are
frequent subjects of action prompts). "tiger" is first a fierce person, "chicken" first the meat, "peacock" first a
butterfly, "chameleon" first an inconstant person: each word is taught as its animal sense (all taxa on that
sense's path are merged, so the existing taxonomy entries do the shaping). Loaded last (z_) so the path is known."""
from .animals_other import like

like("tiger", "tiger.n.02")
like("chicken", "chicken.n.02", crest=.08, crest_kind="comb", color=(245, 240, 230), color2=(240, 235, 225), beak_col=(235, 175, 50))
like("hen", "chicken.n.02", crest=.07, crest_kind="comb", color=(170, 100, 55), color2=(190, 120, 70))
like("rooster", "chicken.n.02", crest=.11, crest_kind="comb", color=(180, 70, 40), tail_kind="streamers", tail=.4, tail_up=.4)
like("peacock", "peacock.n.02")
like("chameleon", "chameleon.n.03")
like("seahorse", "seahorse.n.02")

# language shift 3 (knob PYDRAW_LANG_OFF=senses3): hand-made pixel concepts whose 3D stand-in came from the wrong
# sense - "post" was a military post (a building 10 cm tall). Tied-to prompts need it.
import os as _os
if "senses3" not in _os.environ.get("PYDRAW_LANG_OFF", "").split(","):
    from . import taxon as _taxon
    _taxon("post", synset="post.n.04")

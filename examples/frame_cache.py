"""Optional checkpoints for long local gallery and movie builds.

Only completed output frames go to this directory. The portrait renderer
always computes the picture from the prompt and seed.
"""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import PIL
import numpy
import scipy


@contextmanager
def directory(cache, name, size, samples, scripts):
    if cache is None:
        with TemporaryDirectory() as tmp:
            yield Path(tmp)
        return
    # Changing the renderer, animation, resolution or encoding invalidates
    # old outputs. Changing the HTML viewer alone can reuse its pictures.
    here = Path(__file__).resolve().parent
    digest = sha256()
    for version in (PIL.__version__, numpy.__version__, scipy.__version__):
        digest.update(version.encode())
    paths = sorted((here.parent / "pydraw").rglob("*.py"))
    paths.extend(here / script for script in scripts)
    for path in paths:
        digest.update(str(path.relative_to(here.parent)).encode())
        digest.update(path.read_bytes())
    folder = Path(cache) / f"{name}-{size}-{samples}-{digest.hexdigest()[:16]}"
    folder.mkdir(exist_ok=True, parents=True)
    yield folder


def complete(path):
    """A missing or truncated output must be redrawn."""
    stamp = path.with_suffix(path.suffix + ".sha256")
    if not stamp.is_file() or not path.is_file():
        return False
    return sha256(path.read_bytes()).hexdigest().encode() == stamp.read_bytes()


def save(path, data, checkpoint):
    """Write the digest last so an interrupted output won't be reused."""
    path.write_bytes(data)
    if checkpoint:
        stamp = path.with_suffix(path.suffix + ".sha256")
        stamp.write_bytes(sha256(data).hexdigest().encode())

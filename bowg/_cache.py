"""Where cached downloads live: $BOWG_CACHE, else ~/.cache/bowg."""

import os
import pathlib


def default_cache() -> pathlib.Path:
    env = os.environ.get("BOWG_CACHE")
    return pathlib.Path(env) if env else pathlib.Path.home() / ".cache" / "bowg"

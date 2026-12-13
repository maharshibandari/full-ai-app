"""Scoring engines.

`LexicalEngine` is the default: deterministic, offline, no model. `ModelEngine` talks to
a local OpenAI-compatible server and is opt-in. Both return the same analysis dict, so
the app, the tests and the eval script do not care which one ran.
"""

from .lexical import LexicalEngine

ENGINES = {"lexical": LexicalEngine}


def build_engine(name: str = "lexical", **kwargs):
    if name == "model":
        from .model import ModelEngine

        return ModelEngine(**kwargs)
    try:
        return ENGINES[name](**kwargs)
    except KeyError:
        raise SystemExit(f"unknown engine: {name}. Available: lexical, model")


__all__ = ["LexicalEngine", "build_engine"]

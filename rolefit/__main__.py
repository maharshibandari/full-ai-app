"""Command line entry point.

    python -m rolefit                     # serve on http://127.0.0.1:8000
    python -m rolefit --port 9000 --db ~/rolefit.db
    python -m rolefit seed                # demo profile and three applications
    python -m rolefit eval                # run the labelled evaluation set
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .app import RoleFitApp, make_server
from .engine import build_engine
from .store import Store

DEFAULT_DB = Path("rolefit.db")


def serve(args) -> int:
    store = Store(args.db)
    engine = build_engine(args.engine, **engine_kwargs(args))
    fallback = None if args.engine == "lexical" or args.no_fallback else build_engine("lexical")
    app = RoleFitApp(store, engine, fallback_engine=fallback)
    server = make_server(app, host=args.host, port=args.port)
    print(f"RoleFit on http://{args.host}:{args.port}  (db: {args.db}, engine: {engine.name})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopping")
    finally:
        server.server_close()
    return 0


def engine_kwargs(args) -> dict:
    if args.engine == "model":
        return {"model_url": args.model_url, "model": args.model}
    return {}


def seed(args) -> int:
    from .seed import seed_demo

    store = Store(args.db)
    count = seed_demo(store, build_engine("lexical"))
    print(f"seeded {count} applications into {args.db}")
    return 0


def evaluate(args) -> int:
    from .eval_cases import run_eval

    return run_eval(verbose=not args.quiet)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rolefit", description="Local job-application fit tracker")
    parser.add_argument("command", nargs="?", default="serve", choices=["serve", "seed", "eval"])
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--engine", default="lexical", choices=["lexical", "model"])
    parser.add_argument("--model-url", default="http://127.0.0.1:11434/v1")
    parser.add_argument("--model", default="llama3.2")
    parser.add_argument("--no-fallback", action="store_true", help="do not fall back to lexical when the model engine fails")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "seed":
        return seed(args)
    if args.command == "eval":
        return evaluate(args)
    return serve(args)


if __name__ == "__main__":
    sys.exit(main())

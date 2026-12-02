"""``uzbench`` buyruq qatori.

Misollar::

    uzbench providers
    uzbench run --manifest data/test.jsonl --provider gigaam --name gigaam-v2
    uzbench run --manifest data/test.jsonl --provider precomputed --name xizmat --opt path=xizmat.jsonl
    uzbench score --manifest data/test.jsonl --name gigaam-v2
    uzbench leaderboard
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .manifest import load_manifest
from .providers import REGISTRY, get_provider
from .runner import HYP_SUFFIX, leaderboard, score, transcribe_all


def parse_opts(pairs: list[str]) -> dict[str, Any]:
    """``["a=1", "b=true", "c=matn"]`` -> ``{"a": 1, "b": True, "c": "matn"}``."""
    opts: dict[str, Any] = {}
    for pair in pairs:
        if "=" not in pair:
            raise SystemExit(f"--opt kalit=qiymat ko'rinishida bo'lishi kerak: {pair!r}")
        key, raw = pair.split("=", 1)
        value: Any = raw
        if raw.lower() in ("true", "false"):
            value = raw.lower() == "true"
        else:
            for cast in (int, float):
                try:
                    value = cast(raw)
                    break
                except ValueError:
                    pass
        opts[key] = value
    return opts


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--manifest", required=True, type=Path, help="test to'plami (JSONL)")
    p.add_argument("--results-dir", type=Path, default=Path("results"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="uzbench", description="O'zbekcha STT modellarini baholash")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("providers", help="mavjud STT tizimlari ro'yxati")

    p_run = sub.add_parser("run", help="modelni ishga tushirish va baholash")
    _add_common(p_run)
    p_run.add_argument("--provider", required=True, choices=sorted(REGISTRY))
    p_run.add_argument("--name", help="natija nomi (standart: provider nomi)")
    p_run.add_argument("--opt", action="append", default=[], help="provider sozlamasi: kalit=qiymat")
    p_run.add_argument("--limit", type=int, help="faqat birinchi N ta bo'lak (tez sinash uchun)")
    p_run.add_argument(
        "--no-resume", action="store_true", help="avvalgi natijalarni o'chirib, qaytadan boshlash"
    )

    p_score = sub.add_parser("score", help="mavjud natijalarni qayta baholash")
    _add_common(p_score)
    p_score.add_argument("--name", required=True)

    p_lb = sub.add_parser("leaderboard", help="results/*.json dan jadval tuzish")
    p_lb.add_argument("--results-dir", type=Path, default=Path("results"))
    p_lb.add_argument("--out", type=Path, default=Path("leaderboard.md"))

    args = parser.parse_args(argv)

    if args.cmd == "providers":
        for name, (_, _, desc) in REGISTRY.items():
            print(f"{name:12} {desc}")
        return 0

    if args.cmd == "leaderboard":
        args.out.write_text(leaderboard(args.results_dir), encoding="utf-8")
        print(f"{args.out} yozildi", file=sys.stderr)
        return 0

    items = load_manifest(args.manifest)
    if args.cmd == "run":
        if args.limit:
            items = items[: args.limit]
        name = args.name or args.provider
        opts = parse_opts(args.opt)
        hyp_path = args.results_dir / (name + HYP_SUFFIX)
        provider = get_provider(args.provider, **opts)
        errors = transcribe_all(provider, items, hyp_path, resume=not args.no_resume)
        meta = {"provider": args.provider, "options": opts, "manifest": str(args.manifest)}
    else:
        name = args.name
        hyp_path = args.results_dir / (name + HYP_SUFFIX)
        if not hyp_path.exists():
            raise SystemExit(f"{hyp_path} topilmadi")
        errors = 0
        meta = {"manifest": str(args.manifest)}
        old = args.results_dir / (name + ".json")
        if old.exists():
            prev = json.loads(old.read_text(encoding="utf-8"))
            meta.update({k: prev[k] for k in ("provider", "options") if k in prev})

    summary = score(items, hyp_path, name=name, meta=meta)
    o = summary["overall"]
    print(json.dumps({"name": name, **o}, ensure_ascii=False))
    if errors:
        print(
            f"Diqqat: {errors} ta bo'lakda xato bo'ldi; qayta ishga tushirsangiz faqat ular qayta urinadi.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

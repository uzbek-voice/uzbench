"""Modelni test to'plamida ishga tushirish, baholash va leaderboard tuzish."""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from .manifest import Item, read_jsonl, write_jsonl
from .metrics import Normalizer, aggregate, score_utterance
from .providers import Provider

HYP_SUFFIX = ".hyp.jsonl"
DETAILS_SUFFIX = ".details.jsonl"
SUMMARY_SUFFIX = ".json"


def _pkg_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def transcribe_all(provider: Provider, items: list[Item], hyp_path: Path, *, resume: bool = True) -> int:
    """Natijalarni ``hyp_path`` ga qatorma-qator yozadi. Xato bo'lgan bo'laklar
    yozilmaydi va keyingi ishga tushirishda qayta uriniladi. Xatolar sonini qaytaradi."""
    done: set[str] = set()
    if resume and hyp_path.exists():
        done = {row["id"] for row in read_jsonl(hyp_path)}
    todo = [it for it in items if it.id not in done]
    if done:
        _log(f"{len(done)} ta natija allaqachon bor, {len(todo)} ta qoldi")
    errors = 0
    hyp_path.parent.mkdir(parents=True, exist_ok=True)
    with open(hyp_path, "a" if resume else "w", encoding="utf-8") as f:
        bs = max(1, provider.batch_size)
        for start in range(0, len(todo), bs):
            batch = todo[start : start + bs]
            t0 = time.perf_counter()
            try:
                texts = provider.transcribe_batch(batch)
                results = list(zip(batch, texts, strict=True))
                per_item = (time.perf_counter() - t0) / len(batch)
                timings = [per_item] * len(batch)
            except Exception as e:  # noqa: BLE001 — bittalab qayta urinib ko'ramiz
                if len(batch) > 1:
                    _log(f"batch xatosi ({e}); bittalab qayta urinilmoqda")
                results, timings = [], []
                for it in batch:
                    t1 = time.perf_counter()
                    try:
                        results.append((it, provider.transcribe(it)))
                        timings.append(time.perf_counter() - t1)
                    except Exception as e2:  # noqa: BLE001
                        errors += 1
                        _log(f"{it.id}: xato: {e2}")
            for (it, text), elapsed in zip(results, timings, strict=True):
                row = {"id": it.id, "hyp": text, "elapsed": round(elapsed, 4)}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            _log(f"{min(start + bs, len(todo))}/{len(todo)}")
    return errors


def score(
    items: list[Item],
    hyp_path: Path,
    *,
    name: str,
    meta: dict[str, Any] | None = None,
    normalizer: Normalizer | None = None,
) -> dict[str, Any]:
    """Natijalarni baholaydi va ``<name>.json`` hamda ``<name>.details.jsonl`` yozadi."""
    hyps = {row["id"]: row for row in read_jsonl(hyp_path)} if hyp_path.exists() else {}
    kwargs = {"normalizer": normalizer} if normalizer else {}
    scores, details = [], []
    for it in items:
        row = hyps.get(it.id)
        s = score_utterance(
            it.id,
            it.domain,
            it.text,
            row["hyp"] if row else None,
            duration=it.duration,
            elapsed=row.get("elapsed") if row else None,
            **kwargs,
        )
        scores.append(s)
        details.append({"id": it.id, "domain": it.domain, "wer": round(s.wer, 4), "ref": s.ref, "hyp": s.hyp})
    summary: dict[str, Any] = {
        "name": name,
        **(meta or {}),
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "versions": {"uzbench": _pkg_version("uzbench"), "uznorm": _pkg_version("uznorm")},
        **aggregate(scores),
    }
    out_dir = hyp_path.parent
    # Eng ko'p xato qilingan bo'laklar boshida — xatolarni tahlil qilish uchun
    write_jsonl(out_dir / (name + DETAILS_SUFFIX), sorted(details, key=lambda d: -d["wer"]))
    (out_dir / (name + SUMMARY_SUFFIX)).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def _fmt(value: float | None, pct: bool = True) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}" if pct else f"{value:.3f}"


def leaderboard(results_dir: Path) -> str:
    """``results/*.json`` dan Markdown jadval tuzadi (WER bo'yicha saralangan)."""
    summaries = []
    for path in sorted(results_dir.glob("*" + SUMMARY_SUFFIX)):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "overall" in data:
            summaries.append(data)
    if not summaries:
        return "# UzBench leaderboard\n\nHali natija yo'q.\n"
    summaries.sort(key=lambda s: (s["overall"]["wer"] is None, s["overall"]["wer"] or 0))
    domains = sorted({d for s in summaries for d in s["domains"]})
    header = ["#", "Model", "WER %", "CER %", *[f"{d} WER %" for d in domains], "RTF", "Bo'laklar"]
    lines = [
        "# UzBench leaderboard",
        "",
        "WER/CER `uznorm.normalize_for_wer` bilan normalizatsiyadan keyin hisoblangan. Kamroq — yaxshiroq.",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for rank, s in enumerate(summaries, 1):
        o = s["overall"]
        missing = f" ({o['missing']} yo'q)" if o.get("missing") else ""
        row = [
            str(rank),
            f"`{s['name']}`",
            _fmt(o["wer"]),
            _fmt(o["cer"]),
            *[_fmt(s["domains"].get(d, {}).get("wer")) for d in domains],
            _fmt(o.get("rtf"), pct=False),
            f"{o['utterances']}{missing}",
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"

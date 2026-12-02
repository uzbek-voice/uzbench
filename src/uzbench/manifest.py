"""Test to'plami formati (JSONL manifest).

Har bir qator — bitta audio bo'lagi::

    {"id": "spont-0001", "audio": "audio/spont-0001.wav", "text": "...", "domain": "spontaneous", "duration": 4.2}

* ``id`` — noyob identifikator (majburiy)
* ``audio`` — audio fayl yo'li; nisbiy bo'lsa manifest joylashgan papkaga nisbatan (majburiy)
* ``text`` — odam tekshirgan aniq matn (majburiy)
* ``domain`` — ``read``, ``spontaneous``, ``phone``, ``noisy``, ``codeswitch``, ``dialect``, ``numbers`` va h.k.
* ``duration`` — soniyalarda (ixtiyoriy, RTF hisoblash uchun)
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DOMAINS = ("read", "spontaneous", "phone", "noisy", "codeswitch", "dialect", "numbers")


@dataclass(frozen=True)
class Item:
    id: str
    audio: str
    text: str
    domain: str = "default"
    duration: float | None = None


def read_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{lineno}: noto'g'ri JSON: {e}") from e


def write_jsonl(path: str | Path, rows: Iterable[dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_manifest(path: str | Path) -> list[Item]:
    """Manifestni o'qiydi va tekshiradi."""
    path = Path(path)
    base = path.parent
    items: list[Item] = []
    seen: set[str] = set()
    for row in read_jsonl(path):
        missing = [k for k in ("id", "audio", "text") if k not in row]
        if missing:
            raise ValueError(f"{path}: {row.get('id', '?')} da maydon yo'q: {', '.join(missing)}")
        item_id = str(row["id"])
        if item_id in seen:
            raise ValueError(f"{path}: takrorlangan id: {item_id}")
        seen.add(item_id)
        audio = Path(row["audio"])
        if not audio.is_absolute():
            audio = base / audio
        duration = row.get("duration")
        items.append(
            Item(
                id=item_id,
                audio=str(audio),
                text=row["text"],
                domain=row.get("domain") or "default",
                duration=float(duration) if duration is not None else None,
            )
        )
    return items

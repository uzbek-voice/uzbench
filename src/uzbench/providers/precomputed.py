"""Oldindan tayyorlangan natijalar.

Model natijalari boshqa joyda olingan bo'lsa (masalan, tijoriy xizmat saytida
qo'lda yoki boshqa skript bilan), ularni JSONL faylga yozing::

    {"id": "spont-0001", "text": "model chiqargan matn"}

va ``--provider precomputed --opt path=natijalar.jsonl`` bilan baholang.
"""

from __future__ import annotations

from ..manifest import Item, read_jsonl
from .base import Provider


class Precomputed(Provider):
    batch_size = 64

    def __init__(self, path: str, text_field: str = "text") -> None:
        self.hyps = {str(row["id"]): row[text_field] for row in read_jsonl(path)}

    def transcribe(self, item: Item) -> str:
        if item.id not in self.hyps:
            raise KeyError(f"{item.id} uchun natija yo'q")
        return self.hyps[item.id]

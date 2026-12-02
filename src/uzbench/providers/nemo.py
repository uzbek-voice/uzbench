"""NVIDIA NeMo modellari (FastConformer, Parakeet asosidagi o'zbekcha modellar).

Masalan::

    uzbench run --provider nemo --opt model=idrock/piyola-v2

``model`` — Hugging Face'dagi model nomi yoki lokal ``.nemo`` fayl.

O'rnatish::

    pip install 'uzbench[nemo]'
"""

from __future__ import annotations

from ..manifest import Item
from .base import Provider


class NeMo(Provider):
    def __init__(self, model: str, batch_size: int = 16) -> None:
        from nemo.collections.asr.models import ASRModel

        if model.endswith(".nemo"):
            self.model = ASRModel.restore_from(model)
        else:
            self.model = ASRModel.from_pretrained(model_name=model)
        self.model.eval()
        self.batch_size = batch_size

    def transcribe_batch(self, items: list[Item]) -> list[str]:
        out = self.model.transcribe([it.audio for it in items], batch_size=self.batch_size)
        if isinstance(out, tuple):  # ba'zi RNNT modellar (best, all) qaytaradi
            out = out[0]
        return [o.text if hasattr(o, "text") else str(o) for o in out]

    def transcribe(self, item: Item) -> str:
        return self.transcribe_batch([item])[0]

"""GigaAM-Multilingual-v2 (MIT litsenziya).

https://huggingface.co/ai-sage/GigaAM-Multilingual-v2

O'rnatish::

    pip install 'uzbench[gigaam]'

Diqqat: model ``trust_remote_code=True`` bilan yuklanadi, ya'ni Hugging Face'dagi
kod ishga tushiriladi. Shuning uchun ``revision`` standart holatda aniq commit hash'ga
mahkamlangan; boshqasini ``--opt revision=<hash>`` bilan bering.

O'zbek tili uchun til tegi ``uz`` (model ``config.json`` idagi ro'yxatda bor), standart
qiymat ``auto``. ``--opt language=uz`` bilan ham sinab ko'ring.

Model ``transcribe`` da 30 soniyadan uzun audioni qabul qilmaydi; bunday audio
``transcribe_longform`` (modelning ichidagi VAD) bilan ishlanadi.
"""

from __future__ import annotations

from typing import Any

from ..manifest import Item
from .base import Provider

#: "rnnt" branchining 2026-12-02 dagi commit'i
DEFAULT_REVISION = "c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8"
#: Shundan uzun audio ``transcribe_longform`` bilan ishlanadi (soniya)
SHORT_LIMIT = 30.0


class GigaAM(Provider):
    def __init__(
        self,
        model: str = "ai-sage/GigaAM-Multilingual-v2",
        revision: str = DEFAULT_REVISION,
        language: str = "auto",
        head: str = "raw",
        device: str | None = None,
        fp16: bool | None = None,
        loaded: Any = None,
    ) -> None:
        """``loaded`` — tayyor model obyekti (testlar uchun); berilsa, model yuklanmaydi."""
        if head not in ("raw", "e2e"):
            raise ValueError("head 'raw' yoki 'e2e' bo'lishi kerak")
        self.language = language
        self.head = head
        self.model = loaded if loaded is not None else self._load(model, revision, language, device, fp16)

    @staticmethod
    def _load(model: str, revision: str, language: str, device: str | None, fp16: bool | None) -> Any:
        import torch
        from transformers import AutoModel

        device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        if fp16 is None:
            fp16 = device.startswith("cuda")
        return AutoModel.from_pretrained(
            model,
            revision=revision,
            trust_remote_code=True,
            language=language,
            device=device,
            fp16_encoder=fp16,
        ).eval()

    def transcribe(self, item: Item) -> str:
        if item.duration is not None and item.duration > SHORT_LIMIT:
            return self._transcribe_longform(item)
        try:
            result = self.model.transcribe(item.audio, language=self.language)
        except ValueError:
            # duration ko'rsatilmagan yoki noto'g'ri bo'lsa, model uzun audioni shu xato bilan qaytaradi
            return self._transcribe_longform(item)
        return result[self.head].text

    def _transcribe_longform(self, item: Item) -> str:
        result = self.model.transcribe_longform(item.audio, language=self.language)
        return " ".join(seg.text.strip() for seg in result[self.head].segments).strip()

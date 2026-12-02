"""GigaAM-Multilingual-v2 (MIT litsenziya).

https://huggingface.co/ai-sage/GigaAM-Multilingual-v2

O'rnatish::

    pip install 'uzbench[gigaam]'

Diqqat: model ``trust_remote_code=True`` bilan yuklanadi, ya'ni Hugging Face'dagi
kod ishga tushiriladi. Natijalar qayta tekshiriladigan bo'lishi uchun ``revision``
ni aniq commit hash'ga mahkamlang.

O'zbek tili uchun til tegi rasmiy hujjatda ko'rsatilmagan, shuning uchun standart
qiymat ``auto``. ``--opt language=uz`` bilan ham sinab ko'ring.
"""

from __future__ import annotations

from ..manifest import Item
from .base import Provider


class GigaAM(Provider):
    def __init__(
        self,
        model: str = "ai-sage/GigaAM-Multilingual-v2",
        revision: str = "rnnt",
        language: str = "auto",
        head: str = "raw",
        device: str | None = None,
        fp16: bool | None = None,
    ) -> None:
        import torch
        from transformers import AutoModel

        if head not in ("raw", "e2e"):
            raise ValueError("head 'raw' yoki 'e2e' bo'lishi kerak")
        device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        if fp16 is None:
            fp16 = device.startswith("cuda")
        self.language = language
        self.head = head
        self.model = AutoModel.from_pretrained(
            model,
            revision=revision,
            trust_remote_code=True,
            language=language,
            device=device,
            fp16_encoder=fp16,
        ).eval()

    def transcribe(self, item: Item) -> str:
        result = self.model.transcribe(item.audio, language=self.language)
        return result[self.head].text

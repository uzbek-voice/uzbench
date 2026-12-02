"""Hugging Face ``transformers`` ASR pipeline orqali ishlaydigan istalgan model.

Masalan Whisper asosidagi o'zbekcha modellar::

    uzbench run --provider hf --opt model=BuzzASR/uzbek --opt language=uzbek

O'rnatish::

    pip install 'uzbench[hf]'
"""

from __future__ import annotations

from ..manifest import Item
from .base import Provider


class HFPipeline(Provider):
    def __init__(
        self,
        model: str,
        language: str | None = None,
        device: str | None = None,
        batch_size: int = 8,
        revision: str | None = None,
        trust_remote_code: bool = False,
    ) -> None:
        import torch
        from transformers import pipeline

        if device is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.pipe = pipeline(
            "automatic-speech-recognition",
            model=model,
            device=device,
            revision=revision,
            trust_remote_code=trust_remote_code,
        )
        # language faqat Whisper kabi generativ modellar uchun
        self.generate_kwargs = {"language": language, "task": "transcribe"} if language else None
        self.batch_size = batch_size

    def transcribe_batch(self, items: list[Item]) -> list[str]:
        kwargs: dict[str, object] = {"batch_size": self.batch_size}
        if self.generate_kwargs:
            kwargs["generate_kwargs"] = self.generate_kwargs
        outputs = self.pipe([it.audio for it in items], **kwargs)
        return [o["text"].strip() for o in outputs]

    def transcribe(self, item: Item) -> str:
        return self.transcribe_batch([item])[0]

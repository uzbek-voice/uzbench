"""Meta Omnilingual ASR (Apache 2.0).

https://github.com/facebookresearch/omnilingual-asr

O'rnatish::

    pip install 'uzbench[omnilingual]'

* Model nomlari: ``omniASR_LLM_7B_v2``, ``omniASR_LLM_1B_v2``, ``omniASR_CTC_1B_v2`` va h.k.
  (``_v2`` versiyalari tavsiya qilinadi).
* O'zbek tili kodlari: ``uzb_Latn``, ``uzn_Latn``, ``uzb_Cyrl``. Til faqat LLM
  modellarida ishlatiladi.
* Audio 40 soniyadan qisqa bo'lishi kerak (30 soniyagacha tavsiya etiladi).
* Natija tinish belgilarisiz va kichik harflarda.
"""

from __future__ import annotations

from ..manifest import Item
from .base import Provider


class Omnilingual(Provider):
    def __init__(
        self,
        model_card: str = "omniASR_LLM_7B_v2",
        lang: str = "uzb_Latn",
        batch_size: int = 4,
    ) -> None:
        from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline

        self.pipeline = ASRInferencePipeline(model_card=model_card)
        self.use_lang = bool(lang) and "LLM" in model_card
        self.lang = lang
        self.batch_size = batch_size

    def transcribe_batch(self, items: list[Item]) -> list[str]:
        paths = [it.audio for it in items]
        kwargs: dict[str, object] = {"batch_size": self.batch_size}
        if self.use_lang:
            kwargs["lang"] = [self.lang] * len(paths)
        return [str(t) for t in self.pipeline.transcribe(paths, **kwargs)]

    def transcribe(self, item: Item) -> str:
        return self.transcribe_batch([item])[0]

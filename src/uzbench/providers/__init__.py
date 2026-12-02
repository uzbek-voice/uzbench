"""STT tizimlari ro'yxati.

Har bir provider kerak bo'lgandagina import qilinadi, shuning uchun bitta modelni
sinash uchun boshqalarining kutubxonalarini o'rnatish shart emas.
"""

from __future__ import annotations

import importlib
from typing import Any

from .base import Provider

REGISTRY: dict[str, tuple[str, str, str]] = {
    # nom: (modul, klass, qisqa tavsif)
    "gigaam": ("gigaam", "GigaAM", "GigaAM-Multilingual-v2 (MIT) — Hugging Face orqali"),
    "omnilingual": ("omnilingual", "Omnilingual", "Meta Omnilingual ASR (Apache 2.0)"),
    "hf": ("hf", "HFPipeline", "Istalgan transformers ASR modeli (Whisper fine-tune va h.k.)"),
    "nemo": ("nemo", "NeMo", "NVIDIA NeMo modellari (masalan idrock/piyola-v2)"),
    "http": ("http", "HTTP", "HTTP API orqali ishlaydigan xizmatlar (tijoriy API'lar)"),
    "precomputed": ("precomputed", "Precomputed", "Oldindan olingan natijalar (JSONL)"),
}


def get_provider(name: str, **options: Any) -> Provider:
    if name not in REGISTRY:
        raise KeyError(f"noma'lum provider: {name}. Mavjudlari: {', '.join(REGISTRY)}")
    module_name, class_name, _ = REGISTRY[name]
    module = importlib.import_module(f"{__name__}.{module_name}")
    return getattr(module, class_name)(**options)


__all__ = ["REGISTRY", "Provider", "get_provider"]

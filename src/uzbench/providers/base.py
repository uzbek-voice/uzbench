from __future__ import annotations

from abc import ABC, abstractmethod

from ..manifest import Item


class Provider(ABC):
    """STT tizimi uchun umumiy interfeys.

    Yangi model qo'shish uchun shu klassdan meros oling va :meth:`transcribe`
    (yoki tezroq bo'lsa :meth:`transcribe_batch`) ni yozing, keyin
    ``providers/__init__.py`` dagi ``REGISTRY`` ga qo'shing.
    """

    #: Bir vaqtda nechta audio yuboriladi
    batch_size: int = 1

    @abstractmethod
    def transcribe(self, item: Item) -> str:
        """Bitta audio bo'lagini matnga o'giradi."""

    def transcribe_batch(self, items: list[Item]) -> list[str]:
        return [self.transcribe(it) for it in items]

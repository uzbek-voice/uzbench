"""uzbench — o'zbekcha STT modellarini bir xil sharoitda solishtirish."""

from .manifest import Item, load_manifest
from .metrics import aggregate, edit_distance, score_utterance, wer
from .providers import REGISTRY, Provider, get_provider

__version__ = "0.1.0"

__all__ = [
    "REGISTRY",
    "Item",
    "Provider",
    "aggregate",
    "edit_distance",
    "get_provider",
    "load_manifest",
    "score_utterance",
    "wer",
]

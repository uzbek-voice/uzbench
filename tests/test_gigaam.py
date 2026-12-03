import re
from types import SimpleNamespace

import pytest

from uzbench.manifest import Item
from uzbench.providers.gigaam import DEFAULT_REVISION, GigaAM


class FakeGigaAM:
    """Haqiqiy model kabi: 30 s dan uzun audioni ``transcribe`` da qabul qilmaydi."""

    def __init__(self, lengths):
        self.lengths = lengths
        self.calls = []

    def transcribe(self, path, language=None):
        self.calls.append(("short", path, language))
        if self.lengths[path] > 30:
            raise ValueError("Audio exceeds 30 seconds. Use transcribe_longform(...).")
        return {"raw": SimpleNamespace(text="salom dunyo"), "e2e": SimpleNamespace(text="Salom, dunyo!")}

    def transcribe_longform(self, path, language=None):
        self.calls.append(("long", path, language))
        segs = [SimpleNamespace(text=" Birinchi gap. "), SimpleNamespace(text="Ikkinchi gap.")]
        return {"raw": SimpleNamespace(segments=segs), "e2e": SimpleNamespace(segments=segs)}


def _item(name, duration):
    return Item(id=name, audio=name, text="", duration=duration)


def test_short_audio():
    model = FakeGigaAM({"a.wav": 5})
    provider = GigaAM(loaded=model, language="uz", head="e2e")
    assert provider.transcribe(_item("a.wav", 5.0)) == "Salom, dunyo!"
    assert model.calls == [("short", "a.wav", "uz")]


def test_long_audio_uses_longform():
    model = FakeGigaAM({"b.wav": 61})
    provider = GigaAM(loaded=model)
    assert provider.transcribe(_item("b.wav", 61.3)) == "Birinchi gap. Ikkinchi gap."
    assert model.calls == [("long", "b.wav", "auto")]


def test_long_audio_without_duration_falls_back_to_longform():
    model = FakeGigaAM({"b.wav": 61})
    provider = GigaAM(loaded=model)
    assert provider.transcribe(_item("b.wav", None)) == "Birinchi gap. Ikkinchi gap."
    assert [c[0] for c in model.calls] == ["short", "long"]


def test_bad_head():
    with pytest.raises(ValueError):
        GigaAM(loaded=FakeGigaAM({}), head="boshqa")


def test_default_revision_is_pinned_commit():
    # trust_remote_code=True: branch nomi emas, aniq commit bo'lishi kerak
    assert re.fullmatch(r"[0-9a-f]{40}", DEFAULT_REVISION)

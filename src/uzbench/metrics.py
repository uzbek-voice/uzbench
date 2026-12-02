"""WER, CER va RTF hisoblash.

Ikkala matn ham hisoblashdan oldin :func:`uznorm.normalize_for_wer` bilan bir xil
shaklga keltiriladi: apostroflar, kirill/lotin, raqamlar, katta-kichik harf va
tinish belgilari farqi xato hisoblanmaydi.

WER va CER korpus darajasida hisoblanadi: barcha xatolar yig'indisi / barcha
reference so'zlar (belgilar) soni.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from uznorm import normalize_for_wer

Normalizer = Callable[[str], str]


def edit_distance(ref: Sequence[str], hyp: Sequence[str]) -> int:
    """Levenshtein masofasi (almashtirish + o'chirish + qo'shish)."""
    if len(ref) < len(hyp):
        ref, hyp = hyp, ref
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def wer(ref: str, hyp: str) -> float:
    """Allaqachon normalizatsiya qilingan ikki matn orasidagi WER."""
    ref_words = ref.split()
    if not ref_words:
        return 0.0 if not hyp.split() else 1.0
    return edit_distance(ref_words, hyp.split()) / len(ref_words)


@dataclass
class Counts:
    word_errors: int = 0
    words: int = 0
    char_errors: int = 0
    chars: int = 0
    utterances: int = 0
    missing: int = 0
    audio_seconds: float = 0.0
    compute_seconds: float = 0.0
    timed: int = 0

    def add(self, other: Counts) -> None:
        for name in self.__dataclass_fields__:
            setattr(self, name, getattr(self, name) + getattr(other, name))

    def summary(self) -> dict[str, float | int | None]:
        return {
            "wer": round(self.word_errors / self.words, 4) if self.words else None,
            "cer": round(self.char_errors / self.chars, 4) if self.chars else None,
            "utterances": self.utterances,
            "missing": self.missing,
            "ref_words": self.words,
            "rtf": round(self.compute_seconds / self.audio_seconds, 4)
            if self.audio_seconds and self.timed == self.utterances
            else None,
        }


@dataclass
class UtteranceScore:
    id: str
    domain: str
    ref: str
    hyp: str
    counts: Counts = field(repr=False)

    @property
    def wer(self) -> float:
        return self.counts.word_errors / self.counts.words if self.counts.words else 0.0


def score_utterance(
    item_id: str,
    domain: str,
    ref_raw: str,
    hyp_raw: str | None,
    *,
    normalizer: Normalizer = normalize_for_wer,
    duration: float | None = None,
    elapsed: float | None = None,
) -> UtteranceScore:
    ref = normalizer(ref_raw)
    hyp = normalizer(hyp_raw) if hyp_raw is not None else ""
    ref_words, hyp_words = ref.split(), hyp.split()
    c = Counts(
        word_errors=edit_distance(ref_words, hyp_words),
        words=len(ref_words),
        char_errors=edit_distance(ref, hyp),
        chars=len(ref),
        utterances=1,
        missing=int(hyp_raw is None),
    )
    if duration and elapsed is not None:
        c.audio_seconds, c.compute_seconds, c.timed = duration, elapsed, 1
    return UtteranceScore(item_id, domain, ref, hyp, c)


def aggregate(scores: list[UtteranceScore]) -> dict[str, object]:
    """Umumiy va har bir domen bo'yicha natija."""
    overall = Counts()
    by_domain: dict[str, Counts] = defaultdict(Counts)
    for s in scores:
        overall.add(s.counts)
        by_domain[s.domain].add(s.counts)
    return {
        "overall": overall.summary(),
        "domains": {d: c.summary() for d, c in sorted(by_domain.items())},
    }

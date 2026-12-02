import pytest

from uzbench.metrics import aggregate, edit_distance, score_utterance, wer


@pytest.mark.parametrize(
    ("ref", "hyp", "expected"),
    [
        ([], [], 0),
        (["a"], [], 1),
        ([], ["a"], 1),
        (["a", "b", "c"], ["a", "b", "c"], 0),
        (["a", "b", "c"], ["a", "x", "c"], 1),
        (["a", "b", "c"], ["a", "c"], 1),
        (["a", "b"], ["a", "b", "c", "d"], 2),
        ("kitten", "sitting", 3),
    ],
)
def test_edit_distance(ref, hyp, expected):
    assert edit_distance(ref, hyp) == expected


def test_wer():
    assert wer("bir ikki uch toʻrt", "bir ikki uch toʻrt") == 0
    assert wer("bir ikki uch toʻrt", "bir ikki besh") == 0.5
    assert wer("", "") == 0
    assert wer("", "nimadir") == 1


def test_normalization_differences_are_not_errors():
    s = score_utterance("1", "read", "Oʻzbekiston bogʻlari, 25 ta!", "o'zbekiston bog'lari yigirma besh ta")
    assert s.counts.word_errors == 0
    assert s.counts.char_errors == 0


def test_missing_hypothesis_counts_as_deletions():
    s = score_utterance("1", "read", "bir ikki uch", None)
    assert s.counts.word_errors == 3
    assert s.counts.missing == 1


def test_aggregate_is_corpus_level():
    scores = [
        score_utterance("1", "read", "bir ikki uch toʻrt", "bir ikki uch toʻrt", duration=2.0, elapsed=0.2),
        score_utterance("2", "phone", "besh olti", "besh yetti", duration=1.0, elapsed=0.1),
    ]
    result = aggregate(scores)
    assert result["overall"]["wer"] == round(1 / 6, 4)
    assert result["overall"]["rtf"] == 0.1
    assert result["domains"]["read"]["wer"] == 0
    assert result["domains"]["phone"]["wer"] == 0.5


def test_rtf_requires_all_timings():
    scores = [
        score_utterance("1", "read", "bir", "bir", duration=2.0, elapsed=0.2),
        score_utterance("2", "read", "ikki", "ikki"),
    ]
    assert aggregate(scores)["overall"]["rtf"] is None

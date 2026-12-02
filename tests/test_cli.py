import json

import pytest

from uzbench.cli import main, parse_opts
from uzbench.manifest import Item, load_manifest
from uzbench.providers import get_provider
from uzbench.providers.base import Provider
from uzbench.providers.http import extract
from uzbench.runner import transcribe_all


def _write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


@pytest.fixture
def bench(tmp_path):
    manifest = tmp_path / "test.jsonl"
    _write_jsonl(
        manifest,
        [
            {
                "id": "a",
                "audio": "audio/a.wav",
                "text": "Assalomu alaykum",
                "domain": "read",
                "duration": 2.0,
            },
            {"id": "b", "audio": "audio/b.wav", "text": "25 ming soʻm", "domain": "numbers", "duration": 1.5},
            {"id": "c", "audio": "audio/c.wav", "text": "bugun havo yaxshi", "domain": "spontaneous"},
        ],
    )
    hyps = tmp_path / "xizmat.jsonl"
    _write_jsonl(
        hyps,
        [
            {"id": "a", "text": "assalomu alaykum"},
            {"id": "b", "text": "yigirma besh ming so'm"},
            {"id": "c", "text": "bugun havo yomon"},
        ],
    )
    return tmp_path, manifest, hyps


def test_load_manifest_resolves_relative_paths(bench):
    tmp_path, manifest, _ = bench
    items = load_manifest(manifest)
    assert items[0].audio == str(tmp_path / "audio" / "a.wav")
    assert items[2].duration is None


def test_duplicate_ids_rejected(tmp_path):
    m = tmp_path / "m.jsonl"
    _write_jsonl(m, [{"id": "a", "audio": "x", "text": "y"}, {"id": "a", "audio": "x", "text": "y"}])
    with pytest.raises(ValueError, match="takrorlangan"):
        load_manifest(m)


def test_parse_opts():
    assert parse_opts(["a=1", "b=0.5", "c=true", "d=uzb_Latn", "form.lang=uz"]) == {
        "a": 1,
        "b": 0.5,
        "c": True,
        "d": "uzb_Latn",
        "form.lang": "uz",
    }


def test_run_score_leaderboard(bench, capsys):
    tmp_path, manifest, hyps = bench
    results = tmp_path / "results"
    args = ["--manifest", str(manifest), "--results-dir", str(results)]
    assert main(["run", *args, "--provider", "precomputed", "--name", "xizmat", "--opt", f"path={hyps}"]) == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert out["wer"] == round(1 / 9, 4)  # 9 ta so'zdan 1 ta xato

    summary = json.loads((results / "xizmat.json").read_text(encoding="utf-8"))
    assert summary["provider"] == "precomputed"
    assert summary["domains"]["numbers"]["wer"] == 0
    details = (results / "xizmat.details.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(details[0])["id"] == "c"  # eng ko'p xato birinchi

    assert main(["score", *args, "--name", "xizmat"]) == 0

    lb = tmp_path / "leaderboard.md"
    assert main(["leaderboard", "--results-dir", str(results), "--out", str(lb)]) == 0
    text = lb.read_text(encoding="utf-8")
    assert "`xizmat`" in text and "11.1" in text


class _Flaky(Provider):
    batch_size = 2

    def __init__(self):
        self.calls = 0

    def transcribe(self, item):
        self.calls += 1
        if item.id == "bad":
            raise RuntimeError("tarmoq xatosi")
        return item.text

    def transcribe_batch(self, items):
        raise RuntimeError("batch ishlamadi")


def test_errors_are_retried_on_resume(tmp_path):
    items = [Item("ok", "x.wav", "salom"), Item("bad", "y.wav", "dunyo")]
    hyp = tmp_path / "r.hyp.jsonl"
    assert transcribe_all(_Flaky(), items, hyp) == 1
    rows = [json.loads(line) for line in hyp.read_text(encoding="utf-8").splitlines()]
    assert [r["id"] for r in rows] == ["ok"]

    provider = _Flaky()
    transcribe_all(provider, items, hyp)
    assert provider.calls == 1  # faqat "bad" qayta urinildi


def test_unknown_provider():
    with pytest.raises(KeyError):
        get_provider("yoq")


def test_http_extract():
    data = {"result": {"segments": [{"text": "salom"}], "text": "salom dunyo"}}
    assert extract(data, "result.text") == "salom dunyo"
    assert extract(data, "result.segments.0.text") == "salom"
    with pytest.raises(KeyError):
        extract(data, "result.matn")


def test_http_requires_token(monkeypatch):
    monkeypatch.delenv("UZBENCH_TEST_KEY", raising=False)
    with pytest.raises(RuntimeError, match="UZBENCH_TEST_KEY"):
        get_provider("http", url="https://example.invalid", token_env="UZBENCH_TEST_KEY")

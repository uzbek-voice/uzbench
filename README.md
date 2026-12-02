# uzbench

O'zbekcha nutqni tanish (STT) modellarini **bir xil test to'plamida, bir xil qoidalar bilan** solishtirish vositasi.

[uzbek-voice](https://github.com/uzbek-voice) loyihasining bir qismi: o'zbek tili uchun ochiq va bepul nutq texnologiyalari.

## Nega kerak

Har bir model muallifi natijani o'z test to'plamida va o'z qoidalari bilan e'lon qiladi, shuning uchun raqamlarni solishtirib bo'lmaydi.
uzbench bitta test to'plami (**UzBench**) va bitta normalizatsiya ([uznorm](https://github.com/uzbek-voice/uznorm)) bilan hamma modelni teng sharoitda baholaydi: ochiq modellarni ham, tijoriy xizmatlarni ham.

## UzBench test to'plami

Faqat odam tekshirgan matnlar. **Hech qachon o'qitishda ishlatilmaydi.**

| Domen (`domain`) | Nima | Rejadagi hajm |
|---|---|---|
| `read` | O'qib aytilgan nutq (FLEURS, USC test) | tayyor |
| `spontaneous` | Erkin suhbat: podkast, intervyu | 2–3 soat |
| `phone` | Telefon / call-markaz (8 kHz) | 2–3 soat |
| `noisy` | Shovqinli muhit: ko'cha, mashina, kafe | 1–2 soat |
| `codeswitch` | Ruscha so'zlar aralashgan nutq | 1–2 soat |
| `dialect` | Shevalar: Xorazm, Farg'ona, Surxondaryo va boshqalar | 1–2 soat |
| `numbers` | Raqam, sana, manzil, ism-familiya | 1 soat |

To'plam ikki qismdan iborat:

* **Ochiq qism** — Hugging Face'da (CC BY 4.0), hamma yuklab olib ishlatadi.
* **Yopiq qism** — faqat loyiha jamoasida. Ochiq testda kimdir bilib-bilmay model o'qitishi mumkin; yopiq qism halol baho beradi.

## O'rnatish

```bash
pip install git+https://github.com/uzbek-voice/uzbench.git
```

Modelga kerakli kutubxonalar alohida o'rnatiladi:

```bash
pip install 'uzbench[gigaam] @ git+https://github.com/uzbek-voice/uzbench.git'
```

Mavjud qo'shimchalar: `gigaam`, `omnilingual`, `hf`, `nemo`, `http`.

## Test to'plami formati

JSONL, har qatorda bitta audio bo'lagi ([examples/manifest.example.jsonl](examples/manifest.example.jsonl)):

```json
{"id": "spont-0001", "audio": "audio/spont-0001.wav", "text": "bugun havo juda yaxshi", "domain": "spontaneous", "duration": 3.2}
```

* `audio` nisbiy bo'lsa, manifest joylashgan papkaga nisbatan olinadi.
* Audio: 16 kHz, mono, WAV yoki FLAC, 30 soniyadan qisqa.
* `duration` ixtiyoriy, lekin bo'lsa tezlik (RTF) ham hisoblanadi.

## Foydalanish

```bash
uzbench providers
```

### Ochiq modellar

GigaAM-Multilingual-v2:

```bash
uzbench run --manifest data/uzbench.jsonl --provider gigaam --name gigaam-v2
```

Meta Omnilingual ASR:

```bash
uzbench run --manifest data/uzbench.jsonl --provider omnilingual --name omni-7b --opt model_card=omniASR_LLM_7B_v2 --opt lang=uzb_Latn
```

Whisper asosidagi o'zbekcha model (Hugging Face):

```bash
uzbench run --manifest data/uzbench.jsonl --provider hf --name buzzasr --opt model=BuzzASR/uzbek --opt language=uzbek
```

NeMo modeli:

```bash
uzbench run --manifest data/uzbench.jsonl --provider nemo --name piyola-v2 --opt model=idrock/piyola-v2
```

Tez sinash uchun `--limit 20` qo'shing. Ish to'xtab qolsa, xuddi shu buyruqni qayta ishga tushiring: tayyor natijalar o'tkazib yuboriladi.

### Tijoriy xizmatlar (Aisha, Muxlisa va boshqalar)

**1-usul: API orqali.** Xizmat hujjatidan endpoint, header va javob formatini oling.
API kalitini muhit o'zgaruvchisiga yozing (hech qachon commit qilmang, [.env.example](.env.example) ga qarang):

```bash
export XIZMAT_API_KEY=...
```

```bash
uzbench run --manifest data/uzbench.jsonl --provider http --name xizmat \
  --opt url=https://api.example.uz/v1/stt \
  --opt token_env=XIZMAT_API_KEY --opt "token_prefix=Bearer " \
  --opt file_field=audio --opt form.language=uz \
  --opt response_path=result.text
```

Barcha sozlamalar: [src/uzbench/providers/http.py](src/uzbench/providers/http.py).

**2-usul: tayyor natijalar.** Natijalarni boshqa yo'l bilan olgan bo'lsangiz (masalan, saytda qo'lda), JSONL faylga yozing:

```json
{"id": "spont-0001", "text": "xizmat chiqargan matn"}
```

```bash
uzbench run --manifest data/uzbench.jsonl --provider precomputed --name xizmat --opt path=xizmat.jsonl
```

Tijoriy xizmat natijalarini e'lon qilishdan oldin uning foydalanish shartlarini tekshiring.

### Natijalar va leaderboard

`results/` papkasida har bir model uchun 3 ta fayl paydo bo'ladi:

| Fayl | Nima | Git'ga |
|---|---|---|
| `<nom>.json` | Umumiy va domenlar bo'yicha WER, CER, RTF | ✅ |
| `<nom>.hyp.jsonl` | Model chiqargan xom matnlar | ❌ |
| `<nom>.details.jsonl` | Har bir bo'lak: reference, hypothesis, WER (eng yomoni boshida) | ❌ (yopiq test matnlari bor) |

Normalizatsiya qoidasi o'zgarsa, modelni qayta ishga tushirmasdan qayta baholash mumkin:

```bash
uzbench score --manifest data/uzbench.jsonl --name gigaam-v2
```

Jadval tuzish:

```bash
uzbench leaderboard
```

## Qanday hisoblanadi

* Reference va model natijasi ikkalasi ham `uznorm.normalize_for_wer` dan o'tadi: apostroflar (`o'`/`oʻ`), kirill/lotin, raqamlar (`25` = `yigirma besh`), katta-kichik harf va tinish belgilari farqi **xato hisoblanmaydi**.
* WER va CER **korpus darajasida**: barcha xatolar yig'indisi / barcha so'zlar (belgilar) soni.
* Natija chiqmagan bo'lak to'liq o'chirilgan deb hisoblanadi va `missing` da ko'rsatiladi.
* RTF = hisoblash vaqti / audio davomiyligi (1 dan kichik — real vaqtdan tez).

## Yangi model qo'shish

1. `src/uzbench/providers/` da `Provider` dan meros olgan klass yozing (`transcribe` yoki `transcribe_batch`).
2. `providers/__init__.py` dagi `REGISTRY` ga qo'shing.
3. Kerakli kutubxonalarni `pyproject.toml` dagi `optional-dependencies` ga qo'shing.

## Ishlab chiqish

```bash
pip install -e '.[dev]'
```

```bash
pytest && ruff check . && ruff format --check .
```

## Litsenziya

Kod: MIT. UzBench ma'lumotlari: CC BY 4.0 (Hugging Face'da e'lon qilinganda).

---

## English

`uzbench` evaluates Uzbek speech-to-text systems on one shared test set (UzBench) with one shared
text normalization ([uznorm](https://github.com/uzbek-voice/uznorm)), so open models and commercial
APIs can be compared fairly. It reports corpus-level WER/CER per domain (read, spontaneous, phone,
noisy, code-switching, dialect, numbers) and real-time factor. Providers: GigaAM, Meta Omnilingual
ASR, any Hugging Face `transformers` ASR model, NVIDIA NeMo, generic HTTP APIs and precomputed outputs.

# Hissa qo'shish

## Eng foydali yordam

* **Test to'plami uchun audio va matn.** Erkin suhbat, telefon, shevalar — ayniqsa kerak. Faqat yozuvchining roziligi bilan va ochiq litsenziyada (CC BY 4.0).
* **Matnlarni tekshirish.** Har bir test matnini kamida ikki kishi tekshirishi kerak.
* **Yangi model** — `src/uzbench/providers/` ga provider qo'shing (README'dagi "Yangi model qo'shish" bo'limi).

## Qoidalar

* Test to'plami matnlari va audiolari git'ga qo'shilmaydi.
* `results/` ga faqat `<nom>.json` commit qilinadi.
* API kalitlari faqat `.env` da; kod va commit'larda hech qachon bo'lmaydi.
* PR'dan oldin: `pytest && ruff check . && ruff format --check .`

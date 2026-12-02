"""HTTP API orqali ishlaydigan STT xizmatlari (tijoriy yoki o'zingizning serveringiz).

Har bir xizmatning API'si har xil, shuning uchun hamma narsa sozlanadi::

    uzbench run --provider http --name xizmat-nomi \\
        --opt url=https://api.example.uz/v1/stt \\
        --opt token_env=XIZMAT_API_KEY \\
        --opt token_prefix="Bearer " \\
        --opt file_field=audio \\
        --opt form.language=uz \\
        --opt response_path=result.text

* ``url`` — STT endpoint (majburiy)
* ``token_env`` — API kalit saqlangan muhit o'zgaruvchisi nomi (kalitning o'zi emas!)
* ``auth_header`` — kalit yuboriladigan header (standart: ``Authorization``)
* ``token_prefix`` — kalit oldidagi so'z, masalan ``"Bearer "``
* ``file_field`` — multipart'dagi fayl maydoni nomi (standart: ``file``)
* ``form.<nom>`` — qo'shimcha form maydonlari
* ``response_path`` — javob JSON'idagi matn joyi, nuqta bilan (``text``, ``result.text``, ``segments.0.text``)

Faqat sinxron API'lar qo'llab-quvvatlanadi (so'rov yuborilib, javobda matn qaytadi).
Natijani keyinroq so'rab olish kerak bo'lgan (polling) API'lar uchun alohida provider yozing.

O'rnatish::

    pip install 'uzbench[http]'
"""

from __future__ import annotations

import os
import time
from typing import Any

from ..manifest import Item
from .base import Provider


def extract(data: Any, path: str) -> str:
    """``result.segments.0.text`` kabi yo'l bo'yicha qiymatni oladi."""
    cur = data
    for part in path.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif isinstance(cur, dict):
            if part not in cur:
                raise KeyError(f"javobda '{part}' yo'q (response_path={path!r})")
            cur = cur[part]
        else:
            raise KeyError(f"'{part}' ni olib bo'lmaydi (response_path={path!r})")
    return str(cur)


class HTTP(Provider):
    def __init__(
        self,
        url: str,
        token_env: str | None = None,
        auth_header: str = "Authorization",
        token_prefix: str = "",
        file_field: str = "file",
        response_path: str = "text",
        timeout: float = 120.0,
        retries: int = 3,
        **opts: Any,
    ) -> None:
        import requests

        self.session = requests.Session()
        self.url = url
        self.file_field = file_field
        self.response_path = response_path
        self.timeout = timeout
        self.retries = retries
        self.form = {k[len("form.") :]: str(v) for k, v in opts.items() if k.startswith("form.")}
        unknown = [k for k in opts if not k.startswith("form.")]
        if unknown:
            raise TypeError(f"noma'lum sozlamalar: {', '.join(unknown)}")
        if token_env:
            token = os.environ.get(token_env)
            if not token:
                raise RuntimeError(f"{token_env} muhit o'zgaruvchisi o'rnatilmagan")
            self.session.headers[auth_header] = f"{token_prefix}{token}"

    def transcribe(self, item: Item) -> str:
        for attempt in range(self.retries + 1):
            with open(item.audio, "rb") as f:
                files = {self.file_field: (os.path.basename(item.audio), f)}
                resp = self.session.post(self.url, files=files, data=self.form, timeout=self.timeout)
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt < self.retries:
                    time.sleep(2**attempt)
                    continue
            resp.raise_for_status()
            return extract(resp.json(), self.response_path)
        raise RuntimeError("unreachable")

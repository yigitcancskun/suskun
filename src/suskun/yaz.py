"""Bir ses kaydını Suskun ile yazıya döker: `python -m suskun.yaz kayit.mp3`.

Suskun, `silero_mubit` sisteminin adıdır: ayarlar `configs/` altından, ölçümdeki koşucunun
işlevleriyle okunur. Standart çıktıya yalnız metin yazılır; iletiler standart hataya gider.
"""

import sys
from pathlib import Path

from faster_whisper.audio import decode_audio

from suskun.kosucu import (
    KOK,
    KosuHatasi,
    cuda_dll_yollarini_ekle,
    klip_coz,
    model_klasoru,
    sistem_coz,
    toml_oku,
)
from suskun.sozlesme import EN_UZUN_SURE_S

HIZ = 16000
KURULUM = """Mubit modeli henüz çevrilmemiş. Bir kez şu iki komutu çalıştırın:
  uv sync --group donustur
  uv run python scripts/mubit_cevir.py"""


def model_yukle(klasor: Path):
    cuda_dll_yollarini_ekle()
    from faster_whisper import WhisperModel

    return WhisperModel(str(klasor), device="cuda", compute_type="float16")


def _hata(mesaj: str) -> int:
    print(mesaj, file=sys.stderr)
    return 1


def main(argumanlar: list[str] | None = None) -> int:
    argumanlar = sys.argv[1:] if argumanlar is None else argumanlar
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    if len(argumanlar) != 1:
        return _hata("Kullanım: python -m suskun.yaz <ses dosyası>")
    yol = Path(argumanlar[0])
    if not yol.is_file():
        return _hata(f"Hata: dosya yok: {yol}")
    try:
        ses = decode_audio(str(yol), sampling_rate=HIZ)  # ses düzeyine dokunulmaz
        if not len(ses):
            raise ValueError("dosyada ses yok")
    except Exception as hata:  # noqa: BLE001 - her okuma hatası kullanıcıya tek satırdır
        ilk = (str(hata).splitlines() or [""])[0]
        return _hata(f"Hata: ses okunamadı: {yol} ({type(hata).__name__}: {ilk})")

    sistemler = toml_oku(KOK / "configs" / "sistemler.toml")
    sistem = sistem_coz("silero_mubit", sistemler, toml_oku(KOK / "configs" / "secim.toml"))
    try:
        klasor = model_klasoru(sistemler["model"][sistem["model"]])
    except KosuHatasi:
        return _hata(KURULUM)

    if len(ses) > EN_UZUN_SURE_S * HIZ:
        print(
            "Uyarı: 30 saniyeden uzun kayıtlar ölçülmedi, sonuç daha kötü olabilir.",
            file=sys.stderr,
        )
    metin = klip_coz(model_yukle(klasor), ses, sistem)[0]
    if metin:
        print(metin)
    else:
        print("Konuşma bulunamadı, metin yazılmadı.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Metin normalleştirme, ses etiketi ve kelime filtresi (docs/tasarim.md bölüm 5 ve 7, B2)."""

import re
import unicodedata
from collections.abc import Iterable

_KESMELER = "'’‘ʼ′´`"
# Kelime: harf ve rakam dizisi; aradaki kesme işaretleri kelimeyi bölmez.
_KELIME = re.compile(rf"(?:[^\W_]|[{_KESMELER}])+")
_CEVIRI = str.maketrans({"â": "a", "î": "i", "û": "u"} | dict.fromkeys(_KESMELER, ""))
# "M.K." farklı yazılır; hepsi "mk" olur.
_MK = {(a, b): "mk" for a in ("m", "em") for b in ("k", "ka")}
_BIRLESENLER = _MK | {("alt", ek): "alt" + ek for ek in ("yazı", "yazılar", "yazıları", "yazısı")}
_TEK_MK = ("emka", "emk", "mka")


def _kucult(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower().translate(_CEVIRI)


def _kelime_araliklari(metin: str) -> list[tuple[str, int, int]]:
    """NFC metindeki kelimeleri `(normal hali, baş, son)` olarak verir."""
    ham = []
    for eslesme in _KELIME.finditer(metin):
        kelime = _kucult(eslesme[0])
        if kelime:
            kelime = "mk" if kelime in _TEK_MK else kelime
            ham.append((kelime, eslesme.start(), eslesme.end()))
    sonuc, i = [], 0
    while i < len(ham):
        cift = (ham[i][0], ham[i + 1][0]) if i + 1 < len(ham) else None
        if cift in _BIRLESENLER:
            sonuc.append((_BIRLESENLER[cift], ham[i][1], ham[i + 1][2]))
            i += 2
        else:
            sonuc.append(ham[i])
            i += 1
    return sonuc


def kelimeler(metin: str) -> list[str]:
    return [k for k, _, _ in _kelime_araliklari(unicodedata.normalize("NFC", metin))]


def normallestir(metin: str) -> str:
    return " ".join(kelimeler(metin))


def liste_oku(yol) -> list[str]:
    """Satır başına bir öğe; boş satırlar ve `#` ile başlayanlar atlanır."""
    with open(yol, encoding="utf-8") as dosya:
        return [s.strip() for s in dosya if s.strip() and not s.lstrip().startswith("#")]


def _diziler(ogeler: Iterable[str]) -> list[tuple[str, ...]]:
    """Normalleştirilmiş kelime dizileri, uzundan kısaya."""
    return sorted({tuple(kelimeler(o)) for o in ogeler} - {()}, key=lambda d: (-len(d), d))


def etiketsiz(sozler: list[str], etiketler: Iterable[str]) -> list[str]:
    """Kelime dizisinden ses etiketlerini çıkarır."""
    diziler = _diziler(etiketler)
    kalan, i = [], 0
    while i < len(sozler):
        for dizi in diziler:
            if tuple(sozler[i : i + len(dizi)]) == dizi:
                i += len(dizi)
                break
        else:
            kalan.append(sozler[i])
            i += 1
    return kalan


def ses_etiketi_mi(metin: str, etiketler: Iterable[str]) -> bool:
    """Metnin tamamı listedeki etiketlerin art arda dizilmesinden mi oluşuyor?"""
    sozler = kelimeler(metin)
    diziler = _diziler(etiketler)
    # ulasilan[i]: ilk i kelime etiketlere bölünebiliyor. Açgözlü eşleme burada yetmez.
    ulasilan = [True] + [False] * len(sozler)
    for i in range(len(sozler)):
        if ulasilan[i]:
            for dizi in diziler:
                if tuple(sozler[i : i + len(dizi)]) == dizi:
                    ulasilan[i + len(dizi)] = True
    return bool(sozler) and ulasilan[-1]


def filtrele(bolut_metinleri: list[str], kaliplar: Iterable[str]) -> str:
    """Kelime filtresi: bölüt metinlerinden kalıpları silip birleşik metni döndürür.

    Tek kelimelik kalıp yalnızca bölütün tamamı o kelimeyse, iki ve daha çok kelimelik
    kalıp metinde tam kelime dizisi olarak geçtiği her yerde silinir.
    """
    diziler = _diziler(kaliplar)
    tekler = {d[0] for d in diziler if len(d) == 1}
    kalan = [m for m in bolut_metinleri if not (len(k := kelimeler(m)) == 1 and k[0] in tekler)]
    metin = unicodedata.normalize("NFC", "".join(kalan))
    araliklar = _kelime_araliklari(metin)
    sozler = [k for k, _, _ in araliklar]
    silinen = [False] * len(sozler)
    for dizi in (d for d in diziler if len(d) > 1):
        n = len(dizi)
        for i in range(len(sozler) - n + 1):
            if tuple(sozler[i : i + n]) == dizi and not any(silinen[i : i + n]):
                silinen[i : i + n] = [True] * n
    for (_, bas, son), sil in zip(reversed(araliklar), reversed(silinen), strict=True):
        if sil:
            metin = metin[:bas] + metin[son:]
    metin = " ".join(metin.split())
    return metin if kelimeler(metin) else ""

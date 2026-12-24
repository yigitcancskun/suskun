"""Demo sayfası: üç kayıt, düz Whisper ile Suskun'un (`silero_mubit`) yan yana çıktısı.

    python -m suskun.demo --kok <klasör>   # <klasör>/data/demo/suskun.html

Metinler koşu çıktılarından, sayılar `reports/ek1.json`'dan, lisans ve yükleyen klip
listelerinden okunur. Sesler sayfaya gömülür; sayfa tek dosyadır.
"""

import argparse
import base64
import json
import re
import sys
from html import escape
from pathlib import Path
from string import Template

from suskun.metin import normallestir
from suskun.rapor import KOK, raporlari_eskit, yuzde
from suskun.sozlesme import SozlesmeHatasi, ciktilari_oku, klipleri_oku

SABLON = Path(__file__).with_name("demo_sablon.html")
SISTEMLER = ("ham", "silero_mubit")
VANTILATOR = "gercek_ses/noise_434634"
IC_CEKIS = "gercek_ses/noise_409246"
OKSURUK = "gercek_ses/noise_154766"  # 600 kayıttaki tek Suskun hatası; yalnızca metni anılır
VIDEO = "e4a0b356-10fc-460b-a89e-8022e2eb61e3"
KALIP = "yorum yapmayı unutmayın"
LISANS = re.compile(r"CC0 1\.0|CC BY (\d\.\d)")
CC0_ADRESI = "https://creativecommons.org/publicdomain/zero/1.0/"
MEDIASPEECH = "https://www.openslr.org/108/"


class DemoHatasi(RuntimeError):
    pass


def _sart(kosul: bool, mesaj: str) -> None:
    if not kosul:
        raise DemoHatasi(mesaj)


def iyelik(sayi: int) -> str:
    """Sayıdan sonra gelen "-ünde" eki: 23'ünde, 149'unda."""
    if sayi % 10:
        ekler = ("inde", "sinde", "ünde", "ünde", "inde", "sında", "sinde", "inde", "unda")
        return "'" + ekler[sayi % 10 - 1]
    if sayi % 100:
        ekler = ("unda", "sinde", "unda", "ında", "sinde", "ında", "inde", "inde", "ında")
        return "'" + ekler[sayi % 100 // 10 - 1]
    return "'ünde"


def _metinler(klasor: Path, sistem: str) -> dict[str, str]:
    ciktilar = ciktilari_oku(klasor / "test" / sistem / "cikti.jsonl")
    for c in ciktilar:
        _sart(c.sistem == sistem, f"{klasor}: {c.id} satırında sistem {c.sistem!r}")
    # Hatalı satırın boş metni "sustu" sayılmasın.
    return {c.id: c.metin.strip() for c in ciktilar if c.hata is None}


def _kayit(klipler: dict, kosu: Path, veri: Path, kimlik: str) -> dict:
    """Sayfada çalınacak bir klip: künyesi, iki sistemin metni ve sesi."""
    _sart(kimlik in klipler, f"{veri}: klip listede yok: {kimlik}")
    klip = klipler[kimlik]
    _sart(
        LISANS.fullmatch(klip.lisans) is not None,
        f"{kimlik}: lisans CC0 veya CC BY değil: {klip.lisans!r}",
    )
    metin = {}
    for sistem in SISTEMLER:
        metinler = _metinler(kosu, sistem)
        _sart(kimlik in metinler, f"{kosu}: {sistem} çıktısı yok veya hatalı: {kimlik}")
        metin[sistem] = metinler[kimlik]
    ses = base64.b64encode((veri / klip.yol).read_bytes()).decode("ascii")
    return {"klip": klip, "metin": metin, "ses": ses}


def _liste(yol: Path) -> dict:
    return {k.id: k for k in klipleri_oku(yol)}


def _sahne(ad: str, aciklama: str, kayit: dict, renk: str, sonuc: tuple, alt: str = "") -> str:
    ad = escape(ad)
    sutunlar = "".join(
        f'<div class="sutun"><h3>{kim}</h3>'
        f'<p class="serit {renk}">{escape(kayit["metin"][sistem])}</p>'
        f"<p>{escape(cumle)}</p></div>\n"
        for sistem, kim, cumle in zip(SISTEMLER, ("Düz Whisper", "Suskun"), sonuc, strict=True)
    )
    return (
        f"<section>\n<h2>{ad}</h2>\n<p>{escape(aciklama)}</p>\n"
        f'<audio controls preload="metadata" aria-label="Ses kaydı: {ad}" '
        f'src="data:audio/wav;base64,{kayit["ses"]}"></audio>\n'
        f'<div class="ikili">\n{sutunlar}</div>\n'
        + (f"<p>{escape(alt)}</p>\n" if alt else "")
        + "</section>\n"
    )


def _kareler(kim: str, dolu: int, toplam: int) -> str:
    etiket = f"{kim}: {toplam} kareden {dolu} tanesi dolu"
    kare = '<i class="dolu"></i>' * dolu + "<i></i>" * (toplam - dolu)
    return f'<div><h3>{kim}: {dolu}</h3><div class="kareler" role="img" aria-label="{etiket}">{kare}</div></div>'


def _baglanti(adres: str, ad: str) -> str:
    return f'<a href="{escape(adres)}">{escape(ad)}</a>'


def _kaynak(ad: str, klip) -> str:
    if klip.kaynak == "fsd50k":
        yukleyen = klip.ek.get("yukleyici", "")
        _sart(yukleyen != "", f"{klip.id}: yükleyen klip listesinde yok")
        baglanti = f"https://freesound.org/s/{klip.kaynak_id}/"
    else:
        yukleyen, baglanti = "MediaSpeech (Kolobov ve diğerleri, 2021)", MEDIASPEECH
    surum = LISANS.fullmatch(klip.lisans)[1]  # CC0 için None
    lisans = f"https://creativecommons.org/licenses/by/{surum}/" if surum else CC0_ADRESI
    return (
        f"<li>{escape(f'{ad}: {yukleyen}')}, {_baglanti(lisans, klip.lisans)}, "
        f"{_baglanti(baglanti, baglanti)}</li>"
    )


def _ek1(yol: Path) -> tuple[dict, dict]:
    """`ek1.json`'ın sayfada kullanılan sayıları; eksik veya bozuksa tek satırlık hata."""
    try:
        ek1 = json.loads(yol.read_text(encoding="utf-8"))
        sonuc = {}
        for sistem in ("ham", "silero_ayarli", "mubit", "silero_mubit"):
            s = ek1["dogrulama"][sistem]
            sonuc[sistem] = {
                "gercek": {a: s["gercek"][a] for a in ("uydurma", "klip")},
                "gercek_etiketler_dahil": {"uydurma": s["gercek_etiketler_dahil"]["uydurma"]},
                "wer": s["wer"],
            }
        beden = {a: ek1["beden_metinli_klip"][a] for a in ("ham", "silero_mubit")}
        sayilar = [*beden.values()]
        for s in sonuc.values():
            sayilar += [*s["gercek"].values(), *s["gercek_etiketler_dahil"].values(), s["wer"]]
        if any(type(x) not in (int, float) for x in sayilar):
            raise TypeError("sayı olmayan değer")
    except (ValueError, KeyError, TypeError) as hata:
        raise DemoHatasi(f"{yol}: bozuk veya eksik: {type(hata).__name__}: {hata}") from hata
    return sonuc, beden


def sayfa(kok: Path) -> str:
    sonuc, beden_sayisi = _ek1(kok / "reports" / "ek1.json")

    yeni_veri, beden_veri = kok / "data" / "ek1", kok / "data" / "ek1_beden"
    demo_veri = kok / "data" / "demo_klip"
    yeni_kosu, beden_kosu = kok / "runs" / "ek1" / "yeni", kok / "runs" / "ek1" / "beden"
    yeni = _liste(yeni_veri / "manifest" / "gercek_ses.jsonl")
    beden = _liste(beden_veri / "manifest" / "gercek_ses.jsonl")
    demo = _liste(demo_veri / "manifest" / "konusma.jsonl")
    konusma_sayisi = len(_liste(yeni_veri / "manifest" / "konusma.jsonl"))
    videolar = [k for k, x in demo.items() if VIDEO in k or VIDEO in x.kaynak_id]
    _sart(len(videolar) == 1, f"{demo_veri}: {VIDEO} klibi listede bir kez olmalı")

    vantilator = _kayit(yeni, yeni_kosu, yeni_veri, VANTILATOR)
    video = _kayit(demo, kok / "runs" / "demo", demo_veri, videolar[0])
    ic_cekis = _kayit(beden, beden_kosu, beden_veri, IC_CEKIS)

    _sart(
        vantilator["metin"]["ham"] != "" and vantilator["metin"]["silero_mubit"] == "",
        "sahne 1: düz Whisper yazmalı, Suskun boş kalmalı; kayıtlar açıklamayla çelişiyor",
    )
    _sart(
        all(ic_cekis["metin"].values()),
        "sahne 3: iki sistem de metin yazmalı; kayıtlar açıklamayla çelişiyor",
    )
    ham, suskun = sonuc["ham"], sonuc["silero_mubit"]
    _sart(
        yuzde(ham["wer"]) == yuzde(suskun["wer"]),
        "sahne 2: iki sistemin kelime hatası farklı görünüyor; alttaki cümle yanlış olur",
    )
    oksuruk = _metinler(yeni_kosu, "silero_mubit").get(OKSURUK, "")
    _sart(
        suskun["gercek"]["uydurma"] == 1 and oksuruk != "",
        "sayılar: Suskun'un tek hatası cümlesi kayıtlarla çelişiyor",
    )

    sahne2_sonuc = tuple(
        "Söylenen cümleyi yazdı."
        if normallestir(KALIP) in normallestir(video["metin"][s])
        else "Söylenen cümleyi atladı."
        for s in SISTEMLER
    )
    n_beden = len(beden)
    adlar = ("Trende bozuk bir vantilatör", "Bir videonun kapanışı", "Yorgun bir iç çekiş")
    sahneler = _sahne(
        adlar[0],
        "Kayıtta konuşma yok.",
        vantilator,
        "uydurma",
        ("Kimsenin söylemediği bir cümle yazdı.", "Hiçbir şey yazmadı. Doğrusu bu."),
    )
    sahneler += _sahne(
        adlar[1],
        "Bu kez biri gerçekten yorum ve abonelik istiyor.",
        video,
        "konusulan",
        sahne2_sonuc,
        f"Bu tek bir kayıt. {konusma_sayisi} konuşma kaydında ikisinin de kelime hatası "
        f"{yuzde(ham['wer'])}.",
    )
    s_beden = beden_sayisi["silero_mubit"]
    sahneler += _sahne(
        adlar[2],
        "Suskun burada yanılıyor. Kayıtta yalnızca bir iç çekiş var.",
        ic_cekis,
        "uydurma",
        ("Sesi yazıya döktü.", "Kimsenin söylemediği bir cümle yazdı."),
        f"Öksürük, nefes, gülme gibi {n_beden} kaydın {s_beden}{iyelik(s_beden)} Suskun hâlâ "
        f"bir şey yazıyor. Düz Whisper {beden_sayisi['ham']}{iyelik(beden_sayisi['ham'])} yazıyor.",
    )

    toplam = ham["gercek"]["klip"]
    kaynaklar = "\n".join(
        _kaynak(ad, kayit["klip"])
        for ad, kayit in zip(adlar, (vantilator, video, ic_cekis), strict=True)
    )
    return Template(SABLON.read_text(encoding="utf-8")).substitute(
        sahneler=sahneler,
        kareler=_kareler("Düz Whisper", ham["gercek"]["uydurma"], toplam)
        + _kareler("Suskun", suskun["gercek"]["uydurma"], suskun["gercek"]["klip"]),
        toplam=toplam,
        oksuruk=escape(oksuruk),
        ham_dahil=ham["gercek_etiketler_dahil"]["uydurma"],
        suskun_dahil=suskun["gercek_etiketler_dahil"]["uydurma"],
        silero=sonuc["silero_ayarli"]["gercek"]["uydurma"],
        mubit=sonuc["mubit"]["gercek"]["uydurma"],
        kaynaklar=kaynaklar,
    )


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(prog="python -m suskun.demo", description=__doc__)
    ayristirici.add_argument("--kok", type=Path, default=KOK)
    kok = ayristirici.parse_args(argv).kok
    try:
        try:
            icerik = sayfa(kok)
        except BaseException:
            # Önceki sayfa güncel sanılmasın diye `.eski` adını alır.
            raporlari_eskit(kok, ["suskun.html"], "data/demo")
            raise
    except (DemoHatasi, SozlesmeHatasi, OSError) as hata:
        print(f"hata: {hata}", file=sys.stderr)
        return 1
    cikti = kok / "data" / "demo" / "suskun.html"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(icerik, encoding="utf-8", newline="\n")
    print(f"{cikti} ({cikti.stat().st_size} bayt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

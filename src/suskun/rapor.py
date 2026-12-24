"""Ayar seçimi ve birinci aşama raporu (B4).

    python -m suskun.rapor secim   # ilk çağrı: temel; ikinci çağrı: VAD ve Mubit ayarları
    python -m suskun.rapor karar   # reports/asama1.md, karar.json, grafik.png

Koşular `runs/asama1/<bolme>/<sistem>/`, klip listeleri `data/manifest/` altından okunur.
`kelime` ve `silero_kelime` koşulmaz; dayandıkları sistemin çıktısından burada hesaplanır.
"""

import argparse
import hashlib
import json
import sys
import tomllib
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from suskun import karar as karar_modulu
from suskun.karar import KararYok
from suskun.kosucu import HIZ_KLIP, KosuHatasi, model_kaydi, sistem_coz, toml_oku
from suskun.metin import filtrele, liste_oku, normallestir
from suskun.olcum import (
    Olcum,
    k_farki_araligi,
    kuyruk_fazlasi,
    olc,
    wer_farki_araligi,
    wilson,
)
from suskun.sozlesme import (
    HIZ_ISINMA,
    KONUSMASIZ_KUMELER,
    Cikti,
    Klip,
    SozlesmeHatasi,
    bolmeleri_dogrula,
    klipleri_oku,
    kosu_klasoru_oku,
)

KOK = Path(__file__).resolve().parents[2]
OLCULEN = ("ham", "ham_serbest", "yerlesik", "silero", "silero_ayarli", "ten_ayarli", "mubit")
TURETILEN = {"kelime": None, "silero_kelime": "silero_ayarli"}  # None: temel sistem
SISTEMLER = (
    "ham", "ham_serbest", "yerlesik", "silero", "silero_ayarli", "ten_ayarli",
    "kelime", "silero_kelime", "mubit",
)  # fmt: skip
ISTEGE_BAGLI = "ten_ayarli"
# Sıra eşitlik bozma sırasıdır: düşük eşik, sonra kısa süre; damga açık olan önce.
IZGARA = [(e, k) for e in (50, 70, 90) for k in (0, 250)]
HAM_SERBEST_ADAYLARI = ("ham_serbest_zd1", "ham_serbest_zd0")
MUBIT_ADAYLARI = ("mubit_zd1", "mubit_zd0")
EN_AZ_TEKRAR = 3  # filtreye eklenen çıktı en az bu kadar kez üretilmiş olmalı

ACIKLAMALAR = {
    "SORUN_KUCUK": "Temel sistemde kalan uydurma %10'un altında: duruyoruz, Small ölçülür ve "
    "proje sahibine sorulur.",
    "RAKIP_COZUYOR": "Güvenli bir rakip sorunu çözüyor: duruyoruz; eğitim yerine Türkçe kıyas "
    "seti ve ayar reçetesi yayımlanması önerilir, karar proje sahibinin.",
    "RAKIP_YAKIN": "Güvenli bir rakip kalan uydurmayı en az %70 azaltıyor: duruyoruz, eğitime "
    "değip değmeyeceği proje sahibine sorulur.",
    "DEVAM": "Hazır çözümlerin hiçbiri yetmiyor: ikinci aşama (eğitim) başlar.",
    "SAHIBE_SOR": "K ve K_tüm farklı kod veriyor: ikinci aşama başlamaz, iki sonuçtan "
    "birini proje sahibi seçer.",
}


class AyarFarki(KararYok):
    """Koşu, beklenen model, çözümleme veya VAD ayarıyla yapılmamış."""


def alan_farklari(kayit: dict, beklenen: dict) -> list[str]:
    """`beklenen` içindeki farklı alanlar, `cozumleme.beam_size: 1 (beklenen 5)` biçiminde."""
    farklar = []
    for alan, b in beklenen.items():
        k = kayit[alan]
        if k == b:
            continue
        if isinstance(k, dict) and isinstance(b, dict):
            farklar += [
                f"{alan}.{ad}: {k.get(ad)!r} (beklenen {b.get(ad)!r})"
                for ad in sorted(k.keys() | b.keys())
                if k.get(ad) != b.get(ad)
            ]
        else:
            farklar.append(f"{alan}: {k!r} (beklenen {b!r})")
    return farklar


class Depo:
    """Klip listeleri, koşu klasörleri ve ayar dosyaları."""

    def __init__(self, kok: Path, veri: str = "data", cikti: str = "runs/asama1"):
        self.kok, self.cikti = kok, cikti
        dosyalar = sorted((kok / veri / "manifest").glob("*.jsonl"))
        if not dosyalar:
            raise KararYok(f"klip listesi yok: {veri}/manifest")
        self.klipler = [k for d in dosyalar for k in klipleri_oku(d)]
        bolmeleri_dogrula(self.klipler)
        self.sha = {d.stem: hashlib.sha256(d.read_bytes()).hexdigest() for d in dosyalar}
        self.etiketler = liste_oku(kok / "configs" / "etiketler.txt")

    def bolme(self, bolme: str) -> list[Klip]:
        return [k for k in self.klipler if k.bolme == bolme]

    def hiz_klipleri(self) -> list[Klip]:
        adaylar = [k for k in self.bolme("test") if k.kume == "konusma"]
        return sorted(adaylar, key=lambda k: k.id)[:HIZ_KLIP]

    def klasor(self, bolme: str, sistem: str) -> Path:
        return self.kok / self.cikti / bolme / sistem

    def ayar_denetle(self, ad: str, sistem: str, kayit: dict) -> None:
        """Kayıttaki model, çözümleme ve VAD, koşucunun bu ad için kuracağıyla aynı olmalı."""
        sistemler = toml_oku(self.kok / "configs" / "sistemler.toml")
        try:
            cozulen = sistem_coz(sistem, sistemler, secim_oku(self))
        except KosuHatasi as hata:
            raise AyarFarki(f"{ad}: beklenen ayar kurulamadı: {hata}") from hata
        beklenen = {
            "model": model_kaydi(sistemler["model"][cozulen["model"]]),
            "cozumleme": cozulen["cozumleme"],
            "vad": cozulen["vad"],
        }
        if farklar := alan_farklari(kayit, beklenen):
            raise AyarFarki(f"{ad}: ayar farklı: {'; '.join(farklar)}")

    def kosu(self, bolme: str, sistem: str) -> tuple[dict, dict[str, Cikti]]:
        """Koşuyu okur; eksik, hatalı veya başka listelerle yapılmışsa `KararYok`."""
        klasor = self.klasor(bolme, sistem)
        ad = f"{bolme}/{sistem}"
        if not klasor.is_dir():
            raise KararYok(f"{ad}: koşu yok")
        try:
            kayit, ciktilar = kosu_klasoru_oku(klasor)
        except (SozlesmeHatasi, OSError) as hata:
            raise KararYok(f"{ad}: {hata}") from hata
        self.ayar_denetle(ad, sistem, kayit)
        if kayit["durum"] != "bitti":
            raise KararYok(f"{ad}: koşu bitmemiş")
        beklenen = self.hiz_klipleri() if bolme == "hiz" else self.bolme(bolme)
        listeler = {m["kume"]: m["sha256"] for m in kayit["manifestler"]}
        farkli = {k.kume for k in beklenen if listeler.get(k.kume) != self.sha[k.kume]}
        farkli |= {kume for kume, sha in listeler.items() if self.sha.get(kume) != sha}
        if farkli:
            raise KararYok(f"{ad}: klip listesi farklı: {', '.join(sorted(farkli))}")
        hatali = [c.id for c in ciktilar if c.hata is not None]
        if hatali:
            raise KararYok(f"{ad}: {len(hatali)} hatalı klip, ilki {hatali[0]}")
        # Yinelenen kimliği okuma zaten reddeder.
        yazilan, istenen = {c.id for c in ciktilar}, {k.id for k in beklenen}
        if yazilan != istenen:
            raise KararYok(
                f"{ad}: {len(istenen - yazilan)} klip eksik, {len(yazilan - istenen)} klip fazla"
            )
        return kayit, {c.id: c for c in ciktilar}

    def olc(self, bolme: str, metinler: dict[str, str]) -> Olcum:
        return olc(self.bolme(bolme), metinler, self.etiketler)

    def dev_olcumu(self, sistem: str) -> Olcum:
        return self.olc("dev", metinleri(self.kosu("dev", sistem)[1]))


def metinleri(ciktilar: dict[str, Cikti]) -> dict[str, str]:
    return {kimlik: c.metin for kimlik, c in ciktilar.items()}


# --- ayar seçimi ---


def aday_sec(depo: Depo, adaylar: list[str], temel: Olcum) -> str:
    """Güvenli adaylardan `dev` K'si en düşük olan; güvenli yoksa hepsinden. Eşitlikte ilki."""
    olcumler = {ad: depo.dev_olcumu(ad) for ad in adaylar}
    guvenli = [
        ad
        for ad in adaylar
        if not karar_modulu.asilan_sinirlar(olcumler[ad], temel, sinirlar(depo))
    ]
    return min(guvenli or adaylar, key=lambda ad: olcumler[ad].k())


def sinirlar(depo: Depo) -> karar_modulu.Sinirlar:
    return karar_modulu.sinirlari_oku(depo.kok / "configs" / "karar.toml")


def temel_dev_adi(secim: dict) -> str:
    if secim["temel"] == "ham":
        return "ham"
    return HAM_SERBEST_ADAYLARI[0 if secim["ham_serbest_zaman_damgasi"] else 1]


def izgara_adlari(vad: str) -> list[str]:
    return [f"{vad}_e{e}_k{k}" for e, k in IZGARA]


def secim_oku(depo: Depo) -> dict | None:
    yol = depo.kok / "configs" / "secim.toml"
    if not yol.exists():
        return None
    with open(yol, "rb") as dosya:
        return tomllib.load(dosya)


def secim_yaz(depo: Depo, secim: dict) -> None:
    def deger(d):
        return json.dumps(d)  # metin, sayı ve doğru/yanlış TOML ile aynı yazılır

    satirlar = ["# `python -m suskun.rapor secim` yazar; elle değiştirilmez."]
    satirlar += [f"{a} = {deger(d)}" for a, d in secim.items() if not isinstance(d, dict)]
    for ad, bolum in secim.items():
        if isinstance(bolum, dict):
            satirlar += ["", f"[{ad}]", *[f"{a} = {deger(d)}" for a, d in bolum.items()]]
    yol = depo.kok / "configs" / "secim.toml"
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")


def temel_sec(depo: Depo) -> dict:
    """İlk çağrının seçtiği `temel` ve `ham_serbest` ayarı."""
    # `ham_zd0` yalnız tanı içindir, seçime girmez.
    ham = depo.dev_olcumu("ham")
    serbest = aday_sec(depo, list(HAM_SERBEST_ADAYLARI), ham)
    aday = depo.dev_olcumu(serbest)
    gecer = aday.k() < ham.k() and not karar_modulu.asilan_sinirlar(aday, ham, sinirlar(depo))
    return {
        "temel": "ham_serbest" if gecer else "ham",
        "ham_serbest_zaman_damgasi": serbest == HAM_SERBEST_ADAYLARI[0],
    }


def secim_yap(depo: Depo) -> dict:
    secim = secim_oku(depo)
    if secim is None:
        secim = temel_sec(depo)
    else:
        # VAD ızgarası dosyadaki temelle koşuldu; dev verisi artık başka temel veriyorsa
        # üzerine ayar seçilmez.
        farklar = alan_farklari(secim, temel_sec(depo))
        if farklar:
            raise KararYok(
                f"configs/secim.toml dev verisiyle uyuşmuyor ({'; '.join(farklar)}). Dosyayı "
                "silip `rapor secim` ilk çağrısını yeniden yapın, VAD ızgarası ve Mubit "
                "koşularını yeni temelle tamamlayın, sonra ikinci çağrıyı yapın."
            )
        temel = depo.dev_olcumu(temel_dev_adi(secim))
        secim["mubit_zaman_damgasi"] = (
            aday_sec(depo, list(MUBIT_ADAYLARI), temel) == MUBIT_ADAYLARI[0]
        )
        for vad in ("silero", "ten"):
            adlar = izgara_adlari(vad)
            if vad == "ten" and not any(depo.klasor("dev", ad).is_dir() for ad in adlar):
                secim.pop("ten_ayarli", None)  # TEN ölçülemedi
                continue
            esik, sure = IZGARA[adlar.index(aday_sec(depo, adlar, temel))]
            secim[f"{vad}_ayarli"] = {"esik": esik / 100, "en_az_konusma_ms": sure}
    secim_yaz(depo, secim)
    return secim


# --- karar ve rapor ---


def filtre_kaliplari(depo: Depo, secim: dict) -> list[str]:
    """Liste dosyası ve temelin `dev` konuşmasız kliplerde en az 3 kez ürettiği çıktılar."""
    ciktilar = depo.kosu("dev", temel_dev_adi(secim))[1]
    sayim = Counter(
        normallestir(ciktilar[k.id].metin)
        for k in depo.bolme("dev")
        if k.kume in KONUSMASIZ_KUMELER
    )
    tekrar = sorted(m for m, n in sayim.items() if m and n >= EN_AZ_TEKRAR)
    return liste_oku(depo.kok / "configs" / "kaliplar.txt") + tekrar


def test_metinleri(depo: Depo, secim: dict) -> dict[str, dict[str, str]]:
    """Sistem → klip → çıktı. `ten_ayarli` klasörü yoksa sözlükte bulunmaz."""
    sonuc = {}
    for sistem in OLCULEN:
        if sistem == ISTEGE_BAGLI and not depo.klasor("test", sistem).is_dir():
            continue
        sonuc[sistem] = depo.kosu("test", sistem)[1]
    kaliplar = filtre_kaliplari(depo, secim)
    metinler = {ad: metinleri(c) for ad, c in sonuc.items()}
    for ad, dayanak in TURETILEN.items():
        metinler[ad] = {
            kimlik: filtrele([b.metin for b in c.bolutler] or [c.metin], kaliplar)
            for kimlik, c in sonuc[dayanak or secim["temel"]].items()
        }
    return {ad: metinler[ad] for ad in SISTEMLER if ad in metinler}


def maliyet(depo: Depo, sistem: str) -> dict | None:
    """Hız (gerçek zaman oranı) ve GPU belleği; `hiz` koşusu yoksa veya bozuksa `None`.

    Başka ayarla yapılmış `hiz` koşusu yok sayılmaz, raporu durdurur.
    """
    try:
        kayit, ciktilar = depo.kosu("hiz", sistem)
    except AyarFarki:
        raise
    except KararYok:
        return None
    oranlar = [
        ciktilar[k.id].gecikme_ms / 1000 / k.sure_s for k in depo.hiz_klipleri()[HIZ_ISINMA:]
    ]
    if not oranlar:
        return None
    return {
        "hiz_medyan": float(np.median(oranlar)),
        "hiz_p95": float(np.percentile(oranlar, 95)),
        "bellek_mib": kayit["bellek"]["tepe_mib"] - kayit["bellek"]["once_mib"],
    }


def dev_notlari(depo: Depo, secim: dict) -> list[str]:
    """`dev`'de güvenli aday bulunamadığı için en düşük K ile seçilen ayarlar."""
    temel = depo.dev_olcumu(temel_dev_adi(secim))
    secilenler = {}
    if "mubit_zaman_damgasi" in secim:
        secilenler["mubit"] = MUBIT_ADAYLARI[0 if secim["mubit_zaman_damgasi"] else 1]
    for vad in ("silero", "ten"):
        if ayar := secim.get(f"{vad}_ayarli"):
            esik = round(ayar["esik"] * 100)
            secilenler[f"{vad}_ayarli"] = f"{vad}_e{esik}_k{ayar['en_az_konusma_ms']}"
    notlar = []
    for sistem, klasor in secilenler.items():
        if karar_modulu.asilan_sinirlar(depo.dev_olcumu(klasor), temel, sinirlar(depo)):
            notlar.append(f"`{sistem}`: `dev`'de güvenli ayar yoktu, K'si en düşük olan seçildi.")
    return notlar


def yuzde(deger) -> str:
    return "%" + f"{float(deger) * 100:.1f}".replace(".", ",")


def puan(aralik: tuple[float, float]) -> str:
    return " … ".join(f"{d * 100:+.1f}".replace(".", ",") for d in aralik)


def aralikli(k: int, n: int) -> str:
    if n == 0:
        return "–"
    alt, ust = wilson(k, n)
    return f"{yuzde(k / n)} ({yuzde(alt)}–{yuzde(ust)})"


def oran_hucresi(olcum: Olcum, kume: str, tum: bool = False) -> str:
    return aralikli(*olcum.uydurma_sayisi(kume, tum))


def tablo(basliklar: list[str], satirlar: list[list[str]]) -> list[str]:
    def satir(hucreler):
        return "| " + " | ".join(h.replace("|", "\\|") for h in hucreler) + " |"

    return [satir(basliklar), "|" + "---|" * len(basliklar), *map(satir, satirlar), ""]


def en_sik_uydurulanlar(depo: Depo, metinler: dict[str, str], sayi: int = 10) -> list:
    olcum = depo.olc("test", metinler)
    bayraklar = olcum.gercek | olcum.sentetik | olcum.kuyruk
    sayim = Counter()
    for klip in depo.bolme("test"):
        if klip.id not in bayraklar or not bayraklar[klip.id][0]:
            continue
        if klip.kume == "kuyruk":
            fazla = kuyruk_fazlasi(klip.referans, metinler[klip.id], depo.etiketler)
            sayim[" ".join(fazla)] += 1
        else:
            sayim[normallestir(metinler[klip.id])] += 1
    return sorted(sayim.items(), key=lambda o: (-o[1], o[0]))[:sayi]


EN_UZUN_METIN = 60


def kisalt(metin: str) -> str:
    """Tabloyu bozan uzun tekrarları kısaltır, asıl uzunluğu yanında söyler."""
    if len(metin) <= EN_UZUN_METIN:
        return metin
    return f"{metin[:EN_UZUN_METIN]}… ({len(metin)} karakter)"


def en_iyi_rakip(olcumler: dict[str, Olcum], temel: str, asilan: dict) -> str | None:
    rakipler = [ad for ad in olcumler if ad != temel]
    guvenli = [ad for ad in rakipler if not asilan[ad]]
    adaylar = guvenli or rakipler
    return min(adaylar, key=lambda ad: olcumler[ad].k()) if adaylar else None


# Biçimler renk olmadan da ayırt edilir; her nokta bir biçim ve bir renk alır.
ISARETLER = "os^Dv*XP<"


def grafik_ciz(yol: Path, olcumler: dict[str, Olcum], temel: str, s) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    def nokta(o):
        return float(o.k()) * 100, o.yakalanan / len(o.kalip) * 100

    noktalar = {}
    for ad, o in olcumler.items():
        noktalar.setdefault(nokta(o), []).append(ad)
    tk, ty = nokta(olcumler[temel])
    hedef_x, hedef_y = tk * float(1 - s.rakip_azaltma), ty * float(1 - s.kalip_kaybi)

    sekil, eksen = plt.subplots(figsize=(10, 6), dpi=150)
    xler, yler = [x for x, _ in noktalar], [y for _, y in noktalar]
    sag = min(100, max(*xler, hedef_x, 1) * 1.25)
    alt, ust = max(0, min(*yler, hedef_y) - 8), 104
    eksen.set_xlim(-sag * 0.02, sag)
    eksen.set_ylim(alt, ust)
    eksen.axvspan(
        -sag * 0.02, hedef_x, ymin=(hedef_y - alt) / (ust - alt), color="tab:green", alpha=0.15
    )
    eksen.text(hedef_x, ust - 1, "hedef bölge", color="darkgreen", ha="right", va="top")
    for i, ((x, y), adlar) in enumerate(noktalar.items()):
        eksen.scatter(
            x, y, s=60, marker=ISARETLER[i], facecolors="none", edgecolors=f"C{i}",
            linewidths=1.6, zorder=3, clip_on=False, label=", ".join(adlar),
        )  # fmt: skip
    eksen.set_xlabel("Kalan uydurma, K (%)")
    eksen.set_ylabel("Kalıp yakalama, 1–25 (%)")
    eksen.grid(alpha=0.3)
    eksen.legend(loc="center")
    sekil.tight_layout()
    sekil.savefig(yol)
    plt.close(sekil)


def sinir_notlari(depo: Depo, secim: dict, metinler: dict) -> list[str]:
    """Bu koşunun sonuçlarına özgü sınırlar; veri desteklemiyorsa satır yazılmaz."""
    notlar = []
    bolutler = (b for c in depo.kosu("test", "yerlesik")[1].values() for b in c.bolutler)
    if metinler["yerlesik"] == metinler["ham"] and all(b.no_speech_prob < 0.01 for b in bolutler):
        notlar.append(
            "`yerlesik`, `ham` ile aynı çıktı; çünkü Large V3 Turbo konuşma olmadığını bildiren "
            "olasılığı (`no_speech_prob`) her seste sıfıra yakın veriyor ve 0,6 eşiği hiç "
            "aşılmıyor. Bu sonuç başka Whisper modellerine genellenemez."
        )
    if "ten_ayarli" in secim and secim["ten_ayarli"]["esik"] < 0.7:
        temel = depo.dev_olcumu(temel_dev_adi(secim))
        aday = depo.dev_olcumu("ten_e70_k250")
        if "kisik_silinme" in karar_modulu.asilan_sinirlar(aday, temel, sinirlar(depo)):
            notlar.append(
                f"`ten_ayarli`: 0,7 eşiği (en az konuşma 250 ms) `dev`'de uydurmayı "
                f"%{float(aday.k()) * 100:.0f}'a indiriyordu, ama kısık konuşmayı güvenlik sınırından fazla sildiği için "
                "seçilmedi."
            )
    return notlar


def karar_yap(depo: Depo) -> karar_modulu.Karar:
    secim = secim_oku(depo)
    if secim is None or "mubit_zaman_damgasi" not in secim or "silero_ayarli" not in secim:
        raise KararYok("configs/secim.toml eksik: önce iki kez `rapor secim` çalıştırın")
    s = sinirlar(depo)
    metinler = test_metinleri(depo, secim)
    olcumler = {ad: depo.olc("test", m) for ad, m in metinler.items()}
    temel_adi = secim["temel"]
    temel = olcumler[temel_adi]
    rakipler = {ad: o for ad, o in olcumler.items() if ad != temel_adi}
    karar = karar_modulu.karar_ver(temel, rakipler, s)
    asilan = {ad: karar_modulu.asilan_sinirlar(o, temel, s) for ad, o in olcumler.items()}
    maliyetler = {ad: maliyet(depo, TURETILEN.get(ad, ad) or temel_adi) for ad in olcumler}
    olculemeyen = [ad for ad in SISTEMLER if ad not in olcumler]

    raporlar = depo.kok / "reports"
    raporlar.mkdir(exist_ok=True)
    grafik_ciz(raporlar / "grafik.png", olcumler, temel_adi, s)
    metin = rapor_metni(depo, secim, karar, metinler, olcumler, asilan, maliyetler, olculemeyen)
    (raporlar / "asama1.md").write_text(metin, encoding="utf-8", newline="\n")

    def ozet(ad):
        o = olcumler[ad]
        kayip = karar_modulu.kalip_kaybi(o.yakalanan, temel.yakalanan)
        return {
            "k": float(o.k()),
            "k_tum": float(o.k(True)),
            "wer": float(o.wer),
            "kisik_silinme": float(o.silinme),
            "kalip_yakalanan": o.yakalanan,
            "kalip_klip": len(o.kalip),
            "kalip_kaybi": float(kayip),
            "asilan_sinirlar": asilan[ad],
            "maliyet": maliyetler[ad],
        }

    veri = asdict(karar) | {
        "temel": temel_adi,
        "olculemeyen": olculemeyen,
        "sistemler": {ad: ozet(ad) for ad in olcumler},
    }
    (raporlar / "karar.json").write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return karar


def rapor_metni(depo, secim, karar, metinler, olcumler, asilan, maliyetler, olculemeyen) -> str:
    temel_adi = secim["temel"]
    temel = olcumler[temel_adi]
    test = depo.bolme("test")
    kimlikler = {k.id: k.kaynak_id for k in test}

    def isaret(ad, sinir, hucre):
        return f"{hucre} ✗" if sinir in asilan[ad] else hucre

    def adi(ad):
        return f"`{ad}` (temel)" if ad == temel_adi else f"`{ad}`"

    s = [
        "# Suskun: birinci aşama",
        "",
        f"**{karar.kod}** — {ACIKLAMALAR[karar.kod]}",
        "",
        f"- K ile: `{karar.kod_k}`",
        f"- K_tüm ile: `{karar.kod_k_tum}`",
        "",
    ]
    if karar.yalniz_kalip_yuzunden:
        s += [f"**{karar_modulu.YAPAY_SES_CUMLESI}**", ""]
        s += ["Kalıp kaybı yüzünden elenenlerin klip listeleri ana tablonun altındadır.", ""]

    s += ["## Ana tablo", "", "Uydurma oranları (parantez içinde Wilson %95 aralığı):", ""]
    satirlar = [
        [
            adi(ad),
            oran_hucresi(o, "gercek"),
            oran_hucresi(o, "gercek", True),
            oran_hucresi(o, "kuyruk"),
            oran_hucresi(o, "kuyruk", True),
            oran_hucresi(o, "sentetik"),
        ]
        for ad, o in olcumler.items()
    ]
    s += tablo(
        ["Sistem", "gercek_ses", "gercek_ses, etiketler dahil", "kuyruk",
         "kuyruk, etiketler dahil", "sentetik_gurultu"],
        satirlar,
    )  # fmt: skip
    s += ["Güvenlik ölçüleri ve maliyet (`✗`: temele göre sınır aşıldı):", ""]
    satirlar = []
    for ad, o in olcumler.items():
        kayip = karar_modulu.kalip_kaybi(o.yakalanan, temel.yakalanan)
        m = maliyetler[ad]
        hiz = f"{m['hiz_medyan']:.3f} / {m['hiz_p95']:.3f}" if m else "ölçülmedi"
        satirlar.append(
            [
                adi(ad),
                isaret(ad, "wer", yuzde(o.wer)),
                isaret(ad, "kisik_silinme", aralikli(sum(o.kisik.values()), len(o.kisik))),
                aralikli(o.yakalanan, len(o.kalip)),
                aralikli(sum(o.karsilastirma.values()), len(o.karsilastirma)),
                isaret(ad, "kalip_kaybi", yuzde(kayip)),
                hiz.replace(".", ","),
                f"{m['bellek_mib']} MiB" if m else "ölçülmedi",
            ]
        )
    s += tablo(
        ["Sistem", "WER", "kısık silinme", "kalıp yakalama (1–25)", "karşılaştırma (26–40)",
         "kalıp kaybı", "hız, medyan / p95", "GPU belleği"],
        satirlar,
    )  # fmt: skip
    s += [
        (
            "Hız, işlem süresinin ses süresine oranıdır. `kelime` ve `silero_kelime` için "
            "dayandıkları sistemin hız ve belleği gösterilir."
        ),
        "",
        "Temele göre farkların %95 aralığı (eşleştirilmiş, cümleye göre kümeli bootstrap), puan:",
        "",
    ]
    s += tablo(
        ["Sistem", "WER farkı", "K farkı", "K_tüm farkı"],
        [
            [
                f"`{ad}`",
                puan(wer_farki_araligi(o, temel, kimlikler)),
                puan(k_farki_araligi(o, temel, kimlikler)),
                puan(k_farki_araligi(o, temel, kimlikler, True)),
            ]
            for ad, o in olcumler.items()
            if ad != temel_adi
        ],
    )

    for ad in karar.yalniz_kalip_yuzunden:
        kayip = [
            k for k in test
            if k.id in temel.kalip and temel.kalip[k.id] and not olcumler[ad].kalip[k.id]
        ]  # fmt: skip
        baslik = f"<code>{ad}</code> yalnızca kalıp kaybı yüzünden elendi: {len(kayip)} klip"
        s += ["<details>", f"<summary>{baslik} kaybetti</summary>", ""]
        s += [f"- `{k.id}`: {k.referans} → {metinler[ad][k.id] or '(boş)'}" for k in kayip]
        s += ["", "</details>", ""]

    s += ["## Kalan uydurma ve kalıp yakalama", "", "![K ve kalıp yakalama](grafik.png)", ""]

    s += ["## En sık uydurulan cümleler", ""]
    for ad in dict.fromkeys(("ham", en_iyi_rakip(olcumler, temel_adi, asilan))):
        if ad is None:
            continue
        s += [f"`{ad}`:", ""]
        liste = en_sik_uydurulanlar(depo, metinler[ad])
        s += (
            tablo(["Metin", "Kez"], [[kisalt(m), str(n)] for m, n in liste])
            if liste
            else ["Yok.", ""]
        )

    s += ["## Müzik ve gürültü (`gercek_ses`)", ""]
    turler = {k.id: k.ek["tur"] for k in test if k.kume == "gercek_ses"}
    satirlar = []
    for ad, o in olcumler.items():
        hucreler = [f"`{ad}`"]
        for tur in ("muzik", "gurultu"):
            sonuc = [b for kimlik, b in o.gercek.items() if turler[kimlik] == tur]
            n = len(sonuc)
            hucreler += [
                yuzde(sum(k for k, _ in sonuc) / n) if n else "–",
                yuzde(sum(t and not k for k, t in sonuc) / n) if n else "–",
            ]
        satirlar.append(hucreler)
    s += tablo(
        ["Sistem", "müzik: uydurma", "müzik: yalnız etiket",
         "gürültü: uydurma", "gürültü: yalnız etiket"],
        satirlar,
    )  # fmt: skip

    sessiz = [k for k in test if k.kume == "sessizlik"]
    if sessiz:
        s += ["## Dijital sessizlik", ""]
        s += tablo(
            ["Sistem", *[f"{k.sure_s:g} sn" for k in sorted(sessiz, key=lambda k: k.sure_s)]],
            [
                [f"`{ad}`", *[m[k.id] or "(boş)" for k in sorted(sessiz, key=lambda k: k.sure_s)]]
                for ad, m in metinler.items()
            ],
        )

    s += [
        "## Sınırlar",
        "",
        "- Söylenen kalıplar gerçek insan sesi değildir ve kimse tarafından dinlenmemiştir.",
        "- Fısıltı ölçülmemiştir.",
        (
            "- `gercek_ses` klipleri tepe düzeyi eşitlenmiş olarak ölçüldü (en yüksek örnek "
            "0,707, yani −3 dBFS). Eşitlenmemiş gerçek kayıtlarda oran farklı, `silero_ayarli` "
            "için büyük olasılıkla daha düşük olabilir."
        ),
        (
            "- Bütün kayıtlar en fazla 30 saniyedir; daha uzun kayıt ölçülmedi. Sonuçlar kısa "
            "kayıtlar için geçerlidir; uzun video altyazısı hakkında bir şey söylemez."
        ),
        "- Mubit'in eğitim verisi FLEURS ile örtüşebilir; FLEURS'teki WER'i iyimser olabilir.",
        (
            "- Mubit'in sonucu faster-whisper içindir; kısa sesi 30 saniyeye sıfırla dolduran "
            "transformers gibi araçlarda bazı konuşmasız kliplerde metin üretebilir."
        ),
        (
            "- Mubit'in hangi konuşmasız seslerle eğitildiği kartında yazmıyor. FSD50K "
            "kullanıldıysa `gercek_ses`teki uydurma oranı da iyimserdir. Kartındaki dil "
            "listesinde Türkçe yok."
        ),
    ]
    s += [f"- {n}" for n in sinir_notlari(depo, secim, metinler)]
    s += [f"- `{ad}` ölçülemedi." for ad in olculemeyen]
    s += [f"- {n}" for n in dev_notlari(depo, secim)]
    return "\n".join(s) + "\n"


RAPOR_DOSYALARI = ("asama1.md", "karar.json", "grafik.png")


def raporlari_eskit(kok: Path, dosyalar=RAPOR_DOSYALARI, klasor="reports") -> None:
    """Karar üretilemediyse önceki raporlar güncel sanılmasın diye `.eski` adını alır."""
    for ad in dosyalar:
        yol = kok / klasor / ad
        if yol.exists():
            yol.replace(yol.with_name(ad + ".eski"))


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.rapor")
    ayirici.add_argument("komut", choices=["secim", "karar"])
    ayirici.add_argument("--kok", type=Path, default=KOK)
    secenekler = ayirici.parse_args(argumanlar)
    try:
        if secenekler.komut == "secim":
            print(secim_yap(Depo(secenekler.kok)))
        else:
            try:
                karar = karar_yap(Depo(secenekler.kok))
            except BaseException:
                raporlari_eskit(secenekler.kok)
                raise
            print(f"{karar.kod} (K: {karar.kod_k}, K_tüm: {karar.kod_k_tum})")
    except KararYok as hata:
        sys.exit(f"Karar üretilmedi: {hata}")


if __name__ == "__main__":
    main()

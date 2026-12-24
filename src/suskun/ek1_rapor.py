"""Ek ölçüm 1: `silero_ayarli` ile `mubit` birlikte (`silero_mubit`), yeni kayıtlarla.

    python -m suskun.ek1_rapor   # reports/ek1.md, reports/ek1.json

Yeni kayıtların sonucu "doğrulama", eski `test` kayıtlarınınki "keşif" diye anılır.
Sınırlar ve yeni klip listelerinin sha256 değerleri `configs/ek1.toml` dosyasındadır.
"""

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path

from suskun.karar import KararYok, kalip_kaybi
from suskun.metin import kelimeler
from suskun.olcum import Olcum, oran_farki_araligi, silindi, wer_farki_araligi, wilson
from suskun.rapor import (
    KOK,
    Depo,
    aralikli,
    kisalt,
    metinleri,
    raporlari_eskit,
    tablo,
    yuzde,
)

SISTEMLER = ("ham", "silero_ayarli", "mubit", "silero_mubit")
YENI, BEDEN, ESKI = "runs/ek1/yeni", "runs/ek1/beden", "runs/ek1/eski"
RAPOR_DOSYALARI = ("ek1.md", "ek1.json")
ILK_CUMLE = (
    "Bu ölçüm birinci aşamanın sonuçları görüldükten sonra tasarlandı ve birinci aşamanın "
    "kararını değiştirmez."
)
TURLER = {"muzik": "müzik", "gurultu": "gürültü"}
# `silero_mubit`in metin yazdığı beden klipleri, metne ve klip künyesine bakılarak elle
# sınıflandı (klipler dinlenmedi). Kimlikler koşuyla uyuşmazsa rapor durur.
BEDEN_SINIFLARI = {
    "taklit": [
        "150231",
        "218410",
        "246190",
        "267427",
        "28209",
        "325459",
        "325461",
        "380121",
        "388774",
        "391296",
        "399660",
        "401332",
        "401334",
        "403675",
        "409197",
        "427699",
        "431599",
        "431610",
        "434790",
        "61577",
    ],
    "etiket": ["157835", "246192"],
    "cumle": ["409246"],
}
SINIRLAR = (  # docs/ek1.md bölüm 9
    (
        "Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Yeni klipler de FSD50K'dan "
        "geldiği için, eğitimde bu kaynağın kullanılmış olma kuşkusu tam kalkmaz."
    ),
    "Klipler dinlenmedi; konuşma içermedikleri etiketlere ve açıklamalara dayanır.",
    (
        "Söylenen kalıplar yine yapay sesle ölçülür. Tasarım belgesinin Ek A'sındaki 25 kalıp tam "
        "kelime dizisi olarak arandığında MediaSpeech'in 2.513 kaydından yalnızca 8'inde, seçilen "
        "500 kayıttan 2'sinde bulundu; bu, oran vermeye yetmez."
    ),
    "30 saniyeden uzun kayıt ve fısıltı ölçülmez.",
    "`silero_mubit`in hızı ve bellek kullanımı ölçülmez.",
    (
        "Uydurma oranlarının yanındaki aralıklar klipleri bağımsız sayar. MediaSpeech "
        "kayıtlarının hangi videodan geldiği de bilinmiyor; bu yüzden WER farkının aralığı "
        "olduğundan dar olabilir."
    ),
    (
        "Yeni kliplerin ikisi, yükleyicileri farklı olsa da eski kliplere çok benziyor ve büyük "
        "olasılıkla aynı kaydın yeniden yüklenmiş halleridir: `music_328666` (eski `music_15752`) "
        "ve `music_255115` (eski `music_256587` ve `music_329110`). Seçim kuralı değiştirilmedi, "
        "ikisi de listede kaldı."
    ),
    (
        "`gercek_ses` ve beden kliplerinin ses düzeyi eşitlendi. Eşitlenmemiş gerçek kayıtlarda "
        "uydurma oranı farklı olabilir; ayrıntısı tasarım belgesinin 11.6 bölümündedir."
    ),
)

RAKIPLER = {"ham": "ham", "ayarli": "silero_ayarli"}  # 2. ve 3. koşulun karşılaştırmaları
GORE = {"ham": "`ham`a", "ayarli": "`silero_ayarli`ya"}
KOSULLAR = {
    "fark": "1a. Uydurma `silero_ayarli`dan en az 1 puan düşük (etiketler hariç)",
    "fark_etiketler_dahil": "1a. Aynısı, etiketler dahil",
    "aralik": "1b. Farkın %95 aralığının üst ucu sıfırın altında (etiketler hariç)",
    "aralik_etiketler_dahil": "1b. Aynısı, etiketler dahil",
    **{f"wer_{k}": f"2. WER, {ad} göre en çok 0,5 puan kötü" for k, ad in GORE.items()},
    **{f"kisik_{k}": f"3a. Kısık silinme, {ad} göre en çok 2 puan kötü" for k, ad in GORE.items()},
    **{f"kalip_{k}": f"3b. Kalıp kaybı, {ad} göre en çok %5" for k, ad in GORE.items()},
}


@dataclass(frozen=True)
class Sinirlar:
    en_az_fark: Fraction
    wer: Fraction
    kisik_silinme: Fraction
    kalip_kaybi: Fraction
    egitim_alt_sinir: Fraction


@dataclass(frozen=True)
class Karar:
    kod: str  # BIRLIKTE_DAHA_IYI veya BIRLIKTE_GEREKMEZ
    tutmayan: tuple[str, ...]  # KOSULLAR anahtarları
    egitim_sorusu: str  # "acik", "kapali" veya iki sayım farklıysa "sahibe_sor"


def ayar_oku(yol: Path) -> tuple[Sinirlar, dict[str, str]]:
    with open(yol, "rb") as dosya:
        veri = tomllib.load(dosya)
    listeler = veri.pop("listeler")
    return Sinirlar(**{ad: Fraction(d) for ad, d in veri.items()}), listeler


def egitim_sorusu(sistem: Olcum, s: Sinirlar) -> str:
    acik = [
        wilson(*sistem.uydurma_sayisi("gercek", tum))[0] > float(s.egitim_alt_sinir)
        for tum in (False, True)
    ]
    if acik[0] != acik[1]:
        return "sahibe_sor"
    return "acik" if acik[0] else "kapali"


def farklar_hesapla(yeni: dict[str, Olcum], eski: dict[str, Olcum], kume_kimligi: dict) -> dict:
    """Koşul başına ölçülen değer: `silero_mubit` − karşılaştırılan (kesir) veya aralık.

    `kume_kimligi` `gercek_ses` klibinde yükleyiciyi, `konusma` klibinde `kaynak_id`yi verir.
    """
    aday, sonuc = yeni["silero_mubit"], {}
    rakip = yeni["silero_ayarli"]
    for tum, ek in ((False, ""), (True, "_etiketler_dahil")):
        sonuc[f"fark{ek}"] = aday.oran("gercek", tum) - rakip.oran("gercek", tum)
        sonuc[f"aralik{ek}"] = oran_farki_araligi(aday, rakip, kume_kimligi, "gercek", tum)
    for k, ad in RAKIPLER.items():
        sm, diger = eski["silero_mubit"], eski[ad]
        if not diger.yakalanan:
            raise KararYok(f"eski {ad} koşusu hiçbir kalıp yakalamadı: kalıp kaybı hesaplanamaz")
        sonuc[f"wer_{k}"] = aday.wer - yeni[ad].wer
        sonuc[f"wer_{k}_aralik"] = wer_farki_araligi(aday, yeni[ad], kume_kimligi)
        sonuc[f"kisik_{k}"] = sm.silinme - diger.silinme
        sonuc[f"kalip_{k}"] = kalip_kaybi(sm.yakalanan, diger.yakalanan)
    return sonuc


def karar_ver(
    yeni: dict[str, Olcum], eski: dict[str, Olcum], kume_kimligi: dict, s: Sinirlar
) -> Karar:
    """Yalnız yeni `gercek_ses` ve `konusma` ile eski `kisik` ve `kalip` sonuçlarını kullanır."""
    d = farklar_hesapla(yeni, eski, kume_kimligi)
    tutar = {}
    for ek in ("", "_etiketler_dahil"):
        tutar[f"fark{ek}"] = -d[f"fark{ek}"] >= s.en_az_fark
        tutar[f"aralik{ek}"] = d[f"aralik{ek}"][1] < 0
    for k in RAKIPLER:
        tutar[f"wer_{k}"] = d[f"wer_{k}"] <= s.wer
        tutar[f"kisik_{k}"] = d[f"kisik_{k}"] <= s.kisik_silinme
        tutar[f"kalip_{k}"] = d[f"kalip_{k}"] <= s.kalip_kaybi
    tutmayan = tuple(ad for ad in KOSULLAR if not tutar[ad])
    return Karar(
        "BIRLIKTE_GEREKMEZ" if tutmayan else "BIRLIKTE_DAHA_IYI",
        tutmayan,
        egitim_sorusu(yeni["silero_mubit"], s),
    )


# --- koşular ---


def depolari_ac(kok: Path, listeler: dict[str, str]) -> dict[str, Depo]:
    """Koşu klasörü başına depo. Yeni listeler `ek1.toml`dakilerle aynı olmalı."""
    depolar = {
        YENI: Depo(kok, "data/ek1", YENI),
        BEDEN: Depo(kok, "data/ek1_beden", BEDEN),
        ESKI: Depo(kok, "data", ESKI),
        "asama1": Depo(kok),
    }
    bulunan = {
        f"{veri}/{kume}": sha
        for veri, depo in (("data/ek1", depolar[YENI]), ("data/ek1_beden", depolar[BEDEN]))
        for kume, sha in depo.sha.items()
    }
    farkli = sorted(
        ad for ad in listeler.keys() | bulunan.keys() if listeler.get(ad) != bulunan.get(ad)
    )
    if farkli:
        raise KararYok(f"klip listesi configs/ek1.toml ile aynı değil: {', '.join(farkli)}")
    return depolar


def yukleyicileri_oku(depolar: dict[str, Depo]) -> dict[str, str]:
    """Yeni `gercek_ses` klibi → yükleyici. Beden dahil hiçbir FSD50K klibinde boş olamaz."""
    sonuc = {}
    for klasor in (YENI, BEDEN):
        klipler = [k for k in depolar[klasor].bolme("test") if k.kume == "gercek_ses"]
        bos = [k.id for k in klipler if not k.ek.get("yukleyici", "").strip()]
        if bos:
            raise KararYok(f"{len(bos)} klipte ek.yukleyici boş, ilki {bos[0]}")
        if klasor == YENI:
            sonuc = {k.id: k.ek["yukleyici"] for k in klipler}
    return sonuc


def kosulari_oku(depolar: dict[str, Depo]) -> tuple[dict, dict, dict, dict]:
    """`(yeni, beden, eski, commitler)`; ilk üçü sistem → klip → `Cikti`.

    Eksik veya yanlış koşuda `KararYok`. `commitler` koşu klasörü → git commit.
    """
    commitler = {}

    def oku(klasor: str, ad: str) -> dict:
        kayit, ciktilar = depolar[klasor].kosu("test", ad)
        commitler[f"{depolar[klasor].cikti}/test/{ad}"] = kayit["git"]["commit"]
        return ciktilar

    yeni = {ad: oku(YENI, ad) for ad in SISTEMLER}
    beden = {ad: oku(BEDEN, ad) for ad in SISTEMLER}
    # İki taraf da aynı `data/manifest` sha256 değerleriyle denetlenir.
    eski = {ad: oku("asama1", ad) for ad in SISTEMLER if ad != "silero_mubit"}
    eski["silero_mubit"] = oku(ESKI, "silero_mubit")
    for adi, grup in (("yeni kayıtlarda", yeni), ("beden seslerinde", beden),
                      ("eski kayıtlarda", eski)):  # fmt: skip
        farkli = [
            kimlik
            for kimlik, c in grup["silero_mubit"].items()
            if c.vad_konusma_s != grup["silero_ayarli"][kimlik].vad_konusma_s
        ]
        if farkli:
            raise KararYok(
                f"{adi} {len(farkli)} klibin vad_konusma_s değeri silero_ayarli ile aynı "
                f"değil, ilki {farkli[0]}"
            )
    return yeni, beden, eski, commitler


# --- rapor ---


def beden_dagilimi(beden: dict) -> str:
    """Elle yapılan sınıflamanın cümlesi; kimlikler koşuyla uyuşmazsa `KararYok`."""
    sinif = {
        ad: [f"gercek_ses/noise_{n}" for n in numaralar]
        for ad, numaralar in BEDEN_SINIFLARI.items()
    }
    elle = {i for liste in sinif.values() for i in liste}
    yazilan = {i for i, c in beden["silero_mubit"].items() if kelimeler(c.metin)}
    if elle != yazilan:
        raise KararYok(
            "beden sınıflaması koşuyla uyuşmuyor: silero_mubit'in metin yazdığı "
            f"{len(yazilan - elle)} klip sınıflanmamış, sınıflanan {len(elle - yazilan)} klipte "
            "metin yok; BEDEN_SINIFLARI elle güncellenmeli"
        )

    def metin(ad, i):
        return f"“{hucre(beden[ad][i].metin)}”"

    etiket = ", ".join(f"`{i.split('/')[1]}` {metin('silero_mubit', i)}" for i in sinif["etiket"])
    cumleler = []
    for i in sinif["cumle"]:
        ham, mubit = metin("ham", i), metin("mubit", i)
        yazmis = f"`ham` ve `mubit` {ham}" if ham == mubit else f"`ham` {ham}, `mubit` {mubit}"
        cumle = f"`{i.split('/')[1]}` {metin('silero_mubit', i)}; {yazmis} yazmış"
        if all(metin(ad, i) != metin("silero_mubit", i) for ad in SISTEMLER[:-1]):
            cumle += ", cümle yalnızca birleşimde çıkıyor"
        cumleler.append(cumle)
    parcalar = [f"{len(sinif['taklit'])} ses taklidi"]
    if sinif["etiket"]:
        parcalar.append(
            f"{len(sinif['etiket'])} ses etiketi ({etiket}; künyelerine göre bunlarda müzik yok)"
        )
    if cumleler:
        parcalar.append(f"{len(cumleler)} söylenmemiş cümle ({'; '.join(cumleler)})")
    return (
        f"`silero_mubit`in metin yazdığı {len(yazilan)} klibin dağılımı: {', '.join(parcalar)}. "
        "Sınıflama metne ve klip künyesine bakılarak elle yapıldı; klipler dinlenmedi."
    )


def buyuk_kayip_cumlesi(klipler: list, ciktilar: dict) -> str:
    """Ortalama WER'in gizlediği klipler: referans kelimelerinin yarısından azı eşleşenler."""
    konusma = [k for k in klipler if k.kume == "konusma"]
    az = {
        ad: sum(silindi(k.referans, c[k.id].metin) for k in konusma) for ad, c in ciktilar.items()
    }
    bos = {ad: sum(not kelimeler(c[k.id].metin) for k in konusma) for ad, c in ciktilar.items()}

    def say(sayilar):
        return ", ".join(f"`{ad}` {n}" for ad, n in sayilar.items())

    return (
        "Ortalama, tek tek kliplerdeki büyük kaybı gizler. Referans kelimelerinin yarısından azı "
        f"eşleşen yeni `konusma` klipleri: {say(az)} ({len(konusma)} klipte). "
        + (
            f"Bunların tümden boş kalanları: {say(bos)}."
            if any(bos.values())
            else "Tümden boş kalan konuşma klibi yok."
        )
    )


def wer_notu(degerler: dict, sinir: Fraction) -> str | None:
    """2. koşul nokta tahminiyle tutsa da aralık sınırı aşıyorsa bunu söyler."""
    asan = sum(degerler[f"wer_{k}_aralik"][1] > float(sinir) for k in RAKIPLER)
    if not asan:
        return None
    kac = "iki karşılaştırmada da" if asan == len(RAKIPLER) else f"{asan} karşılaştırmada"
    puanla = f"{float(sinir) * 100:g}".replace(".", ",")
    return (
        f"2. koşul nokta tahminine bakar. Aralığın üst ucu {kac} {puanla} puanı aştığı için "
        "WER'in bozulmadığı kanıtlanmış değildir."
    )


def ek1_yap(kok: Path) -> Karar:
    s, listeler = ayar_oku(kok / "configs" / "ek1.toml")
    depolar = depolari_ac(kok, listeler)
    yukleyiciler = yukleyicileri_oku(depolar)
    yeni, beden, eski, commitler = kosulari_oku(depolar)
    yeni_o = {ad: depolar[YENI].olc("test", metinleri(c)) for ad, c in yeni.items()}
    eski_o = {ad: depolar[ESKI].olc("test", metinleri(c)) for ad, c in eski.items()}
    kimlikler = {k.id: k.kaynak_id for k in depolar[YENI].bolme("test")} | yukleyiciler
    karar = karar_ver(yeni_o, eski_o, kimlikler, s)
    degerler = farklar_hesapla(yeni_o, eski_o, kimlikler)
    beden_metinli = {
        ad: [k for k, x in sorted(c.items()) if kelimeler(x.metin)] for ad, c in beden.items()
    }
    turler = {k.id: k.ek["tur"] for k in depolar[YENI].bolme("test") if k.kume == "gercek_ses"}

    def sayim(sonuclar, tum: bool) -> dict:
        return {"uydurma": sum(x[tum] for x in sonuclar), "klip": len(sonuclar)}

    def ozet(o: Olcum, kumeler) -> dict:
        veri = {}
        for kume in kumeler:
            for tum, ek in ((False, ""), (True, "_etiketler_dahil")):
                veri[f"{kume}{ek}"] = sayim(getattr(o, kume).values(), tum)
        return veri | {"wer": float(o.wer)}

    veri = asdict(karar) | {
        "degerler": {
            ad: list(d) if isinstance(d, tuple) else float(d) for ad, d in degerler.items()
        },
        "dogrulama": {
            ad: ozet(o, ("gercek",))
            | {
                tur: sayim([x for i, x in o.gercek.items() if turler[i] == tur], False)
                for tur in TURLER
            }
            for ad, o in yeni_o.items()
        },
        "kesif": {
            ad: ozet(o, ("gercek", "kuyruk", "sentetik"))
            | {
                "kisik_silinen": sum(o.kisik.values()),
                "kisik_klip": len(o.kisik),
                "kalip_yakalanan": o.yakalanan,
                "kalip_klip": len(o.kalip),
            }
            for ad, o in eski_o.items()
        },
        "beden_metinli_klip": {ad: len(k) for ad, k in beden_metinli.items()},
        "kosu_commitleri": commitler,
    }
    raporlar = kok / "reports"
    raporlar.mkdir(exist_ok=True)
    metin = rapor_metni(
        depolar, s, karar, degerler, yeni, beden, beden_metinli, yeni_o, eski_o, commitler
    )
    (raporlar / "ek1.md").write_text(metin, encoding="utf-8", newline="\n")
    (raporlar / "ek1.json").write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return karar


def hucre(metin: str) -> str:
    return kisalt(" ".join(metin.split())) or "(boş)"


def ikili(deger) -> str:
    """Puan, iki ondalık ve işaretli; aralıkta iki ucu."""
    uclar = deger if isinstance(deger, tuple) else (deger,)
    return " … ".join(f"{float(d) * 100:+.2f}".replace(".", ",") for d in uclar)


def rapor_metni(
    depolar, sinirlar, karar, degerler, yeni, beden, beden_metinli, yeni_o, eski_o, commitler
) -> str:
    aday, rakip = yeni_o["silero_mubit"], yeni_o["silero_ayarli"]
    turler = {k.id: k.ek["tur"] for k in depolar[YENI].bolme("test") if k.kume == "gercek_ses"}

    def oran(o, kume="gercek", tum=False):
        return aralikli(*o.uydurma_sayisi(kume, tum))

    def tur_orani(o, tur, tum):
        sonuc = [x[tum] for i, x in o.gercek.items() if turler[i] == tur]
        return aralikli(sum(sonuc), len(sonuc))

    def sonuc(ad):
        return "tutmuyor" if ad in karar.tutmayan else "tutuyor"

    s = ["# Ek ölçüm: iki hazır çözüm birlikte", "", ILK_CUMLE, ""]
    if karar.tutmayan:
        s += [f"**{karar.kod}**: en az bir koşul tutmadı, tavsiye `silero_ayarli` olarak kalır."]
    else:
        s += [
            f"**{karar.kod}**: üç koşul da tuttu; `silero_mubit`, `silero_ayarli`dan az uyduruyor."
        ]
    s += ["", "`silero_mubit`: `silero_ayarli`nın VAD'ı ile `mubit` modeli.", ""]

    s += [
        "## Doğrulama: yeni kayıtlar",
        "",
        "`gercek_ses` uydurma oranları (parantez içinde Wilson %95 aralığı) ve `konusma` WER'i.",
        "",
    ]
    for tum, baslik in ((False, "Etiketler hariç:"), (True, "Etiketler dahil:")):
        s += [baslik, ""]
        s += tablo(
            ["Sistem", *TURLER.values(), "toplam", "WER"],
            [
                [
                    f"`{ad}`",
                    *[tur_orani(o, tur, tum) for tur in TURLER],
                    oran(o, tum=tum),
                    yuzde(o.wer),
                ]
                for ad, o in yeni_o.items()
            ],
        )
    s += [
        (
            "Metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümlenin ortasında kesilir. WER "
            "bu yüzden olduğundan yüksek görünür; yalnızca sistemler arasındaki fark yorumlanır."
        ),
        "",
        (
            f"`silero_ayarli` uydurma oranı: yeni kayıtlarda {oran(rakip)}, eski kayıtlarda "
            f"(keşif) {oran(eski_o['silero_ayarli'])}. Yeni oran için %5 sınırı yeniden sınanmaz."
        ),
        "",
        "## Koşullar",
        "",
    ]

    olculen = {}
    for ek in ("", "_etiketler_dahil"):
        olculen[f"fark{ek}"] = f"fark {ikili(degerler[f'fark{ek}'])} puan"
        olculen[f"aralik{ek}"] = f"%95 aralık {ikili(degerler[f'aralik{ek}'])} puan"
    for k in RAKIPLER:
        olculen[f"wer_{k}"] = (
            f"fark {ikili(degerler[f'wer_{k}'])} puan, "
            f"%95 aralık {ikili(degerler[f'wer_{k}_aralik'])}"
        )
        olculen[f"kisik_{k}"] = f"fark {ikili(degerler[f'kisik_{k}'])} puan (keşif)"
        kayip = f"{float(degerler[f'kalip_{k}']) * 100:.2f}".replace(".", ",")
        olculen[f"kalip_{k}"] = f"kayıp %{kayip} (keşif)"
    s += tablo(
        ["Koşul", "ölçülen", "sonuç"],
        [[metin, olculen[ad], sonuc(ad)] for ad, metin in KOSULLAR.items()],
    )
    if notu := wer_notu(degerler, sinirlar.wer):
        s += [notu, ""]
    s += [buyuk_kayip_cumlesi(depolar[YENI].bolme("test"), yeni), ""]

    k, n = aday.uydurma_sayisi("gercek")
    k_tum = aday.uydurma_sayisi("gercek", True)[0]
    soru = {
        "acik": "**Eğitim sorusu yeniden açılıyor.**",
        "kapali": "Eğitim sorusu yeniden açılmıyor.",
        "sahibe_sor": "**Eğitim sorusu için iki sayım farklı sonuç veriyor; proje sahibi seçer.**",
    }[karar.egitim_sorusu]
    s += [
        (
            f"{soru} Ölçüt, `silero_mubit`in yeni kayıtlardaki uydurma oranının %95 alt sınırının "
            f"%5'i aşmasıdır: etiketler hariç {k}/{n} (alt sınır {yuzde(wilson(k, n)[0])}), "
            f"etiketler dahil {k_tum}/{n} (alt sınır {yuzde(wilson(k_tum, n)[0])}). "
            f"Üst sınır: etiketler hariç {yuzde(wilson(k, n)[1])}, etiketler dahil "
            f"{yuzde(wilson(k_tum, n)[1])}."
        ),
        "",
    ]
    if karar.egitim_sorusu != "acik":
        s += ["Sorunun açılmaması, eğitimin gereksiz olduğunu göstermez.", ""]

    n_beden = len(depolar[BEDEN].bolme("test"))
    s += [
        "## Beden sesleri (karara girmez)",
        "",
        (
            "Öksürük, nefes, gülme gibi sesler. Ses taklidini (Ha ha ha, Öhö öhö) yazıya dökmek "
            "uydurma cümle sayılmaz; tabloda söylenmemiş cümleler de var."
        ),
        "",
        beden_dagilimi(beden),
        "",
    ]
    s += tablo(
        ["Sistem", "metin üretilen klip"],
        [[f"`{ad}`", f"{len(x)}/{n_beden}"] for ad, x in beden_metinli.items()],
    )
    kimlikler = sorted({i for liste in beden_metinli.values() for i in liste})
    if kimlikler:
        s += tablo(
            ["Klip", *[f"`{ad}`" for ad in SISTEMLER]],
            [[f"`{i}`", *[hucre(beden[ad][i].metin) for ad in SISTEMLER]] for i in kimlikler],
        )

    s += [
        "## Keşif: eski test kayıtları",
        "",
        "Bu kayıtlar birinci aşamada görülmüştü; sayılar özet ve paylaşım için kullanılmaz.",
        "",
    ]
    s += tablo(
        ["Sistem", "gercek_ses", "gercek_ses, etiketler dahil", "kuyruk",
         "kuyruk, etiketler dahil", "sentetik_gurultu"],
        [
            [f"`{ad}`", oran(o), oran(o, tum=True), oran(o, "kuyruk"),
             oran(o, "kuyruk", True), oran(o, "sentetik")]
            for ad, o in eski_o.items()
        ],
    )  # fmt: skip
    ham_eski = eski_o["ham"]
    s += tablo(
        ["Sistem", "WER", "kısık silinme", "kalıp yakalama (1–25)", "kalıp kaybı"],
        [
            [
                f"`{ad}`",
                yuzde(o.wer),
                aralikli(sum(o.kisik.values()), len(o.kisik)),
                aralikli(o.yakalanan, len(o.kalip)),
                yuzde(kalip_kaybi(o.yakalanan, ham_eski.yakalanan)),
            ]
            for ad, o in eski_o.items()
        ],
    )

    s += ["## Kalan hatalar", ""]
    s += ["`silero_mubit`in boş bırakmadığı yeni `gercek_ses` klipleri:", ""]
    dolu = [
        [f"`{i}`", TURLER[turler[i]], hucre(c.metin)]
        for i, c in sorted(yeni["silero_mubit"].items())
        if i in turler and kelimeler(c.metin)
    ]
    s += tablo(["Klip", "tür", "metin"], dolu) if dolu else ["Yok.", ""]

    s += ["## Koşu kaydı", ""]
    s += tablo(["Koşu", "git commit"], [[f"`{ad}`", f"`{c}`"] for ad, c in commitler.items()])

    s += ["## Sınırlar", "", *[f"- {x}" for x in SINIRLAR]]
    return "\n".join(s) + "\n"


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.ek1_rapor")
    ayirici.add_argument("--kok", type=Path, default=KOK)
    kok = ayirici.parse_args(argumanlar).kok
    try:
        try:
            karar = ek1_yap(kok)
        except BaseException:
            raporlari_eskit(kok, RAPOR_DOSYALARI)
            raise
    except KararYok as hata:
        sys.exit(f"Karar üretilmedi: {hata}")
    print(f"{karar.kod} (tutmayan: {', '.join(karar.tutmayan) or 'yok'}; "
          f"eğitim sorusu: {karar.egitim_sorusu})")  # fmt: skip


if __name__ == "__main__":
    main()

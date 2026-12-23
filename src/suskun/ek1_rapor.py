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
from suskun.olcum import Olcum, oran_farki_araligi, wer_farki_araligi, wilson
from suskun.rapor import (
    KOK,
    Depo,
    aralikli,
    kisalt,
    metinleri,
    puan,
    raporlari_eskit,
    tablo,
    yuzde,
)

SISTEMLER = ("ham", "silero_ayarli", "mubit", "silero_mubit")
ESKI_SISTEMLER = ("ham", "silero_ayarli", "silero_mubit")
YENI, BEDEN, ESKI = "runs/ek1/yeni", "runs/ek1/beden", "runs/ek1/eski"
RAPOR_DOSYALARI = ("ek1.md", "ek1.json")
ILK_CUMLE = (
    "Bu ölçüm birinci aşamanın sonuçları görüldükten sonra tasarlandı ve birinci aşamanın "
    "kararını değiştirmez."
)
TURLER = {"muzik": "müzik", "gurultu": "gürültü"}
SINIRLAR = (  # docs/ek1.md bölüm 9
    (
        "Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Yeni klipler de FSD50K'dan "
        "geldiği için, eğitimde bu kaynağın kullanılmış olma kuşkusu tam kalkmaz."
    ),
    "Klipler dinlenmedi; konuşma içermedikleri etiketlere ve açıklamalara dayanır.",
    (
        "Söylenen kalıplar yine yapay sesle ölçülür. MediaSpeech'in 2.513 kaydından yalnızca 18'inde "
        "böyle bir kalıp geçiyor, bu da oran vermeye yetmez."
    ),
    "30 saniyeden uzun kayıt ve fısıltı ölçülmez.",
    "`silero_mubit`in hızı ve bellek kullanımı ölçülmez.",
)

KOSULLAR = {
    "uydurma": "1. Yeni `gercek_ses`te uydurma `silero_ayarli`dan düşük (etiketler hariç)",
    "uydurma_etiketler_dahil": "1. Aynısı, etiketler dahil",
    "wer": "2. Yeni `konusma`da WER, `ham`a göre en çok 0,5 puan kötü",
    "kisik_silinme": "3. Eski kayıtlarda kısık silinme, `ham`a göre en çok 2 puan kötü",
    "kalip_kaybi": "3. Eski kayıtlarda kalıp kaybı, `ham`a göre en çok %5",
}


@dataclass(frozen=True)
class Sinirlar:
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


def karar_ver(
    yeni: dict[str, Olcum], eski: dict[str, Olcum], kume_kimligi: dict, s: Sinirlar
) -> Karar:
    """Yalnız yeni `gercek_ses` ve `konusma` ile eski `kisik` ve `kalip` sonuçlarını kullanır."""
    aday, rakip = yeni["silero_mubit"], yeni["silero_ayarli"]
    tutmayan = []
    for ad, tum in (("uydurma", False), ("uydurma_etiketler_dahil", True)):
        ust = oran_farki_araligi(aday, rakip, kume_kimligi, "gercek", tum)[1]
        if not (aday.oran("gercek", tum) < rakip.oran("gercek", tum) and ust < 0):
            tutmayan.append(ad)
    if aday.wer - yeni["ham"].wer > s.wer:
        tutmayan.append("wer")
    sm, ham = eski["silero_mubit"], eski["ham"]
    if not ham.yakalanan:
        raise KararYok("eski ham koşusu hiçbir kalıp yakalamadı: kalıp kaybı hesaplanamaz")
    if sm.silinme - ham.silinme > s.kisik_silinme:
        tutmayan.append("kisik_silinme")
    if kalip_kaybi(sm.yakalanan, ham.yakalanan) > s.kalip_kaybi:
        tutmayan.append("kalip_kaybi")
    return Karar(
        "BIRLIKTE_GEREKMEZ" if tutmayan else "BIRLIKTE_DAHA_IYI",
        tuple(tutmayan),
        egitim_sorusu(aday, s),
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


def kosulari_oku(depolar: dict[str, Depo]) -> tuple[dict, dict, dict]:
    """`(yeni, beden, eski)`: sistem → klip → `Cikti`. Eksik veya yanlış koşuda `KararYok`."""
    yeni = {ad: depolar[YENI].kosu("test", ad)[1] for ad in SISTEMLER}
    beden = {ad: depolar[BEDEN].kosu("test", ad)[1] for ad in SISTEMLER}
    # İki taraf da aynı `data/manifest` sha256 değerleriyle denetlenir.
    eski = {ad: depolar["asama1"].kosu("test", ad)[1] for ad in ("ham", "silero_ayarli")}
    eski["silero_mubit"] = depolar[ESKI].kosu("test", "silero_mubit")[1]
    farkli = [
        kimlik
        for kimlik, c in eski["silero_mubit"].items()
        if c.vad_konusma_s != eski["silero_ayarli"][kimlik].vad_konusma_s
    ]
    if farkli:
        raise KararYok(
            f"eski kayıtlarda {len(farkli)} klibin vad_konusma_s değeri silero_ayarli ile "
            f"aynı değil, ilki {farkli[0]}"
        )
    return yeni, beden, eski


# --- rapor ---


def ek1_yap(kok: Path) -> Karar:
    s, listeler = ayar_oku(kok / "configs" / "ek1.toml")
    depolar = depolari_ac(kok, listeler)
    yeni, beden, eski = kosulari_oku(depolar)
    yeni_o = {ad: depolar[YENI].olc("test", metinleri(c)) for ad, c in yeni.items()}
    eski_o = {ad: depolar[ESKI].olc("test", metinleri(c)) for ad, c in eski.items()}
    kimlikler = {k.id: k.kaynak_id for k in depolar[YENI].bolme("test")}
    karar = karar_ver(yeni_o, eski_o, kimlikler, s)

    farklar = {
        "uydurma": oran_farki_araligi(
            yeni_o["silero_mubit"], yeni_o["silero_ayarli"], kimlikler, "gercek"
        ),
        "uydurma_etiketler_dahil": oran_farki_araligi(
            yeni_o["silero_mubit"], yeni_o["silero_ayarli"], kimlikler, "gercek", True
        ),
        "wer": wer_farki_araligi(yeni_o["silero_mubit"], yeni_o["ham"], kimlikler),
    }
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

    sm, ham = eski_o["silero_mubit"], eski_o["ham"]
    degerler = {
        "wer_farki": float(yeni_o["silero_mubit"].wer - yeni_o["ham"].wer),
        "kisik_silinme_farki": float(sm.silinme - ham.silinme),
        "kalip_kaybi": float(kalip_kaybi(sm.yakalanan, ham.yakalanan)),
    }
    veri = (
        asdict(karar)
        | degerler
        | {
            "fark_araligi": farklar,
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
        }
    )
    raporlar = kok / "reports"
    raporlar.mkdir(exist_ok=True)
    metin = rapor_metni(
        depolar, karar, degerler, farklar, yeni, beden, beden_metinli, yeni_o, eski_o
    )
    (raporlar / "ek1.md").write_text(metin, encoding="utf-8", newline="\n")
    (raporlar / "ek1.json").write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return karar


def hucre(metin: str) -> str:
    return kisalt(" ".join(metin.split())) or "(boş)"


def rapor_metni(
    depolar, karar, degerler, farklar, yeni, beden, beden_metinli, yeni_o, eski_o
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
            "Konuşma metinlerinde sayılar yazıyla geçtiği için WER'in kendisi yüksek çıkar; "
            "yalnız `ham`a göre fark yorumlanır."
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

    def fark(ad):
        nokta = float(aday.oran("gercek", ad != "uydurma") - rakip.oran("gercek", ad != "uydurma"))
        return f"fark {puan((nokta,))} puan, %95 aralık {puan(farklar[ad])}"

    olculen = {
        "uydurma": fark("uydurma"),
        "uydurma_etiketler_dahil": fark("uydurma_etiketler_dahil"),
        "wer": f"fark {puan((degerler['wer_farki'],))} puan, %95 aralık {puan(farklar['wer'])}",
        "kisik_silinme": f"fark {puan((degerler['kisik_silinme_farki'],))} puan (keşif)",
        "kalip_kaybi": f"kayıp {yuzde(degerler['kalip_kaybi'])} (keşif)",
    }
    s += tablo(
        ["Koşul", "ölçülen", "sonuç"],
        [[metin, olculen[ad], sonuc(ad)] for ad, metin in KOSULLAR.items()],
    )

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
            f"etiketler dahil {k_tum}/{n} (alt sınır {yuzde(wilson(k_tum, n)[0])})."
        ),
        "",
    ]

    n_beden = len(depolar[BEDEN].bolme("test"))
    s += [
        "## Beden sesleri (karara girmez)",
        "",
        "Öksürük, nefes, gülme gibi sesler. Bunları yazıya dökmek uydurma cümle sayılmaz.",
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

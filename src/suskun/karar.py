"""Güvenlik sınırları ve karar kuralı (docs/tasarim.md bölüm 5, B3)."""

import tomllib
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from suskun.olcum import Olcum, wilson

KODLAR = ("SORUN_KUCUK", "RAKIP_COZUYOR", "RAKIP_YAKIN", "DEVAM")
SAHIBE_SOR = "SAHIBE_SOR"
YAPAY_SES_CUMLESI = "Bu sonuç yapay kalıp seslerine dayanıyor."


class KararYok(RuntimeError):
    """Koşullar sağlanmadığı için karar üretilmedi."""


@dataclass(frozen=True)
class Sinirlar:
    sorun_kucuk_k: Fraction
    rakip_ust_sinir: Fraction
    rakip_azaltma: Fraction
    kalip_gecerlilik: Fraction
    wer: Fraction
    kisik_silinme: Fraction
    kalip_kaybi: Fraction


def sinirlari_oku(yol: Path) -> Sinirlar:
    with open(yol, "rb") as dosya:
        veri = tomllib.load(dosya)
    veri |= veri.pop("guvenlik")
    return Sinirlar(**{ad: Fraction(deger) for ad, deger in veri.items()})


def kalip_kaybi(sistem: int, temel: int) -> Fraction:
    """Yalnız 1-25 sayılır; sistem temelden çok yakalarsa kayıp eksidir."""
    return 1 - Fraction(sistem, temel)


def asilan_sinirlar(sistem: Olcum, temel: Olcum, s: Sinirlar) -> list[str]:
    """Boş liste: sistem güvenli. `dev`'de kalıp yoksa (yedek motor) o sınır atlanır."""
    if temel.kalip and not temel.yakalanan:
        raise KararYok(
            f"temel {len(temel.kalip)} kalıp klibinin hiçbirini yakalamadı: kalıp kaybı "
            "hesaplanamaz. Kalıp seslerini ve temel koşuyu denetleyin."
        )
    asilan = []
    if sistem.wer - temel.wer > s.wer:
        asilan.append("wer")
    if sistem.silinme - temel.silinme > s.kisik_silinme:
        asilan.append("kisik_silinme")
    if temel.kalip and kalip_kaybi(sistem.yakalanan, temel.yakalanan) > s.kalip_kaybi:
        asilan.append("kalip_kaybi")
    return asilan


@dataclass(frozen=True)
class Rakip:
    ad: str
    k: Fraction
    ust_gercek: float
    ust_kuyruk: float
    asilan: tuple[str, ...]


def rakip(ad: str, sistem: Olcum, temel: Olcum, s: Sinirlar, tum: bool) -> Rakip:
    ust = [wilson(*sistem.uydurma_sayisi(kume, tum))[1] for kume in ("gercek", "kuyruk")]
    return Rakip(ad, sistem.k(tum), *ust, tuple(asilan_sinirlar(sistem, temel, s)))


def cozuyor(r: Rakip, s: Sinirlar) -> bool:
    return max(r.ust_gercek, r.ust_kuyruk) <= float(s.rakip_ust_sinir)


def yaklasiyor(r: Rakip, temel_k: Fraction, s: Sinirlar) -> bool:
    return r.k <= temel_k * (1 - s.rakip_azaltma)


def kod(temel_k: Fraction, rakipler: list[Rakip], s: Sinirlar) -> str:
    """Kurallar yukarıdan aşağı denenir, ilk tutan geçerlidir."""
    if temel_k < s.sorun_kucuk_k:
        return "SORUN_KUCUK"
    guvenli = [r for r in rakipler if not r.asilan]
    if any(cozuyor(r, s) for r in guvenli):
        return "RAKIP_COZUYOR"
    if any(yaklasiyor(r, temel_k, s) for r in guvenli):
        return "RAKIP_YAKIN"
    return "DEVAM"


@dataclass(frozen=True)
class Karar:
    kod: str  # KODLAR'dan biri ya da SAHIBE_SOR
    kod_k: str
    kod_k_tum: str
    yalniz_kalip_yuzunden: tuple[str, ...]  # uydurma şartını sağlayıp bu yüzden elenenler


def karar_ver(temel: Olcum, rakipler: dict[str, Olcum], s: Sinirlar) -> Karar:
    if not temel.kalip or Fraction(temel.yakalanan, len(temel.kalip)) < s.kalip_gecerlilik:
        raise KararYok(
            f"kalip geçersiz: temel {len(temel.kalip)} kalıp klibinin {temel.yakalanan} tanesini "
            f"yakaladı, en az {s.kalip_gecerlilik} oranı gerekli. A5'in yedek motoruna geçin."
        )
    kodlar, kalipla_elenen = [], []
    for tum in (False, True):
        liste = [rakip(ad, o, temel, s, tum) for ad, o in rakipler.items()]
        kodlar.append(kod(temel.k(tum), liste, s))
        kalipla_elenen += [
            r.ad
            for r in liste
            if r.asilan == ("kalip_kaybi",) and (cozuyor(r, s) or yaklasiyor(r, temel.k(tum), s))
        ]
    return Karar(
        kodlar[0] if kodlar[0] == kodlar[1] else SAHIBE_SOR,
        *kodlar,
        tuple(dict.fromkeys(kalipla_elenen)),
    )

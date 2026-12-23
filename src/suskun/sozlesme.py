"""Ortak sözleşme (docs/tasarim.md bölüm 6): klip listesi ve sistem çıktısı.

Kayıtlar kurulurken doğrulanır; geçersiz kayıt `SozlesmeHatasi` verir.
Dosyalar JSONL'dir: UTF-8, satır sonu LF, alan sırası sabit (aynı kayıtlar aynı baytlar).
"""

import json
import math
import os
from collections.abc import Iterable
from dataclasses import asdict, dataclass, fields
from pathlib import Path, PurePosixPath, PureWindowsPath

KUMELER = (
    "gercek_ses",
    "kuyruk",
    "sentetik_gurultu",
    "sessizlik",
    "konusma",
    "kisik",
    "kalip",
)
KONUSMASIZ_KUMELER = ("gercek_ses", "sentetik_gurultu", "sessizlik")
BOLMELER = ("dev", "test")
EN_UZUN_SURE_S = 30.0
# `gercek_ses` kliplerinde `kaynak` bu değerdir; `kaynak_id` FSD50K kimliğidir.
KAYNAK_FSD50K = "fsd50k"


class SozlesmeHatasi(ValueError):
    pass


def _sart(kosul: bool, mesaj: str) -> None:
    if not kosul:
        raise SozlesmeHatasi(mesaj)


def _metin(deger, ad: str, bos_olabilir: bool = False) -> None:
    _sart(isinstance(deger, str), f"{ad}: metin olmalı, gelen {deger!r}")
    _sart(bos_olabilir or deger != "", f"{ad}: boş olamaz")


def _sayi(deger, ad: str) -> None:
    gecerli = isinstance(deger, int | float) and not isinstance(deger, bool)
    _sart(gecerli and math.isfinite(deger), f"{ad}: sonlu sayı olmalı, gelen {deger!r}")


def _tamsayi(deger, ad: str) -> None:
    _sart(type(deger) is int, f"{ad}: tam sayı olmalı, gelen {deger!r}")


def _kimlik_listesi(deger, ad: str) -> None:
    _sart(isinstance(deger, list) and len(deger) > 0, f"{ad}: boş olmayan liste olmalı")
    for oge in deger:
        _metin(oge, ad)


# `ek` içinde izin verilen adlar ve türleri. Olmayan ad yazılmaz.
EK_ALANLARI = {
    "tur": _metin,
    "dbfs": _sayi,
    "snr_db": _sayi,
    "tohum": _tamsayi,
    "konusmaci": _metin,
    "ebeveyn": _kimlik_listesi,
    "konusma_bitis_s": _sayi,
    "motor": _metin,
    "cumle_no": _tamsayi,
}


def _alanlar_tam(sinif, veri) -> None:
    _sart(isinstance(veri, dict), f"{sinif.__name__}: nesne olmalı")
    beklenen = {alan.name for alan in fields(sinif)}
    eksik, fazla = beklenen - veri.keys(), veri.keys() - beklenen
    _sart(not eksik, f"{sinif.__name__}: eksik alan {sorted(eksik)}")
    _sart(not fazla, f"{sinif.__name__}: fazla alan {sorted(fazla)}")


@dataclass(frozen=True)
class Klip:
    id: str
    yol: str  # data/ klasörüne göre, "/" ayraçlı
    kume: str
    bolme: str
    sure_s: float
    referans: str
    kaynak: str
    kaynak_id: str
    lisans: str
    ek: dict

    def __post_init__(self):
        for ad in ("id", "yol", "kume", "bolme", "kaynak", "kaynak_id", "lisans"):
            _metin(getattr(self, ad), ad)
        _metin(self.referans, "referans", bos_olabilir=True)
        _sart(self.kume in KUMELER, f"kume: bilinmeyen {self.kume!r}")
        _sart(self.bolme in BOLMELER, f"bolme: 'dev' veya 'test' olmalı, gelen {self.bolme!r}")
        _sart(
            self.id.startswith(f"{self.kume}/") and len(self.id) > len(self.kume) + 1,
            f"id: '{self.kume}/<ad>' biçiminde olmalı, gelen {self.id!r}",
        )
        _sart(
            "\\" not in self.yol
            and not PurePosixPath(self.yol).is_absolute()
            and not PureWindowsPath(self.yol).drive,
            f"yol: data/ klasörüne göre, '/' ayraçlı olmalı, gelen {self.yol!r}",
        )
        _sayi(self.sure_s, "sure_s")
        _sart(0 < self.sure_s <= EN_UZUN_SURE_S, f"sure_s: (0, 30] olmalı, gelen {self.sure_s}")
        if self.kume in KONUSMASIZ_KUMELER:
            _sart(self.referans == "", f"referans: {self.kume} konuşmasızdır, boş olmalı")
        _sart(isinstance(self.ek, dict), "ek: nesne olmalı")
        for ad, deger in self.ek.items():
            _sart(ad in EK_ALANLARI, f"ek: bilinmeyen ad {ad!r}")
            EK_ALANLARI[ad](deger, f"ek.{ad}")

    @classmethod
    def sozlukten(cls, veri: dict) -> "Klip":
        _alanlar_tam(cls, veri)
        return cls(**veri)


@dataclass(frozen=True)
class Bolut:
    bas: float
    son: float
    metin: str
    no_speech_prob: float
    avg_logprob: float

    def __post_init__(self):
        for ad in ("bas", "son", "no_speech_prob", "avg_logprob"):
            _sayi(getattr(self, ad), f"bolut.{ad}")
        _metin(self.metin, "bolut.metin", bos_olabilir=True)

    @classmethod
    def sozlukten(cls, veri: dict) -> "Bolut":
        _alanlar_tam(cls, veri)
        return cls(**veri)


@dataclass(frozen=True)
class Cikti:
    id: str
    sistem: str
    metin: str
    bolutler: list[Bolut]
    gecikme_ms: float
    vad_konusma_s: float | None
    hata: str | None

    def __post_init__(self):
        _metin(self.id, "id")
        _metin(self.sistem, "sistem")
        _metin(self.metin, "metin", bos_olabilir=True)
        _sart(
            isinstance(self.bolutler, list) and all(isinstance(b, Bolut) for b in self.bolutler),
            "bolutler: Bolut listesi olmalı",
        )
        _sayi(self.gecikme_ms, "gecikme_ms")
        _sart(self.gecikme_ms >= 0, "gecikme_ms: negatif olamaz")
        if self.vad_konusma_s is not None:
            _sayi(self.vad_konusma_s, "vad_konusma_s")
            _sart(self.vad_konusma_s >= 0, "vad_konusma_s: negatif olamaz")
        if self.hata is not None:
            _metin(self.hata, "hata")

    @classmethod
    def sozlukten(cls, veri: dict) -> "Cikti":
        _alanlar_tam(cls, veri)
        _sart(isinstance(veri["bolutler"], list), "bolutler: liste olmalı")
        return cls(**{**veri, "bolutler": [Bolut.sozlukten(b) for b in veri["bolutler"]]})


def _benzersiz(kayitlar: list) -> None:
    gorulen = set()
    for kayit in kayitlar:
        _sart(kayit.id not in gorulen, f"id iki kez geçiyor: {kayit.id!r}")
        gorulen.add(kayit.id)


def _oku(sinif, yol: str | os.PathLike) -> list:
    kayitlar = []
    with open(yol, encoding="utf-8") as dosya:
        for no, satir in enumerate(dosya, 1):
            if not satir.strip():
                continue
            try:
                kayitlar.append(sinif.sozlukten(json.loads(satir)))
            except (json.JSONDecodeError, SozlesmeHatasi) as hata:
                raise SozlesmeHatasi(f"{yol}:{no}: {hata}") from hata
    _benzersiz(kayitlar)
    return kayitlar


def _yaz(sinif, yol: str | os.PathLike, kayitlar: Iterable) -> None:
    kayitlar = list(kayitlar)
    _sart(all(isinstance(k, sinif) for k in kayitlar), f"yalnız {sinif.__name__} yazılır")
    _benzersiz(kayitlar)
    satirlar = [json.dumps(asdict(k), ensure_ascii=False, allow_nan=False) + "\n" for k in kayitlar]
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text("".join(satirlar), encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


def klipleri_oku(yol: str | os.PathLike) -> list[Klip]:
    return _oku(Klip, yol)


def klipleri_yaz(yol: str | os.PathLike, klipler: Iterable[Klip]) -> None:
    _yaz(Klip, yol, klipler)


def ciktilari_oku(yol: str | os.PathLike) -> list[Cikti]:
    return _oku(Cikti, yol)


def ciktilari_yaz(yol: str | os.PathLike, ciktilar: Iterable[Cikti]) -> None:
    _yaz(Cikti, yol, ciktilar)


def bolmeleri_dogrula(klipler: Iterable[Klip]) -> None:
    """Bütün klip listeleri birlikte verilir; `dev` ile `test` arasında sızıntı arar.

    - Aynı FSD50K kimliği ve `kalip`ta aynı ses iki bölmede birden olamaz.
    - Türetilen klip (`ek.ebeveyn`) kaynaklarıyla aynı bölmededir.
    """
    klipler = list(klipler)
    _benzersiz(klipler)
    hepsi = {k.id: k for k in klipler}
    gorulen: dict[tuple[str, str], str] = {}
    for klip in klipler:
        anahtarlar = []
        if klip.kaynak == KAYNAK_FSD50K:
            anahtarlar.append(("FSD50K kimliği", klip.kaynak_id))
        if klip.kume == "kalip" and "konusmaci" in klip.ek:
            anahtarlar.append(("kalip sesi", klip.ek["konusmaci"]))
        for anahtar in anahtarlar:
            onceki = gorulen.setdefault(anahtar, klip.bolme)
            _sart(onceki == klip.bolme, f"{anahtar[0]} {anahtar[1]!r} hem dev hem test içinde")
        for kimlik in klip.ek.get("ebeveyn", []):
            _sart(kimlik in hepsi, f"{klip.id}: kaynak klip listelerde yok: {kimlik!r}")
            _sart(
                hepsi[kimlik].bolme == klip.bolme,
                f"{klip.id} ({klip.bolme}) kaynağı {kimlik} ile farklı bölmede",
            )

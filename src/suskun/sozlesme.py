"""Ortak sözleşme (docs/tasarim.md bölüm 6): klip listesi, sistem çıktısı ve koşu kaydı.

Kayıtlar kurulurken doğrulanır; geçersiz kayıt `SozlesmeHatasi` verir.
Dosyalar JSONL'dir: UTF-8, satır sonu LF, alan sırası sabit (aynı kayıtlar aynı baytlar).
"""

import json
import math
import os
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta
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
    "yukleyici": _metin,  # isteğe bağlı: kaynağı yükleyen (ek ölçümde aralık buna göre kümelenir)
    "dbfs": _sayi,
    "snr_db": _sayi,
    "tohum": _tamsayi,
    "konusmaci": _metin,
    "ebeveyn": _kimlik_listesi,
    "konusma_bitis_s": _sayi,
    "motor": _metin,
    "cumle_no": _tamsayi,
}

ZORUNLU_EK = {
    "gercek_ses": ("tur",),
    "kalip": ("konusmaci", "cumle_no"),
    "kuyruk": ("ebeveyn",),
    "kisik": ("ebeveyn",),
}
GERCEK_SES_TURLERI = ("muzik", "gurultu")
# Türetilen kümenin kaynak klipleri: her kümeden bir tane.
EBEVEYN_KUMELERI = {"kuyruk": ("konusma", "gercek_ses"), "kisik": ("konusma",)}


def _kaynak_id_bicimi(klip) -> None:
    """Tasarım bölüm 6'daki biçimlerden klibin kendisinden denetlenebilenler.

    `kuyruk` ve `kisik` değeri ebeveyne bağlıdır; `bolmeleri_dogrula` denetler.
    """
    parcalar = klip.kaynak_id.split("/")
    if klip.kume == "kalip":
        beklenen = f"{klip.ek['konusmaci']}/{klip.ek['cumle_no']}"
        _sart(klip.kaynak_id == beklenen, f"kaynak_id: kalip için {beklenen!r} olmalı")
    elif klip.kume == "sessizlik":
        uygun = len(parcalar) == 2 and parcalar[0] == "sifir" and _sayi_mi(parcalar[1])
        _sart(uygun, "kaynak_id: sessizlik için 'sifir/<sure_s>' olmalı")
    elif klip.kume == "sentetik_gurultu":
        uygun = (
            len(parcalar) == 4
            and parcalar[0] != ""
            and _sayi_mi(parcalar[1])
            and _sayi_mi(parcalar[2])
            and parcalar[3].isdigit()
        )
        _sart(uygun, "kaynak_id: sentetik_gurultu için '<tur>/<dbfs>/<sure_s>/<tohum>' olmalı")


def _sayi_mi(metin: str) -> bool:
    try:
        return math.isfinite(float(metin))
    except ValueError:
        return False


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
            and not PureWindowsPath(self.yol).drive
            and ".." not in self.yol.split("/"),
            f"yol: data/ klasörüne göre, '/' ayraçlı olmalı, gelen {self.yol!r}",
        )
        _sayi(self.sure_s, "sure_s")
        _sart(0 < self.sure_s <= EN_UZUN_SURE_S, f"sure_s: (0, 30] olmalı, gelen {self.sure_s}")
        if self.kume in KONUSMASIZ_KUMELER:
            _sart(self.referans == "", f"referans: {self.kume} konuşmasızdır, boş olmalı")
        else:
            _sart(self.referans.strip() != "", f"referans: {self.kume} için dolu olmalı")
        if self.kume == "gercek_ses":
            # Başka yazılırsa ("FSD50K") sızıntı denetimi sessizce atlanır.
            _sart(
                self.kaynak == KAYNAK_FSD50K,
                f"kaynak: gercek_ses için {KAYNAK_FSD50K!r} olmalı, gelen {self.kaynak!r}",
            )
        _sart(isinstance(self.ek, dict), "ek: nesne olmalı")
        for ad, deger in self.ek.items():
            _sart(ad in EK_ALANLARI, f"ek: bilinmeyen ad {ad!r}")
            EK_ALANLARI[ad](deger, f"ek.{ad}")
        eksik = [ad for ad in ZORUNLU_EK.get(self.kume, ()) if ad not in self.ek]
        _sart(not eksik, f"ek: {self.kume} için zorunlu ad eksik: {eksik}")
        if self.kume == "gercek_ses":
            _sart(self.ek["tur"] in GERCEK_SES_TURLERI, f"ek.tur: {GERCEK_SES_TURLERI} olmalı")
        if self.kume in EBEVEYN_KUMELERI:
            kumeler = sorted(k.split("/", 1)[0] for k in self.ek["ebeveyn"])
            beklenen = sorted(EBEVEYN_KUMELERI[self.kume])
            _sart(kumeler == beklenen, f"ek.ebeveyn: {self.kume} için {beklenen} olmalı")
        _kaynak_id_bicimi(self)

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
        _sart(self.son >= self.bas, f"bolut: son ({self.son}) bas'tan ({self.bas}) küçük")
        _sart(0 <= self.no_speech_prob <= 1, "bolut.no_speech_prob: 0-1 arasında olmalı")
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


def _satir(kayit) -> str:
    return json.dumps(asdict(kayit), ensure_ascii=False, allow_nan=False) + "\n"


def _oku(sinif, yol: str | os.PathLike) -> list:
    kayitlar = []
    with open(yol, "rb") as dosya:
        for no, satir in enumerate(dosya, 1):
            if not satir.strip():
                continue
            try:
                kayitlar.append(sinif.sozlukten(json.loads(satir.decode("utf-8"))))
            except (UnicodeDecodeError, json.JSONDecodeError, SozlesmeHatasi) as hata:
                raise SozlesmeHatasi(f"{yol}:{no}: {hata}") from hata
    _benzersiz(kayitlar)
    return kayitlar


def _yaz(sinif, yol: str | os.PathLike, kayitlar: Iterable) -> None:
    kayitlar = list(kayitlar)
    _sart(all(isinstance(k, sinif) for k in kayitlar), f"yalnız {sinif.__name__} yazılır")
    _benzersiz(kayitlar)
    _dosya_yaz(Path(yol), "".join(map(_satir, kayitlar)))


def _dosya_yaz(yol: Path, icerik: str) -> None:
    """Önce geçici dosyaya yazar; yazma yarıda kalırsa eski dosya olduğu gibi kalır."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text(icerik, encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


def klipleri_oku(yol: str | os.PathLike) -> list[Klip]:
    return _oku(Klip, yol)


def klipleri_yaz(yol: str | os.PathLike, klipler: Iterable[Klip]) -> None:
    _yaz(Klip, yol, klipler)


def ciktilari_oku(yol: str | os.PathLike) -> list[Cikti]:
    return _oku(Cikti, yol)


def ciktilari_yaz(yol: str | os.PathLike, ciktilar: Iterable[Cikti]) -> None:
    _yaz(Cikti, yol, ciktilar)


def kosu_klasoru_oku(klasor: str | os.PathLike) -> tuple[dict, list[Cikti]]:
    """`.../<bolme>/<sistem>/` klasöründeki koşu kaydını ve çıktıları birlikte okur.

    `sistem` klasör adıyla, `bolme` üst klasörün adıyla, `cikti.jsonl` satırlarındaki `sistem`
    de kayıtla aynı olmalıdır; yoksa bir sistemin sonucu başka ad altında karara girebilir.
    """
    klasor = Path(klasor).resolve()
    kayit = kosu_oku(klasor / "kosu.json")
    _sart(
        kayit["sistem"] == klasor.name,
        f"{klasor}: kosu.json sistem {kayit['sistem']!r}, klasör adı {klasor.name!r}",
    )
    _sart(
        kayit["bolme"] == klasor.parent.name,
        f"{klasor}: kosu.json bolme {kayit['bolme']!r}, üst klasör {klasor.parent.name!r}",
    )
    ciktilar = ciktilari_oku(klasor / "cikti.jsonl")
    for cikti in ciktilar:
        _sart(
            cikti.sistem == kayit["sistem"],
            f"{klasor}: {cikti.id} satırında sistem {cikti.sistem!r}",
        )
    return kayit, ciktilar


def cikti_ekle(dosya, cikti: Cikti) -> None:
    """Açık dosyaya tek satır ekler ve diske iter (koşu yarıda kalabilir)."""
    dosya.write(_satir(cikti))
    dosya.flush()


def bolmeleri_dogrula(klipler: Iterable[Klip]) -> None:
    """Bütün klip listeleri birlikte verilir; `dev` ile `test` arasında sızıntı arar.

    - Aynı kümede aynı `kaynak_id` ve `kalip`ta aynı ses iki bölmede birden olamaz.
    - Türetilen klip (`ek.ebeveyn`) kaynaklarıyla aynı bölmededir.
    - `kuyruk` ve `kisik` kliplerinin `kaynak_id` değeri `konusma` ebeveynininkidir.
    """
    klipler = list(klipler)
    _benzersiz(klipler)
    hepsi = {k.id: k for k in klipler}
    gorulen: dict[tuple[str, str], str] = {}
    for klip in klipler:
        anahtarlar = [(f"{klip.kume} kaynak_id", klip.kaynak_id)]
        if klip.kume == "kalip":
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
            ebeveyn = hepsi[kimlik]
            if ebeveyn.kume == "konusma" and klip.kume in EBEVEYN_KUMELERI:
                _sart(
                    klip.kaynak_id == ebeveyn.kaynak_id,
                    f"{klip.id}: kaynak_id, {kimlik} ile aynı olmalı ({ebeveyn.kaynak_id!r})",
                )


# --- koşu kaydı (kosu.json) ---

KOSU_BOLMELERI = (*BOLMELER, "hiz")
HIZ_ISINMA = 5
EN_SEYREK_ORNEKLEME_MS = 200


def _mantiksal(deger, ad: str) -> None:
    _sart(type(deger) is bool, f"{ad}: doğru/yanlış olmalı, gelen {deger!r}")


def _adet(deger, ad: str) -> None:
    _tamsayi(deger, ad)
    _sart(deger >= 0, f"{ad}: negatif olamaz")


def _olasilik(deger, ad: str) -> None:
    _sayi(deger, ad)
    _sart(0 <= deger <= 1, f"{ad}: 0-1 arasında olmalı, gelen {deger}")


def _utc(deger, ad: str) -> None:
    _metin(deger, ad)
    try:
        fark = datetime.fromisoformat(deger).utcoffset()
    except ValueError as hata:
        raise SozlesmeHatasi(f"{ad}: ISO 8601 olmalı, gelen {deger!r}") from hata
    _sart(fark == timedelta(0), f"{ad}: UTC olmalı, gelen {deger!r}")


def _secenek(*secenekler):
    def dogrula(deger, ad):
        _sart(
            type(deger) is type(secenekler[0]) and deger in secenekler,
            f"{ad}: {secenekler} içinden olmalı, gelen {deger!r}",
        )

    return dogrula


def _bos_olabilir(dogrulayici):
    def dogrula(deger, ad):
        if deger is not None:
            _nesne(deger, dogrulayici, ad)

    return dogrula


def _nesne(deger, sema, ad: str) -> None:
    """`sema` sözlükse anahtarları tam olarak o olan nesne, değilse doğrulayıcı işlevdir."""
    if not isinstance(sema, dict):
        sema(deger, ad)
        return
    _sart(isinstance(deger, dict), f"{ad}: nesne olmalı")
    eksik, fazla = sema.keys() - deger.keys(), deger.keys() - sema.keys()
    _sart(not eksik, f"{ad}: eksik anahtar {sorted(eksik)}")
    _sart(not fazla, f"{ad}: fazla anahtar {sorted(fazla)}")
    for anahtar, alt in sema.items():
        _nesne(deger[anahtar], alt, f"{ad}.{anahtar}")


def _tamsayi_listesi(deger, ad: str) -> None:
    _sart(isinstance(deger, list), f"{ad}: liste olmalı")
    for oge in deger:
        _tamsayi(oge, ad)


def _manifestler(deger, ad: str) -> None:
    _sart(isinstance(deger, list) and len(deger) > 0, f"{ad}: boş olmayan liste olmalı")
    sema = {"kume": _secenek(*KUMELER), "yol": _metin, "sha256": _metin, "klip_sayisi": _adet}
    for i, oge in enumerate(deger):
        _nesne(oge, sema, f"{ad}[{i}]")
    kumeler = [oge["kume"] for oge in deger]
    _sart(len(kumeler) == len(set(kumeler)), f"{ad}: bir küme en çok bir kez geçer: {kumeler}")


def _paketler(deger, ad: str) -> None:
    _sart(isinstance(deger, dict), f"{ad}: nesne olmalı")
    eksik = {"faster-whisper", "ctranslate2", "onnxruntime", "numpy"} - deger.keys()
    _sart(not eksik, f"{ad}: eksik paket {sorted(eksik)}")
    for paket, surum in deger.items():
        _metin(surum, f"{ad}.{paket}")


def _git_commit(deger, ad: str) -> None:
    _metin(deger, ad)
    _sart(re.fullmatch("[0-9a-f]{40}", deger) is not None, f"{ad}: 40 haneli commit olmalı")


_ESIK = _bos_olabilir(_sayi)
KOSU_SEMASI = {
    "sozlesme_surumu": _secenek(1),
    "sistem": _metin,
    "bolme": _secenek(*KOSU_BOLMELERI),
    "durum": _secenek("suruyor", "bitti"),
    "baslangic": _utc,
    "bitis": _bos_olabilir(_utc),
    "oturum_sayisi": _adet,
    "model": {
        "ad": _metin,
        "commit": _metin,
        "yerel_yol": _bos_olabilir(_metin),
        "hesap_turu": _metin,
    },
    "cozumleme": {
        "language": _metin,
        "task": _metin,
        "beam_size": _tamsayi,
        "temperature": _sayi,
        "condition_on_previous_text": _mantiksal,
        "compression_ratio_threshold": _ESIK,
        "no_speech_threshold": _ESIK,
        "log_prob_threshold": _ESIK,
        "hallucination_silence_threshold": _ESIK,
        "suppress_blank": _mantiksal,
        "suppress_tokens": _tamsayi_listesi,
        "without_timestamps": _mantiksal,
        "word_timestamps": _mantiksal,
    },
    "vad": _bos_olabilir(
        {
            "ad": _secenek("silero", "ten"),
            "surum": _metin,
            "esik": _olasilik,
            "bitis_esigi": _olasilik,
            "en_az_konusma_ms": _adet,
            "en_az_sessizlik_ms": _adet,
            "kenar_payi_ms": _adet,
        }
    ),
    "manifestler": _manifestler,
    "sayim": {"beklenen": _adet, "yazilan": _adet, "hatali": _adet, "isinma": _adet},
    "bellek": {"once_mib": _adet, "tepe_mib": _adet, "ornekleme_ms": _adet},
    "gpu": {"ad": _metin, "surucu": _metin, "toplam_mib": _adet, "once_yuk": _sayi},
    "ortam": {"isletim_sistemi": _metin, "python": _metin, "paketler": _paketler},
    "git": {"commit": _git_commit, "temiz": _mantiksal},
}


def kosu_dogrula(kayit: dict) -> None:
    _nesne(kayit, KOSU_SEMASI, "kosu")
    sayim, bellek = kayit["sayim"], kayit["bellek"]
    if kayit["durum"] == "bitti":
        _sart(kayit["bitis"] is not None, "kosu: bitti ise bitis dolu olmalı")
        _sart(sayim["yazilan"] == sayim["beklenen"], "kosu: bitti ise yazilan = beklenen olmalı")
    _sart(bellek["tepe_mib"] >= bellek["once_mib"], "kosu: tepe_mib, once_mib'den küçük olamaz")
    _sart(
        bellek["ornekleme_ms"] <= EN_SEYREK_ORNEKLEME_MS,
        f"kosu: ornekleme_ms en çok {EN_SEYREK_ORNEKLEME_MS} olabilir",
    )
    if kayit["bolme"] == "hiz":
        _sart(kayit["oturum_sayisi"] == 1, "kosu: hiz koşusunda oturum_sayisi 1 olmalı")
        _sart(sayim["isinma"] == HIZ_ISINMA, f"kosu: hiz koşusunda isinma {HIZ_ISINMA} olmalı")
        _sart(
            [m["kume"] for m in kayit["manifestler"]] == ["konusma"],
            "kosu: hiz koşusunda yalnız konusma listesi olur",
        )
    else:
        _sart(sayim["isinma"] == 0, "kosu: isinma yalnız hiz koşusunda sıfırdan farklıdır")
    if kayit["bolme"] == "test":
        _sart(kayit["git"]["temiz"], "kosu: test koşusunda git.temiz doğru olmalı")


# Yarıda kalan koşu ancak bunlar aynıysa sürer (tasarım bölüm 6).
KOSU_DEVAM_ANAHTARLARI = ("sistem", "bolme", "model", "cozumleme", "vad", "manifestler")


def kosu_devam_farklari(eski: dict, yeni: dict) -> list[str]:
    """Eski koşunun sürmesine engel olan anahtarlar; boş liste "sürebilir" demektir."""
    return [ad for ad in KOSU_DEVAM_ANAHTARLARI if eski[ad] != yeni[ad]]


def kosu_oku(yol: str | os.PathLike) -> dict:
    try:
        kayit = json.loads(Path(yol).read_text(encoding="utf-8"))
        kosu_dogrula(kayit)
    except (UnicodeDecodeError, json.JSONDecodeError, SozlesmeHatasi) as hata:
        raise SozlesmeHatasi(f"{yol}: {hata}") from hata
    return kayit


def kosu_yaz(yol: str | os.PathLike, kayit: dict) -> None:
    kosu_dogrula(kayit)
    _dosya_yaz(Path(yol), json.dumps(kayit, ensure_ascii=False, allow_nan=False, indent=2) + "\n")

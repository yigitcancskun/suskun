import copy

import pytest

from suskun.sozlesme import (
    KOSU_DEVAM_ANAHTARLARI,
    KOSU_SEMASI,
    SozlesmeHatasi,
    kosu_devam_farklari,
    kosu_dogrula,
    kosu_oku,
    kosu_yaz,
)


def kayit(**degisen):
    """Geçerli bir kayıt. `a__b=1` biçimi iç içe anahtarı değiştirir."""
    veri = {
        "sozlesme_surumu": 1,
        "sistem": "silero",
        "bolme": "dev",
        "durum": "bitti",
        "baslangic": "2026-12-23T18:00:00+00:00",
        "bitis": "2026-12-23T18:05:00Z",
        "oturum_sayisi": 1,
        "model": {"ad": "d/m", "commit": "abc", "yerel_yol": None, "hesap_turu": "float16"},
        "cozumleme": {
            "language": "tr",
            "task": "transcribe",
            "beam_size": 5,
            "temperature": 0,
            "condition_on_previous_text": False,
            "compression_ratio_threshold": None,
            "no_speech_threshold": None,
            "log_prob_threshold": None,
            "hallucination_silence_threshold": None,
            "suppress_blank": True,
            "suppress_tokens": [-1],
            "without_timestamps": False,
            "word_timestamps": False,
        },
        "vad": {
            "ad": "silero",
            "surum": "v6",
            "esik": 0.5,
            "bitis_esigi": 0.35,
            "en_az_konusma_ms": 0,
            "en_az_sessizlik_ms": 2000,
            "kenar_payi_ms": 400,
        },
        "manifestler": [
            {"kume": "konusma", "yol": "manifest/konusma.jsonl", "sha256": "a", "klip_sayisi": 3}
        ],
        "sayim": {"beklenen": 3, "yazilan": 3, "hatali": 0, "isinma": 0},
        "bellek": {"once_mib": 1300, "tepe_mib": 3500, "ornekleme_ms": 50},
        "gpu": {"ad": "kart", "surucu": "1", "toplam_mib": 8151, "once_yuk": 0.0},
        "ortam": {
            "isletim_sistemi": "Windows",
            "python": "3.12",
            "paketler": {
                "faster-whisper": "1",
                "ctranslate2": "4",
                "onnxruntime": "1",
                "numpy": "2",
            },
        },
        "git": {"commit": "0" * 40, "temiz": True},
    }
    for ad, deger in degisen.items():
        *yol, son = ad.split("__")
        hedef = veri
        for parca in yol:
            hedef = hedef[parca]
        hedef[son] = deger
    return veri


HIZ = {"bolme": "hiz", "sayim__isinma": 5}


def test_yazilip_ayni_okunur(tmp_path):
    for veri in (kayit(), kayit(vad=None), kayit(**HIZ), kayit(durum="suruyor", bitis=None)):
        kosu_yaz(tmp_path / "kosu.json", veri)
        assert kosu_oku(tmp_path / "kosu.json") == veri


def _yollar(sema, on=()):
    for ad, alt in sema.items():
        yield (*on, ad)
        if isinstance(alt, dict):
            yield from _yollar(alt, (*on, ad))


@pytest.mark.parametrize("yol", list(_yollar(KOSU_SEMASI)), ids="__".join)
def test_eksik_anahtar_reddedilir(yol):
    veri = copy.deepcopy(kayit())
    hedef = veri
    for parca in yol[:-1]:
        hedef = hedef[parca]
    del hedef[yol[-1]]
    with pytest.raises(SozlesmeHatasi, match="eksik"):
        kosu_dogrula(veri)


@pytest.mark.parametrize("ad", ["x", "model__x", "cozumleme__x", "vad__x", "git__x"])
def test_fazla_anahtar_reddedilir(ad):
    with pytest.raises(SozlesmeHatasi, match="fazla"):
        kosu_dogrula(kayit(**{ad: 1}))


@pytest.mark.parametrize(
    "degisen",
    [
        {"sozlesme_surumu": 2},
        {"bolme": "train"},
        {"durum": "yarim"},
        {"baslangic": "2026-12-23T18:00:00"},
        {"baslangic": "2026-12-23T21:00:00+03:00"},
        {"bitis": None},
        {"sayim__yazilan": 2},
        {"bellek__tepe_mib": 1299},
        {"bellek__ornekleme_ms": 201},
        {"cozumleme__suppress_tokens": None},
        {"cozumleme__beam_size": "5"},
        {"vad__esik": 1.5},
        {"git__commit": "abc"},
        {"ortam__paketler": {"numpy": "2"}},
        {"sayim__isinma": 5},
        {"bolme": "test", "git__temiz": False},
        HIZ | {"oturum_sayisi": 2},
        HIZ | {"sayim__isinma": 0},
        HIZ | {"manifestler": [{"kume": "kisik", "yol": "x", "sha256": "a", "klip_sayisi": 1}]},
    ],
)
def test_tutarsiz_veya_gecersiz_kayit_reddedilir(degisen, tmp_path):
    with pytest.raises(SozlesmeHatasi):
        kosu_yaz(tmp_path / "kosu.json", kayit(**degisen))
    assert not (tmp_path / "kosu.json").exists()


@pytest.mark.parametrize(
    "degisen, fark",
    [
        ({"sistem": "ham"}, "sistem"),
        ({"bolme": "test"}, "bolme"),
        ({"model__commit": "def"}, "model"),
        ({"cozumleme__beam_size": 1}, "cozumleme"),
        ({"vad": None}, "vad"),
        ({"manifestler": []}, "manifestler"),
    ],
)
def test_devam_icin_ayni_olmasi_gerekenler(degisen, fark):
    assert kosu_devam_farklari(kayit(), kayit(**degisen)) == [fark]


def test_devamda_bilgi_alanlari_degisebilir():
    yeni = kayit(durum="suruyor", bitis=None, oturum_sayisi=2, bellek__tepe_mib=4000)
    assert kosu_devam_farklari(kayit(), yeni) == []
    assert set(KOSU_DEVAM_ANAHTARLARI) == {
        "sistem",
        "bolme",
        "model",
        "cozumleme",
        "vad",
        "manifestler",
    }


@pytest.mark.parametrize(
    "degisen, hata",
    [
        ({"sistem": 1}, "metin olmalı"),
        ({"cozumleme__temperature": "0"}, "sonlu sayı"),
        ({"cozumleme__beam_size": 5.0}, "tam sayı"),
        ({"sayim__beklenen": -1}, "negatif olamaz"),
        ({"cozumleme__suppress_blank": 1}, "doğru/yanlış"),
        ({"vad__bitis_esigi": -0.1}, "0-1 arasında"),
        ({"baslangic": "dün"}, "ISO 8601 olmalı"),
        ({"vad__ad": "webrtc"}, "içinden olmalı"),
        ({"model": []}, "nesne olmalı"),
        ({"manifestler": {}}, "boş olmayan liste"),
        ({"manifestler": []}, "boş olmayan liste"),
        ({"cozumleme__no_speech_threshold": "yok"}, "sonlu sayı"),
        ({"cozumleme__suppress_tokens": [1.5]}, "tam sayı"),
        ({"cozumleme__suppress_tokens": -1}, "liste olmalı"),
        ({"ortam__paketler": []}, "nesne olmalı"),
        ({"ortam__paketler__numpy": 2}, "metin olmalı"),
        ({"git__commit": "G" * 40}, "40 haneli"),
        ({"vad": {"ad": "silero"}}, "eksik anahtar"),
        ({"manifestler": [{"kume": "konusma", "yol": "x", "sha256": "a"}]}, "eksik anahtar"),
    ],
)
def test_yanlis_tur_veya_eksik_alt_anahtar_reddedilir(degisen, hata):
    with pytest.raises(SozlesmeHatasi, match=hata):
        kosu_dogrula(kayit(**degisen))


def test_manifestlerde_ayni_kume_iki_kez_reddedilir():
    liste = kayit()["manifestler"][0]
    with pytest.raises(SozlesmeHatasi, match="en çok bir kez"):
        kosu_dogrula(kayit(manifestler=[liste, liste | {"yol": "baska"}]))

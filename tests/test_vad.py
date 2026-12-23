import faster_whisper.vad as kutuphane
import numpy as np
import pytest

from suskun.vad import araliklar

PENCERE = 512  # 32 ms


def dizi(*parcalar):
    """(olasılık, pencere sayısı) çiftlerinden dizi kurar."""
    return [o for olasilik, adet in parcalar for o in [olasilik] * adet]


def bul(olasiliklar, esik=0.5, en_az_konusma_ms=0, **kw):
    return araliklar(olasiliklar, PENCERE, len(olasiliklar) * PENCERE, esik, en_az_konusma_ms, **kw)


def test_konusma_yoksa_bos():
    assert bul(dizi((0.1, 100))) == []


def test_kenar_payi_iki_yana_eklenir_ve_sinirda_kirpilir():
    # 100 sessiz, 50 konuşma, 100 sessiz. Pay 400 ms = 6400 örnek.
    sonuc = bul(dizi((0.1, 100), (0.9, 50), (0.1, 100)))
    assert sonuc == [{"start": 100 * 512 - 6400, "end": 150 * 512 + 6400}]
    assert bul(dizi((0.9, 10))) == [{"start": 0, "end": 10 * 512}]


def test_kisa_sessizlik_araligi_bolmez_uzun_boler():
    kisa = dizi((0.9, 20), (0.1, 30), (0.9, 20))  # 960 ms < 2000 ms
    assert len(bul(kisa)) == 1
    uzun = dizi((0.9, 20), (0.1, 100), (0.9, 20))  # 3200 ms
    assert bul(uzun) == [
        {"start": 0, "end": 20 * 512 + 6400},
        {"start": 120 * 512 - 6400, "end": 140 * 512},
    ]


def test_yakin_araliklarda_bosluk_paylasilir():
    # Sessizlik eşiği 100 ms: boşluk (10 pencere = 5120 örnek) iki paydan küçük, ortadan bölünür.
    sonuc = bul(dizi((0.9, 20), (0.1, 10), (0.9, 20)), en_az_sessizlik_ms=100)
    orta = 20 * 512 + 2560
    assert [sonuc[0]["end"], sonuc[1]["start"]] == [orta, orta]


def test_en_az_konusma_suresi_kisa_araligi_atar():
    kisa = dizi((0.1, 80), (0.9, 5), (0.1, 80))  # 160 ms
    assert len(bul(kisa, en_az_konusma_ms=0)) == 1
    assert bul(kisa, en_az_konusma_ms=250) == []


def test_alt_esik_ustundeki_dusus_sessizlik_sayilmaz():
    # eşik 0,5 → alt eşik 0,35; 0,4 konuşmayı bitirmez.
    assert len(bul(dizi((0.9, 20), (0.4, 100), (0.9, 20)))) == 1


@pytest.mark.parametrize("esik", [0.5, 0.7, 0.9])
@pytest.mark.parametrize("en_az_konusma_ms", [0, 250])
def test_kutuphaneyle_ayni_sonuc(monkeypatch, esik, en_az_konusma_ms):
    uretec = np.random.default_rng(0)
    for _ in range(200):
        n = int(uretec.integers(1, 40))
        olasiliklar = np.repeat(uretec.random(n), uretec.integers(1, 90, size=n))
        uzunluk = len(olasiliklar) * 512 - int(uretec.integers(1, 513))
        monkeypatch.setattr(kutuphane, "get_vad_model", lambda o=olasiliklar: lambda _ses: o)
        beklenen = kutuphane.get_speech_timestamps(
            np.zeros(uzunluk, dtype=np.float32),
            kutuphane.VadOptions(threshold=esik, min_speech_duration_ms=en_az_konusma_ms),
        )
        assert araliklar(olasiliklar, 512, uzunluk, esik, en_az_konusma_ms) == beklenen

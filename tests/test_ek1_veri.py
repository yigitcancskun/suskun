import numpy as np
import pytest
import soundfile as sf

from suskun import ek1_veri
from suskun.ek1_veri import (
    KOK,
    TEPE_GERCEK_SES,
    etiketleri_oku,
    fsd50k_sec,
    kimlik_ozeti,
    lisans_adi,
    sha1,
    sinirli_sec,
    wav_yaz,
)
from suskun.kosucu import klipleri_topla

CC0 = "http://creativecommons.org/publicdomain/zero/1.0/"


def bilgi(yukleyici, lisans=CC0, baslik="ses", aciklama="", tags=()):
    return {
        "uploader": yukleyici,
        "license": lisans,
        "title": baslik,
        "description": aciklama,
        "tags": list(tags),
    }


def test_lisans_adi_adresten():
    assert lisans_adi(CC0) == "CC0 1.0"
    assert lisans_adi("http://creativecommons.org/licenses/by/3.0/") == "CC BY 3.0"
    assert lisans_adi("http://creativecommons.org/licenses/by-nc/3.0/") is None
    assert lisans_adi("http://creativecommons.org/licenses/sampling+/1.0/") is None


def test_yukleyici_siniri_ve_atlanan_klip_hakkindan_dusmez():
    yukleyici = {str(i): "a" for i in range(5)}
    assert sinirli_sec(list("01234"), yukleyici, 10, set()) == ["0", "1", "2"]
    assert sinirli_sec(list("01234"), yukleyici, 10, {"1"}) == ["0", "2", "3"]


def ornek():
    etiketler = {
        "1": {"Music"},
        "2": {"Rain"},
        "3": {"Music", "Speech"},  # S etiketi
        "4": {"Cough"},  # bedene de uyar, önce gürültüde seçilir
        "5": {"Laughter", "Human_voice"},  # yalnız beden
        "6": {"Laughter", "Crowd"},  # S'den B dışı etiket
        "7": {"Rain"},  # eski kimlik
        "8": {"Rain"},  # eski yükleyici
        "9": {"Rain"},  # lisans
        "10": {"Rain"},  # yasak kelime
        "11": {"Rain"},  # "wordless" tam kelime değil
        "12": {"Cough", "Human_voice"},  # Human_voice S etiketi: yalnız beden
    }
    bilgiler = {k: bilgi(f"y{k}") for k in etiketler}
    bilgiler["8"] = bilgi("eski")
    bilgiler["9"] = bilgi("y9", "http://creativecommons.org/licenses/by-nc/3.0/")
    bilgiler["10"] = bilgi("y10", tags=["rain", "Voice"])
    bilgiler["11"] = bilgi("y11", aciklama="wordless ambience")
    return etiketler, bilgiler


def test_secim_kurallari():
    etiketler, bilgiler = ornek()
    secim = fsd50k_sec(etiketler, bilgiler, {"7"}, {"eski"})
    assert secim["muzik"][1] == ["1"]
    assert secim["gurultu"][1] == sorted(["2", "4", "11"], key=sha1)
    assert secim["beden"][1] == sorted(["5", "12"], key=sha1)


def test_secim_girdi_sirasindan_bagimsiz():
    etiketler, bilgiler = ornek()
    ters = dict(reversed(list(etiketler.items())))
    assert fsd50k_sec(etiketler, bilgiler, set(), set()) == fsd50k_sec(ters, bilgiler, set(), set())


def test_kimlik_ozeti_sona_satir_sonu_koymaz():
    import hashlib

    assert kimlik_ozeti(["a", "b"]) == hashlib.sha256(b"a\nb").hexdigest()


# --- tepe eşitleme ---


def wav(yol, ornekler):
    sf.write(yol, np.array(ornekler, dtype=np.int16), 16000, subtype="PCM_16")
    return yol


def oku(yol):
    return sf.read(yol, dtype="int16")[0].astype(int).tolist()


@pytest.mark.parametrize("ornekler", [[100, -50, 0], [-32768, 16384, 0], [32767, -1, 0]])
def test_tepe_esitlenir(tmp_path, ornekler):
    wav_yaz(wav(tmp_path / "a.wav", ornekler), tmp_path / "b.wav", TEPE_GERCEK_SES)
    cikan = oku(tmp_path / "b.wav")
    assert max(map(abs, cikan)) == TEPE_GERCEK_SES == 23167
    oran = TEPE_GERCEK_SES / max(map(abs, ornekler))
    assert cikan == [round(x * oran) for x in ornekler]


def test_sessiz_klibe_dokunulmaz(tmp_path):
    wav_yaz(wav(tmp_path / "a.wav", [0, 0, 0]), tmp_path / "b.wav", TEPE_GERCEK_SES)
    assert oku(tmp_path / "b.wav") == [0, 0, 0]


def test_mediaspeech_tepesi_degismez(tmp_path, monkeypatch):
    flac = wav(tmp_path / "a.wav", [100, -50, 0])
    metin = tmp_path / "a.txt"
    metin.write_text("merhaba", encoding="utf-8")
    monkeypatch.setattr(ek1_veri, "KOK", tmp_path)
    monkeypatch.setattr(ek1_veri, "mediaspeech_ac", lambda klasor: klasor)
    monkeypatch.setattr(ek1_veri, "mediaspeech_ciftleri", lambda acik: {"a": (flac, metin)})
    ek1_veri.konusma_hazirla(tmp_path)
    assert oku(tmp_path / "ek1" / "wav" / "konusma" / "mediaspeech_a.wav") == [100, -50, 0]


# --- indirilmiş gerçek listeler ---

VERI = KOK / "data"


@pytest.fixture(scope="module")
def listeler():
    if not (VERI / "ek1_beden" / "manifest").is_dir() or not (VERI / "manifest").is_dir():
        pytest.skip("ek1 listeleri yok: python -m suskun.ek1_veri")
    eski = [*klipleri_topla(VERI, "dev")[0], *klipleri_topla(VERI, "test")[0]]
    yeni = klipleri_topla(VERI / "ek1", "test")[0]
    beden = klipleri_topla(VERI / "ek1_beden", "test")[0]
    return eski, yeni, beden


def test_klip_sayilari(listeler):
    _, yeni, beden = listeler
    assert sum(k.ek.get("tur") == "muzik" for k in yeni) == 300
    assert sum(k.ek.get("tur") == "gurultu" for k in yeni) == 300
    assert sum(k.kume == "konusma" for k in yeni) == 500
    assert len(yeni) == 1100 and len(beden) == 150


def test_yeni_ve_eski_listelerde_ortak_kimlik_yok(listeler):
    for alan in ("id", "kaynak_id"):
        kumeler = [{(k.kume, getattr(k, alan)) for k in liste} for liste in listeler]
        assert not kumeler[0] & kumeler[1]
        assert not kumeler[0] & kumeler[2]
        assert not kumeler[1] & kumeler[2]


def test_yeni_ve_eski_listelerde_ortak_yukleyici_yok(listeler):
    bilgiler = etiketleri_oku(VERI / "ham" / "fsd50k")[1]
    # Türetilen eski kliplerin (kuyruk) sesi gercek_ses ebeveyninden gelir; o da listededir.
    eski, yeni, beden = (
        {bilgiler[k.kaynak_id]["uploader"] for k in liste if k.kume == "gercek_ses"}
        for liste in listeler
    )
    assert eski and yeni and beden
    assert not eski & (yeni | beden)


def test_yeni_gercek_ses_klipleri_yukleyiciyi_yazar(listeler):
    bilgiler = etiketleri_oku(VERI / "ham" / "fsd50k")[1]
    _, yeni, beden = listeler
    for liste in (yeni, beden):
        klipler = [k for k in liste if k.kume == "gercek_ses"]
        assert all(k.ek["yukleyici"] == bilgiler[k.kaynak_id]["uploader"] for k in klipler)


def test_yeni_gercek_ses_dosyalarinin_tepesi_eskilerle_ayni(listeler):
    _, yeni, beden = listeler
    for veri, liste in ((VERI / "ek1", yeni), (VERI / "ek1_beden", beden)):
        for klip in liste:
            if klip.kume == "gercek_ses":
                tepe = np.abs(sf.read(veri / klip.yol, dtype="int16")[0].astype(int)).max()
                assert tepe in (0, TEPE_GERCEK_SES), klip.id

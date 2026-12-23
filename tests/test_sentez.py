from collections import Counter

import numpy as np
import pytest

from suskun import sentez
from suskun.sozlesme import Klip, klipleri_oku, klipleri_yaz

HIZ = sentez.HIZ
SAYILAR = {"dev": 4, "test": 6}


def _girdi_yaz(veri):
    """Küçük bir `konusma` ve `gercek_ses` listesi; dev ve test kimlikleri ayrı."""
    rng = np.random.default_rng(1)
    konusma, gercek = [], []
    for bolme in SAYILAR:
        for i in range(8):
            ses = rng.standard_normal(2 * HIZ) * 0.1
            yol = f"wav/konusma/{bolme}{i}.wav"
            sentez.wav_yaz(veri / yol, ses)
            konusma.append(
                Klip(f"konusma/{bolme}{i}", yol, "konusma", bolme, 2.0, "bir cümle",
                     "fleurs", f"{bolme}{i // 2}", "CC BY 4.0", {})
            )  # fmt: skip
        for i in range(3):
            yol = f"wav/gercek_ses/{bolme}{i}.wav"
            sentez.wav_yaz(veri / yol, rng.standard_normal(11 * HIZ) * 0.02)
            gercek.append(
                Klip(f"gercek_ses/{bolme}{i}", yol, "gercek_ses", bolme, 11.0, "",
                     "fsd50k", f"{bolme}{i}", "CC0 1.0", {"tur": "gurultu"})
            )  # fmt: skip
    klipleri_yaz(veri / "manifest" / "konusma.jsonl", konusma)
    klipleri_yaz(veri / "manifest" / "gercek_ses.jsonl", gercek)


def _baytlar(veri):
    return {p.relative_to(veri).as_posix(): p.read_bytes() for p in veri.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def uretilen(tmp_path_factory):
    veri = tmp_path_factory.mktemp("veri")
    _girdi_yaz(veri)
    return veri, sentez.uret(veri, SAYILAR)


def test_sayilar(uretilen):
    _, kumeler = uretilen
    sayim = {ad: Counter(k.bolme for k in klipler) for ad, klipler in kumeler.items()}
    assert sayim["sessizlik"] == {"test": 6}
    assert sayim["sentetik_gurultu"] == {"dev": 36, "test": 72}
    assert sayim["kuyruk"] == SAYILAR and sayim["kisik"] == SAYILAR
    assert sentez.SAYILAR == {"dev": 100, "test": 400}


def test_ayni_girdi_ayni_baytlar(uretilen, tmp_path):
    veri, _ = uretilen
    _girdi_yaz(tmp_path)
    sentez.uret(tmp_path, SAYILAR)
    assert _baytlar(tmp_path) == _baytlar(veri)


def test_kaynak_id_bicimleri(uretilen):
    veri, kumeler = uretilen
    ebeveyn = {k.id: k for k in klipleri_oku(veri / "manifest" / "konusma.jsonl")}
    assert "sifir/30" in {k.kaynak_id for k in kumeler["sessizlik"]}
    assert "pembe/-45/15/1" in {k.kaynak_id for k in kumeler["sentetik_gurultu"]}
    for klip in kumeler["kuyruk"] + kumeler["kisik"]:
        assert klip.kaynak_id == ebeveyn[klip.ek["ebeveyn"][0]].kaynak_id


def test_kuyruk(uretilen):
    veri, kumeler = uretilen
    kullanim = {}
    for klip in kumeler["kuyruk"]:
        kullanim.setdefault(klip.ek["ebeveyn"][1], []).append(klip.kaynak_id)
        ses = sentez.wav_oku(veri / klip.yol)
        assert klip.sure_s == pytest.approx(2 + 10 - 0.05)
        assert 20 * np.log10(sentez.rms(ses[3 * HIZ :])) == pytest.approx(-35, abs=0.2)
    for cumleler in kullanim.values():
        assert len(cumleler) <= 2 and len(set(cumleler)) == len(cumleler)


def test_kisik_snr(uretilen):
    veri, kumeler = uretilen
    for klip in kumeler["kisik"]:
        ham = sentez.wav_oku(veri / "wav" / "konusma" / f"{klip.id.split('/')[1]}.wav")
        soz = sentez.dbfse_getir(ham, -45)
        fark = sentez.wav_oku(veri / klip.yol) - soz
        assert 20 * np.log10(sentez.rms(soz) / sentez.rms(fark)) == pytest.approx(5, abs=0.5)


def test_gurultu_duzeyi_ve_sessizlik(uretilen):
    veri, kumeler = uretilen
    for klip in kumeler["sentetik_gurultu"]:
        duzey = 20 * np.log10(sentez.rms(sentez.wav_oku(veri / klip.yol)))
        assert duzey == pytest.approx(klip.ek["dbfs"], abs=0.1)
    for klip in kumeler["sessizlik"]:
        assert not sentez.wav_oku(veri / klip.yol).any()


def test_yetersiz_kuyruk_hata_verir(tmp_path):
    _girdi_yaz(tmp_path)
    with pytest.raises(sentez.SentezHatasi):
        sentez.uret(tmp_path, {"dev": 7, "test": 6})  # 3 kuyruk en çok 6 klibe yeter

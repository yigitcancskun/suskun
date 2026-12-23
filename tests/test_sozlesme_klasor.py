import pytest
from test_sozlesme_kosu import kayit

from suskun.sozlesme import (
    Cikti,
    SozlesmeHatasi,
    ciktilari_yaz,
    kosu_klasoru_oku,
    kosu_yaz,
)


def klasor_yaz(kok, klasor="dev/silero", satir_sistemi="silero"):
    hedef = kok / klasor
    kosu_yaz(hedef / "kosu.json", kayit())  # sistem=silero, bolme=dev
    ciktilari_yaz(
        hedef / "cikti.jsonl", [Cikti("konusma/1", satir_sistemi, "", [], 1.0, None, None)]
    )
    return hedef


def test_klasorden_okunur(tmp_path):
    veri, ciktilar = kosu_klasoru_oku(klasor_yaz(tmp_path))
    assert veri == kayit() and ciktilar[0].id == "konusma/1"


@pytest.mark.parametrize(
    "secenekler, hata",
    [
        ({"klasor": "dev/ham"}, "klasör adı"),
        ({"klasor": "test/silero"}, "üst klasör"),
        ({"satir_sistemi": "ham"}, "satırında sistem"),
    ],
)
def test_ad_uyusmazligi_reddedilir(tmp_path, secenekler, hata):
    with pytest.raises(SozlesmeHatasi, match=hata):
        kosu_klasoru_oku(klasor_yaz(tmp_path, **secenekler))

"""A5 betiğinin GPU gerektirmeyen kısmı: klip listesine yazılan kayıtlar."""

import importlib.util
from pathlib import Path

import pytest

from suskun.sozlesme import SozlesmeHatasi, bolmeleri_dogrula

YOL = Path(__file__).resolve().parents[1] / "araclar" / "kalip_uret" / "uret.py"
spec = importlib.util.spec_from_file_location("kalip_uret", YOL)
uret = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uret)


def test_sekiz_ses_iki_genc_ses_dev():
    assert len(uret.SESLER) == 8
    bolmeler = {ses: uret.klip(ses, 1, "Abone olun.", 1.5).bolme for ses in uret.SESLER}
    assert {s for s, b in bolmeler.items() if b == "dev"} == {"kadin_genc", "erkek_genc"}


def test_referans_okunusu_degil_cumleyi_tutar():
    assert uret.okunus("Altyazı M.K.") == "altyazı em ka"
    kayit = uret.klip("kadin_yasli", 18, "Altyazı M.K.", 2.0)
    assert kayit.referans == "Altyazı M.K."
    assert kayit.kaynak_id == "kadin_yasli/18"


def test_bir_ses_iki_bolmede_olamaz():
    a = uret.klip("kadin_genc", 1, "Abone olun.", 1.5)
    b = uret.klip("kadin_genc", 2, "Teşekkürler.", 1.5)
    bolmeleri_dogrula([a, b])
    karisik = type(b)(**{**b.__dict__, "bolme": "test"})
    with pytest.raises(SozlesmeHatasi, match="kalip sesi"):
        bolmeleri_dogrula([a, karisik])

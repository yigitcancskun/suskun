from fractions import Fraction
from pathlib import Path

import pytest

from suskun.karar import (
    SAHIBE_SOR,
    KararYok,
    Rakip,
    asilan_sinirlar,
    karar_ver,
    kod,
    sinirlari_oku,
)
from suskun.olcum import Olcum

S = sinirlari_oku(Path(__file__).resolve().parents[1] / "configs" / "karar.toml")


def rakip(k="0.2", ust=0.5, asilan=()):
    return Rakip("r", Fraction(k), ust, ust, tuple(asilan))


@pytest.mark.parametrize(
    ("temel_k", "rakipler", "beklenen"),
    [
        ("0.099", [rakip("0", 0.01)], "SORUN_KUCUK"),
        ("0.10", [], "DEVAM"),  # tam %10 küçük sayılmaz
        ("0.5", [rakip("0.02", ust=0.05)], "RAKIP_COZUYOR"),  # üst sınır tam %5
        ("0.5", [rakip("0.2", ust=0.0501)], "DEVAM"),
        ("0.5", [rakip("0.15")], "RAKIP_YAKIN"),  # azalma tam %70
        ("0.5", [rakip("0.1501")], "DEVAM"),
        ("0.5", [rakip("0.02", ust=0.01, asilan=["wer"])], "DEVAM"),
        ("0.5", [rakip("0.15"), rakip("0.02", ust=0.04)], "RAKIP_COZUYOR"),  # üstteki kural önce
    ],
)
def test_dort_sonuc_ve_sinirlar(temel_k, rakipler, beklenen):
    assert kod(Fraction(temel_k), rakipler, S) == beklenen


def olcum(uydurma=40, etiket=0, wer_hata=100, silinen=10, yakalanan=120, n=400):
    """`uydurma`: K'de sayılan klip; `etiket`: yalnız K_tüm'de sayılan ek klip."""
    oranlar = {str(i): (i < uydurma, i < uydurma + etiket) for i in range(n)}
    return Olcum(
        gercek=oranlar,
        kuyruk=oranlar,
        konusma={"k": (wer_hata, 1000)},
        kisik={str(i): i < silinen for i in range(100)},
        kalip={str(i): i < yakalanan for i in range(150)},
    )


@pytest.mark.parametrize(
    ("alan", "tam_sinirda", "asan"),
    [
        ("yakalanan", 114, 113),  # kayıp tam %5 / üstü
        ("wer_hata", 105, 106),  # +0,5 puan / +0,6
        ("silinen", 12, 13),  # +2 puan / +3
    ],
)
def test_guvenlik_sinirlari(alan, tam_sinirda, asan):
    temel = olcum()
    assert asilan_sinirlar(olcum(**{alan: tam_sinirda}), temel, S) == []
    assert len(asilan_sinirlar(olcum(**{alan: asan}), temel, S)) == 1


def test_k_ve_k_tum_ayni_kod():
    karar = karar_ver(olcum(), {"r": olcum(uydurma=30)}, S)
    assert (karar.kod, karar.kod_k, karar.kod_k_tum) == ("DEVAM", "DEVAM", "DEVAM")


def test_k_ve_k_tum_farkli_kod_sahibine_sorulur():
    karar = karar_ver(olcum(), {"r": olcum(uydurma=2, etiket=100)}, S)
    assert (karar.kod, karar.kod_k, karar.kod_k_tum) == (SAHIBE_SOR, "RAKIP_COZUYOR", "DEVAM")


def test_yalniz_kalip_yuzunden_elenen():
    karar = karar_ver(olcum(), {"r": olcum(uydurma=0, yakalanan=100)}, S)
    assert karar.kod == "DEVAM" and karar.yalniz_kalip_yuzunden == ("r",)
    iki_sebep = karar_ver(olcum(), {"r": olcum(uydurma=0, yakalanan=100, wer_hata=200)}, S)
    assert iki_sebep.yalniz_kalip_yuzunden == ()


def test_kalip_gecerliligi():
    assert karar_ver(olcum(yakalanan=100), {}, S)
    with pytest.raises(KararYok, match="yedek motor"):
        karar_ver(olcum(yakalanan=99), {}, S)


def test_kuyrugun_ust_siniri_de_aranir():
    """`gercek` üst sınırı yeterli olsa da kuyruk yüksekse rakip sorunu çözmüş sayılmaz."""
    rakip = olcum(uydurma=0)
    rakip.kuyruk = {str(i): (i < 100, i < 100) for i in range(400)}
    assert karar_ver(olcum(uydurma=200), {"r": rakip}, S).kod == "DEVAM"


def test_temel_hic_kalip_yakalamazsa_sinir_atlanmaz():
    with pytest.raises(KararYok, match="hiçbirini yakalamadı"):
        asilan_sinirlar(olcum(yakalanan=0), olcum(yakalanan=0), S)


def test_dev_de_kalip_yoksa_kalip_siniri_atlanir():
    temel, sistem = olcum(), olcum()
    temel.kalip, sistem.kalip = {}, {}  # yedek motor
    assert asilan_sinirlar(sistem, temel, S) == []

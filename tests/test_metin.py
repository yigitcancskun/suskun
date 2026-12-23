from pathlib import Path

import pytest

from suskun.metin import filtrele, liste_oku, normallestir, ses_etiketi_mi

KOK = Path(__file__).resolve().parents[1]
ETIKETLER = liste_oku(KOK / "configs" / "etiketler.txt")


@pytest.mark.parametrize(
    ("girdi", "beklenen"),
    [
        ("Altyazı M.K.", "altyazı mk"),
        ("altyazı em ka", "altyazı mk"),
        ("İSTANBUL'da IŞIK", "istanbulda ışık"),
        ("Kâğıt, hâlâ!", "kağıt hala"),
        ("♪ Müzik ♪", "müzik"),
        (" ... ", ""),
        ("yem kabı", "yem kabı"),  # "em ka" yalnız tam kelimelerken birleşir
        ("m ka, em k, emk, mka", "mk mk mk mk"),
        ("Alt yazı emka.", "altyazı mk"),
        ("Alt yazıları açmayı unutmayın", "altyazıları açmayı unutmayın"),
        ("Alt yazılım, emkalı", "alt yazılım emkalı"),
        ("Hoşça kalın.", "hoşça kalın"),
    ],
)
def test_normallestirme(girdi, beklenen):
    assert normallestir(girdi) == beklenen


@pytest.mark.parametrize(
    ("metin", "etiket"),
    [
        ("♪ Müzik ♪", True),
        ("alkış müzik", True),
        ("[Müzik sesi] (Alkış)", True),
        ("müzik altyazı mk", False),
        ("abone olmayı unutmayın", False),
        ("...", False),
    ],
)
def test_ses_etiketi(metin, etiket):
    assert ses_etiketi_mi(metin, ETIKETLER) is etiket


KALIPLAR = ["Abone olmayı unutmayın.", "Altyazı M.K.", "Altyazı.", "Teşekkürler.", "Müzik"]


def test_filtre_yalniz_kalibi_siler():
    metin = "Bugün abone olmayı unutmayın dedi"
    assert filtrele([metin], KALIPLAR) == "Bugün dedi"
    assert filtrele(["Abonelik iptal edildi."], KALIPLAR) == "Abonelik iptal edildi."


def test_tek_kelimelik_kalip_yalniz_butun_bolutu_siler():
    assert filtrele(["Müzik dinliyorum"], KALIPLAR) == "Müzik dinliyorum"
    assert filtrele([" Müzik"], KALIPLAR) == ""
    assert filtrele([" Yarın gel.", " Teşekkürler."], KALIPLAR) == "Yarın gel."


def test_filtre_em_ka_ve_bolut_siniri():
    assert filtrele([" Altyazı M.K."], KALIPLAR) == ""
    assert filtrele([" Haber: abone olmayı", " unutmayın."], KALIPLAR) == "Haber: ."

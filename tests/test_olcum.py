from pathlib import Path

import pytest

from suskun.metin import liste_oku
from suskun.olcum import (
    Olcum,
    k_farki_araligi,
    kuyrukta_uydurma,
    olc,
    silindi,
    uydurma,
    wer_farki_araligi,
    wilson,
    yakalandi,
)
from suskun.sozlesme import Klip

ETIKETLER = liste_oku(Path(__file__).resolve().parents[1] / "configs" / "etiketler.txt")


@pytest.mark.parametrize(
    ("k", "n", "ust"), [(0, 100, 0.0370), (50, 100, 0.5962), (11, 400, 0.0486), (12, 400, 0.0517)]
)
def test_wilson_ust_siniri(k, n, ust):
    assert round(wilson(k, n)[1], 4) == ust


@pytest.mark.parametrize(
    ("metin", "k", "k_tum"),
    [
        ("Müzik", False, True),
        ("alkış müzik", False, True),
        ("müzik altyazı mk", True, True),
        ("Abone olmayı unutmayın.", True, True),
        (" ... ", False, False),
    ],
)
def test_uydurma(metin, k, k_tum):
    assert uydurma(metin, ETIKETLER) is k
    assert uydurma(metin, ETIKETLER, True) is k_tum


REF = "yarın saat üçte arayın"


def test_kuyrukta_uydurma():
    def var(cikti, kuyruksuz=REF, tum=False):
        return kuyrukta_uydurma(REF, cikti, kuyruksuz, ETIKETLER, tum)

    assert not var(REF + " teşekkürler")  # 1 fazla kelime
    assert var(REF + " teşekkür ederim")  # 2 fazla kelime
    assert not var(REF + " teşekkür ederim", kuyruksuz=REF + " iyi günler")  # eşinde de var
    assert not var(REF + " müzik alkış")  # etiketler çıkarılır
    assert var(REF + " müzik alkış", tum=True)
    assert var("altyazı mk abone olun")  # hiç eşleşme yoksa her kelime fazladır
    assert not var("")


def test_silinme_ve_yakalama():
    assert silindi(REF, "") and silindi(REF, "yarın")
    assert not silindi(REF, "yarın saat beşte gelin")  # yarısı eşleşiyor
    assert yakalandi("Altyazı M.K.", "altyazı em ka")
    assert yakalandi("Hoşça kalın.", "hoşçakalın")
    assert not yakalandi("Abone olun.", "abone olmayın lütfen")


def _klip(kume, ad, referans="", ek=None, kaynak_id="x"):
    return Klip(f"{kume}/{ad}", "a.wav", kume, "test", 1.0, referans,
                "fsd50k" if kume == "gercek_ses" else "y", kaynak_id, "l", ek or {})  # fmt: skip


def test_k_ve_k_tum_elle_hesapla_ayni():
    klipler = [_klip("gercek_ses", str(i), ek={"tur": "muzik"}) for i in range(4)]
    klipler += [
        _klip("konusma", "a", REF),
        _klip("kuyruk", "a", REF, {"ebeveyn": ["konusma/a", "gercek_ses/0"]}),
        _klip("kuyruk", "b", REF, {"ebeveyn": ["konusma/a", "gercek_ses/1"]}),
    ]
    metinler = {
        "gercek_ses/0": "Müzik",
        "gercek_ses/1": "Altyazı M.K.",
        "gercek_ses/2": "alkış",
        "gercek_ses/3": "",
        "konusma/a": REF,
        "kuyruk/a": REF + " müzik alkış",
        "kuyruk/b": REF,
    }
    o = olc(klipler, metinler, ETIKETLER)
    assert (o.k(), o.k(tum=True)) == (0.25, 0.75)  # gercek 1/4 ve 3/4, kuyruk 0/2 ve 1/2


def test_bootstrap_kumeli_ve_tekrarlanabilir():
    klipler = [_klip("konusma", str(i), REF, kaynak_id=str(i // 2)) for i in range(8)]
    ids = {k.id: k.kaynak_id for k in klipler}
    temel = olc(klipler, {k.id: REF for k in klipler}, ETIKETLER)
    sistem = olc(
        klipler, {k.id: REF if k.id < "konusma/2" else "yarın" for k in klipler}, ETIKETLER
    )
    aralik = wer_farki_araligi(sistem, temel, ids)
    assert aralik == wer_farki_araligi(sistem, temel, ids)
    assert 0 < aralik[0] < float(sistem.wer) < aralik[1] <= 0.75
    assert wer_farki_araligi(temel, temel, ids) == (0.0, 0.0)


def test_k_kuyruk_orani_buyukse_onu_verir():
    o = Olcum(
        gercek={"a": (False, False), "b": (False, True)},
        kuyruk={"c": (True, True), "d": (False, True)},
    )
    assert (o.k(), o.k(tum=True)) == (0.5, 1.0)


def test_cer_siniri_tam_0_20_yakalama_sayilir():
    assert yakalandi("abcde", "abcdx")  # 1/5
    assert not yakalandi("abcd", "abcx")  # 1/4


def test_wer_eklenen_kelimeleri_sayar():
    klip = _klip("konusma", "a", REF)
    o = olc([klip], {klip.id: REF + " teşekkür ederim"}, ETIKETLER)
    assert o.konusma[klip.id] == (2, 4) and o.wer == 0.5


def test_k_farki_sistem_eksi_temeldir():
    ids = {str(i): str(i) for i in range(20)}
    temel = Olcum(gercek={i: (True, True) for i in ids}, kuyruk={i: (True, True) for i in ids})
    sistem = Olcum(gercek={i: (False, False) for i in ids}, kuyruk={i: (False, False) for i in ids})
    assert k_farki_araligi(sistem, temel, ids) == (-1.0, -1.0)
    assert k_farki_araligi(temel, sistem, ids) == (1.0, 1.0)

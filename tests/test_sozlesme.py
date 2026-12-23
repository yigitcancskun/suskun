import json
from pathlib import Path

import pytest

from suskun.sozlesme import (
    Bolut,
    Cikti,
    Klip,
    SozlesmeHatasi,
    bolmeleri_dogrula,
    ciktilari_oku,
    ciktilari_yaz,
    klipleri_oku,
    klipleri_yaz,
)


def klip_sozlugu(**degisen):
    return {
        "id": "konusma/1",
        "yol": "wav/konusma/1.wav",
        "kume": "konusma",
        "bolme": "dev",
        "sure_s": 4.5,
        "referans": "Kâğıt hâlâ İstanbul'da.",
        "kaynak": "fleurs",
        "kaynak_id": "17",
        "lisans": "CC BY 4.0",
        "ek": {},
    } | degisen


# Kümeye göre geçerli kaynak_id (kalip: <konusmaci>/<cumle_no>).
KALIP_EK = {"konusmaci": "ses1", "cumle_no": 1}


def fsd_klip(ad, bolme, fsd_kimligi="42"):
    return Klip.sozlukten(
        klip_sozlugu(
            id=f"gercek_ses/{ad}",
            kume="gercek_ses",
            bolme=bolme,
            referans="",
            kaynak="fsd50k",
            kaynak_id=fsd_kimligi,
            ek={"tur": "muzik"},
        )
    )


def cikti_sozlugu(**degisen):
    return {
        "id": "konusma/1",
        "sistem": "ham",
        "metin": "Altyazı M.K.",
        "bolutler": [
            {
                "bas": 0.0,
                "son": 2.0,
                "metin": "Altyazı M.K.",
                "no_speech_prob": 0.4,
                "avg_logprob": -0.3,
            }
        ],
        "gecikme_ms": 120.5,
        "vad_konusma_s": None,
        "hata": None,
    } | degisen


def test_klip_yazilip_ayni_okunur(tmp_path):
    klipler = [
        Klip.sozlukten(klip_sozlugu()),
        Klip.sozlukten(
            klip_sozlugu(
                id="kalip/1",
                kume="kalip",
                kaynak_id="ses1/18",
                ek={"konusmaci": "ses1", "motor": "omnivoice", "cumle_no": 18},
            )
        ),
    ]
    yol = tmp_path / "manifest" / "x.jsonl"
    klipleri_yaz(yol, klipler)
    assert klipleri_oku(yol) == klipler
    ilk = yol.read_bytes()
    assert b"\r" not in ilk and "Kâğıt".encode() in ilk
    klipleri_yaz(yol, klipleri_oku(yol))
    assert yol.read_bytes() == ilk


def test_cikti_yazilip_ayni_okunur(tmp_path):
    ciktilar = [
        Cikti.sozlukten(cikti_sozlugu()),
        Cikti.sozlukten(
            cikti_sozlugu(id="konusma/2", metin="", bolutler=[], vad_konusma_s=0, hata="patladı")
        ),
    ]
    yol = tmp_path / "cikti.jsonl"
    ciktilari_yaz(yol, ciktilar)
    assert ciktilari_oku(yol) == ciktilar
    assert isinstance(ciktilari_oku(yol)[0].bolutler[0], Bolut)


@pytest.mark.parametrize(
    "sinif, sozluk", [(Klip, klip_sozlugu()), (Cikti, cikti_sozlugu())], ids=["klip", "cikti"]
)
def test_eksik_veya_fazla_alan_reddedilir(sinif, sozluk):
    for alan in sozluk:
        with pytest.raises(SozlesmeHatasi, match="eksik alan"):
            sinif.sozlukten({a: d for a, d in sozluk.items() if a != alan})
    with pytest.raises(SozlesmeHatasi, match="fazla alan"):
        sinif.sozlukten(sozluk | {"fazladan": 1})


def test_bolutte_eksik_alan_reddedilir():
    with pytest.raises(SozlesmeHatasi, match="eksik alan"):
        Cikti.sozlukten(cikti_sozlugu(bolutler=[{"bas": 0, "son": 1, "metin": "a"}]))


@pytest.mark.parametrize(
    "degisen",
    [
        {"kume": "kalip_insan", "id": "kalip_insan/1"},
        {"bolme": "train"},
        {"id": "kisik/1"},
        {"id": "konusma/"},
        {"yol": "C:/x.wav"},
        {"yol": "/x.wav"},
        {"yol": "wav\\x.wav"},
        {"yol": "../x.wav"},
        {"yol": "wav/../../x.wav"},
        {"sure_s": 0},
        {"sure_s": 30.01},
        {"sure_s": "4"},
        {"sure_s": float("nan")},
        {"sure_s": True},
        {"referans": None},
        {"kaynak_id": 17},
        {"ek": None},
        {"ek": {"bilinmeyen": 1}},
        {"ek": {"snr_db": None}},
        {"ek": {"tohum": 1.5}},
        {"ek": {"cumle_no": "3"}},
        {"ek": {"ebeveyn": "konusma/2"}},
        {"kume": "sessizlik", "id": "sessizlik/1", "kaynak_id": "sifir/5"},  # referans dolu
        {"kaynak_id": ""},
        {"referans": ""},
        {"referans": "  "},
        {"referans": "", "kume": "kalip", "id": "kalip/1", "ek": {"konusmaci": "s", "cumle_no": 1}},
        {"referans": "", "kume": "kisik", "id": "kisik/1", "ek": {"ebeveyn": ["konusma/1"]}},
        {
            "referans": "",
            "kume": "kuyruk",
            "id": "kuyruk/1",
            "ek": {"ebeveyn": ["konusma/1", "gercek_ses/a"]},
        },
    ],
)
def test_gecersiz_klip_reddedilir(degisen):
    with pytest.raises(SozlesmeHatasi):
        Klip.sozlukten(klip_sozlugu(**degisen))


@pytest.mark.parametrize(
    "degisen",
    [
        {"metin": None},
        {"bolutler": None},
        {"gecikme_ms": -1},
        {"gecikme_ms": "120"},
        {"vad_konusma_s": -1},
        {"hata": ""},
    ],
)
def test_gecersiz_cikti_reddedilir(degisen):
    with pytest.raises(SozlesmeHatasi):
        Cikti.sozlukten(cikti_sozlugu(**degisen))


def test_ayni_id_iki_kez_gecemez(tmp_path):
    klip = Klip.sozlukten(klip_sozlugu())
    with pytest.raises(SozlesmeHatasi, match="iki kez"):
        klipleri_yaz(tmp_path / "a.jsonl", [klip, klip])
    yol = tmp_path / "b.jsonl"
    yol.write_text((json.dumps(cikti_sozlugu()) + "\n") * 2, encoding="utf-8")
    with pytest.raises(SozlesmeHatasi, match="iki kez"):
        ciktilari_oku(yol)


def test_okuma_hatasi_satiri_soyler(tmp_path):
    yol = tmp_path / "a.jsonl"
    yol.write_text(json.dumps(klip_sozlugu()) + "\n{yarım", encoding="utf-8")
    with pytest.raises(SozlesmeHatasi, match=r"a\.jsonl:2"):
        klipleri_oku(yol)


def test_ayni_fsd50k_kimligi_iki_bolmede_olamaz():
    bolmeleri_dogrula([fsd_klip("a", "dev"), fsd_klip("b", "dev")])
    with pytest.raises(SozlesmeHatasi, match="gercek_ses kaynak_id"):
        bolmeleri_dogrula([fsd_klip("a", "dev"), fsd_klip("b", "test")])


def turetilen(kume, bolme, ebeveyn, kaynak_id="17"):
    return Klip.sozlukten(
        klip_sozlugu(
            id=f"{kume}/1", kume=kume, bolme=bolme, kaynak_id=kaynak_id, ek={"ebeveyn": ebeveyn}
        )
    )


def test_turetilen_klip_kaynaginin_bolmesinde_olmali():
    gurultu = fsd_klip("a", "dev")
    cumle = Klip.sozlukten(klip_sozlugu())
    ebeveyn = [cumle.id, gurultu.id]

    bolmeleri_dogrula([gurultu, cumle, turetilen("kuyruk", "dev", ebeveyn)])
    bolmeleri_dogrula([cumle, turetilen("kisik", "dev", [cumle.id])])
    with pytest.raises(SozlesmeHatasi, match="farklı bölmede"):
        bolmeleri_dogrula([gurultu, cumle, turetilen("kuyruk", "test", ebeveyn)])
    with pytest.raises(SozlesmeHatasi, match="listelerde yok"):
        bolmeleri_dogrula([cumle, turetilen("kuyruk", "dev", ebeveyn)])


@pytest.mark.parametrize(
    "kume, ek",
    [
        ("kuyruk", {}),
        ("kuyruk", {"ebeveyn": ["konusma/1"]}),
        ("kuyruk", {"ebeveyn": ["konusma/1", "konusma/2"]}),
        ("kuyruk", {"ebeveyn": ["konusma/1", "gercek_ses/a", "gercek_ses/b"]}),
        ("kisik", {}),
        ("kisik", {"ebeveyn": ["gercek_ses/a"]}),
        ("kisik", {"ebeveyn": ["konusma/1", "konusma/2"]}),
        ("kalip", {"cumle_no": 1}),
        ("kalip", {"konusmaci": "ses1"}),
        ("gercek_ses", {}),
        ("gercek_ses", {"tur": "music"}),
    ],
)
def test_kumeye_gore_zorunlu_ek(kume, ek):
    degisen = {"id": f"{kume}/1", "kume": kume, "ek": ek}
    if kume == "gercek_ses":
        degisen |= {"referans": "", "kaynak": "fsd50k"}
    with pytest.raises(SozlesmeHatasi, match=r"ek(\.|:)"):
        Klip.sozlukten(klip_sozlugu(**degisen))


def test_kalip_sesi_iki_bolmede_olamaz():
    def kalip(ad, bolme):
        return Klip.sozlukten(
            klip_sozlugu(
                id=f"kalip/{ad}",
                kume="kalip",
                bolme=bolme,
                kaynak_id=f"ses1/{ord(ad)}",
                ek={"konusmaci": "ses1", "cumle_no": ord(ad)},
            )
        )

    with pytest.raises(SozlesmeHatasi, match="kalip sesi"):
        bolmeleri_dogrula([kalip("a", "dev"), kalip("b", "test")])


def test_ayni_fleurs_cumlesi_iki_bolmede_olamaz():
    a = Klip.sozlukten(klip_sozlugu())
    b = Klip.sozlukten(klip_sozlugu(id="konusma/2", bolme="test"))
    with pytest.raises(SozlesmeHatasi, match="konusma kaynak_id"):
        bolmeleri_dogrula([a, b])


@pytest.mark.parametrize(
    "degisen", [{"son": -0.1}, {"no_speech_prob": 1.01}, {"no_speech_prob": -0.01}]
)
def test_gecersiz_bolut_reddedilir(degisen):
    bolut = cikti_sozlugu()["bolutler"][0] | degisen
    with pytest.raises(SozlesmeHatasi, match="bolut"):
        Cikti.sozlukten(cikti_sozlugu(bolutler=[bolut]))


def test_cok_baytli_harfin_ortasinda_kesilen_dosya(tmp_path):
    yol = tmp_path / "a.jsonl"
    ikinci = json.dumps(klip_sozlugu(id="konusma/2"), ensure_ascii=False).encode()
    kesik = ikinci[: ikinci.index("â".encode()) + 1]
    yol.write_bytes(json.dumps(klip_sozlugu()).encode() + b"\n" + kesik)
    with pytest.raises(SozlesmeHatasi, match=r"a\.jsonl:2"):
        klipleri_oku(yol)


def test_nan_avg_logprob_reddedilir():
    bolut = cikti_sozlugu()["bolutler"][0] | {"avg_logprob": float("nan")}
    with pytest.raises(SozlesmeHatasi, match="avg_logprob"):
        Cikti.sozlukten(cikti_sozlugu(bolutler=[bolut]))


def test_yazma_yarida_kesilince_eski_dosya_kalir(tmp_path, monkeypatch):
    yol = tmp_path / "a.jsonl"
    klipleri_yaz(yol, [Klip.sozlukten(klip_sozlugu())])
    eski = yol.read_bytes()

    def yarida_kes(self, icerik, **kw):
        self.write_bytes(icerik.encode()[:10])
        raise OSError("disk doldu")

    monkeypatch.setattr(Path, "write_text", yarida_kes)
    with pytest.raises(OSError, match="disk doldu"):
        klipleri_yaz(yol, [Klip.sozlukten(klip_sozlugu(id="konusma/2"))])
    assert yol.read_bytes() == eski


def test_gercek_ses_kaynagi_tam_olarak_fsd50k():
    gecerli = klip_sozlugu(
        kume="gercek_ses", id="gercek_ses/1", referans="", kaynak="fsd50k", ek={"tur": "muzik"}
    )
    Klip.sozlukten(gecerli)
    with pytest.raises(SozlesmeHatasi, match="kaynak:"):
        Klip.sozlukten(gecerli | {"kaynak": "FSD50K"})


@pytest.mark.parametrize(
    "kume, kaynak_id, ek",
    [
        ("kalip", "ses1/2", KALIP_EK),
        ("kalip", "17", KALIP_EK),
        ("sessizlik", "sifir", {}),
        ("sessizlik", "sifir/bes", {}),
        ("sentetik_gurultu", "beyaz/-60/5", {}),
        ("sentetik_gurultu", "beyaz/-60/5/bir", {}),
    ],
)
def test_yanlis_bicimli_kaynak_id_reddedilir(kume, kaynak_id, ek):
    referans = "" if kume != "kalip" else "Abone olun."
    with pytest.raises(SozlesmeHatasi, match="kaynak_id:"):
        Klip.sozlukten(
            klip_sozlugu(id=f"{kume}/1", kume=kume, referans=referans, kaynak_id=kaynak_id, ek=ek)
        )


@pytest.mark.parametrize(
    "kume, kaynak_id, ek",
    [
        ("kalip", "ses1/1", KALIP_EK),
        ("sessizlik", "sifir/5", {}),
        ("sentetik_gurultu", "ugultu/-60/5/0", {}),
    ],
)
def test_dogru_bicimli_kaynak_id_kabul_edilir(kume, kaynak_id, ek):
    referans = "" if kume != "kalip" else "Abone olun."
    Klip.sozlukten(
        klip_sozlugu(id=f"{kume}/1", kume=kume, referans=referans, kaynak_id=kaynak_id, ek=ek)
    )


def test_turetilen_klibin_kaynak_id_degeri_ebeveyninki_olmali():
    cumle = Klip.sozlukten(klip_sozlugu())
    with pytest.raises(SozlesmeHatasi, match="ile aynı olmalı"):
        bolmeleri_dogrula([cumle, turetilen("kisik", "dev", [cumle.id], kaynak_id="18")])


@pytest.mark.parametrize("kume", ["sessizlik", "sentetik_gurultu"])
def test_ayni_kumede_kaynak_id_iki_bolmede_olamaz(kume):
    kaynak_id = {"sessizlik": "sifir/5", "sentetik_gurultu": "beyaz/-60/5/0"}[kume]
    klipler = [
        Klip.sozlukten(
            klip_sozlugu(
                id=f"{kume}/{b}", kume=kume, bolme=b, referans="", kaynak_id=kaynak_id, ek={}
            )
        )
        for b in ("dev", "test")
    ]
    with pytest.raises(SozlesmeHatasi, match=f"{kume} kaynak_id"):
        bolmeleri_dogrula(klipler)


def test_yukleyici_istege_bagli_ek_alanidir():
    assert Klip.sozlukten(klip_sozlugu(ek={"yukleyici": "ali"})).ek["yukleyici"] == "ali"
    assert "yukleyici" not in Klip.sozlukten(klip_sozlugu()).ek


@pytest.mark.parametrize("deger", ["", None, 7, ["ali"]])
def test_bos_veya_yanlis_turde_yukleyici_reddedilir(deger):
    with pytest.raises(SozlesmeHatasi, match="ek.yukleyici"):
        Klip.sozlukten(klip_sozlugu(ek={"yukleyici": deger}))

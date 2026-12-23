from types import SimpleNamespace

import numpy as np
import pytest

from suskun.kosucu import KOK, KosuHatasi, klasorleri_coz, kos, sistem_coz, toml_oku
from suskun.sozlesme import Klip, ciktilari_oku, kosu_oku

SISTEMLER = toml_oku(KOK / "configs" / "sistemler.toml")
ORTAM = {
    "model": {"ad": "d/m", "commit": "c", "yerel_yol": None, "hesap_turu": "float16"},
    "gpu": {"ad": "kart", "surucu": "1", "toplam_mib": 8151},
    "ortam": {
        "isletim_sistemi": "W",
        "python": "3.12",
        "paketler": {"faster-whisper": "1", "ctranslate2": "4", "onnxruntime": "1", "numpy": "2"},
    },
    "git": {"commit": "a" * 40, "temiz": True},
}


def bos_kart():
    return {"once_mib": 1300, "once_yuk": 1.0}


def manifest(sha="aaa", n=5):
    return [{"kume": "konusma", "yol": "manifest/konusma.jsonl", "sha256": sha, "klip_sayisi": n}]


def klipler(n):
    return [
        Klip(f"konusma/{i}", f"w/{i}.wav", "konusma", "dev", 1.0, "a", "f", str(i), "l", {})
        for i in range(n)
    ]


def ses_oku(klip):
    ses = np.zeros(16000, dtype=np.float32)
    ses[0] = int(klip.kaynak_id) + 1  # sahte model hangi klip olduğunu buradan bilir
    return ses


class SahteModel:
    def __init__(self, patlayan=(), kesilen=None):
        self.cagrilar, self.patlayan, self.kesilen = [], set(patlayan), kesilen

    def transcribe(self, ses, **ayarlar):
        no = int(ses[0]) - 1
        if no < 0:  # ısınma veya kesilmiş ses
            return iter([]), None
        self.cagrilar.append(no)
        if no == self.kesilen:
            raise KeyboardInterrupt
        if no in self.patlayan:
            raise RuntimeError("patladı")
        bolut = SimpleNamespace(
            start=0.0,
            end=1.0,
            text=f" klip {no}",
            no_speech_prob=0.1,
            avg_logprob=-0.2,
            words=None,
        )
        return iter([bolut]), None


def calistir(
    klasor, model, n=5, sistem="ham", bolme="dev", sha="aaa", olc=bos_kart, ortam=ORTAM, **kw
):
    cozulen = sistem_coz(sistem, SISTEMLER, {"temel": "ham"})
    return kos(
        klipler(n),
        manifest(sha, n),
        cozulen,
        bolme,
        klasor,
        lambda: model,
        ses_oku,
        ortam,
        olc,
        **kw,
    )


def test_yarida_kesilen_kosu_her_klibi_tam_bir_kez_yazar(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        calistir(tmp_path, SahteModel(kesilen=3))
    yarim = kosu_oku(tmp_path / "kosu.json")
    assert yarim["durum"] == "suruyor" and yarim["bitis"] is None
    assert yarim["sayim"]["yazilan"] == 3
    with open(tmp_path / "cikti.jsonl", "a", encoding="utf-8") as dosya:
        dosya.write('{"id": "konusma/3", "sis')  # yazarken ölmüş gibi yarım satır
    model = SahteModel()
    sonuc = calistir(tmp_path, model)
    assert model.cagrilar == [3, 4]
    ciktilar = ciktilari_oku(tmp_path / "cikti.jsonl")
    assert [c.id for c in ciktilar] == [f"konusma/{i}" for i in range(5)]
    assert ciktilar[4].metin == "klip 4"
    assert sonuc["durum"] == "bitti" and sonuc["oturum_sayisi"] == 2
    assert sonuc["sayim"] == {"beklenen": 5, "yazilan": 5, "hatali": 0, "isinma": 0}
    assert kosu_oku(tmp_path / "kosu.json") == sonuc
    # Bitmiş koşu yeniden çağrılınca hiçbir şey değişmez.
    assert calistir(tmp_path, SahteModel()) == sonuc


def test_klip_hatasi_yazilir_kosu_surer_ve_sonra_yeniden_denenir(tmp_path):
    sonuc = calistir(tmp_path, SahteModel(patlayan={1}))
    ciktilar = {c.id: c for c in ciktilari_oku(tmp_path / "cikti.jsonl")}
    assert len(ciktilar) == 5 and sonuc["sayim"]["hatali"] == 1
    assert ciktilar["konusma/1"].hata == "RuntimeError: patladı"
    assert ciktilar["konusma/1"].metin == "" and ciktilar["konusma/2"].hata is None

    model = SahteModel()
    assert calistir(tmp_path, model)["sayim"]["hatali"] == 0
    assert model.cagrilar == [1]
    assert len(ciktilari_oku(tmp_path / "cikti.jsonl")) == 5


def test_ayar_veya_klip_listesi_degisirse_reddeder(tmp_path):
    calistir(tmp_path, SahteModel())
    once = (tmp_path / "cikti.jsonl").read_bytes()
    with pytest.raises(KosuHatasi, match="manifestler"):
        calistir(tmp_path, SahteModel(), sha="bbb")
    with pytest.raises(KosuHatasi, match="cozumleme"):
        cozulen = sistem_coz("ham", SISTEMLER, None)
        cozulen["cozumleme"]["beam_size"] = 1
        kos(klipler(5), manifest(), cozulen, "dev", tmp_path, SahteModel, ses_oku, ORTAM, bos_kart)
    assert (tmp_path / "cikti.jsonl").read_bytes() == once


@pytest.mark.parametrize(
    "olcum", [{"once_mib": 2001, "once_yuk": 0}, {"once_mib": 1300, "once_yuk": 11}]
)
def test_kart_mesgulken_hiz_kosusu_baslamaz(tmp_path, olcum):
    model = SahteModel()
    with pytest.raises(KosuHatasi, match="kart meşgul"):
        calistir(tmp_path, model, bolme="hiz", olc=lambda: olcum)
    assert model.cagrilar == [] and not list(tmp_path.iterdir())


def test_yarida_kalan_hiz_kosusu_bastan_baslar(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        calistir(tmp_path, SahteModel(kesilen=3), bolme="hiz")
    model = SahteModel()
    sonuc = calistir(tmp_path, model, bolme="hiz")
    assert model.cagrilar == [0, 1, 2, 3, 4]
    assert sonuc["oturum_sayisi"] == 1 and sonuc["sayim"]["isinma"] == 5


def test_hatali_bitmis_hiz_kosusu_bastan_baslar(tmp_path):
    assert calistir(tmp_path, SahteModel(patlayan={1}), bolme="hiz")["sayim"]["hatali"] == 1
    once = (tmp_path / "cikti.jsonl").read_bytes()
    with pytest.raises(KosuHatasi, match="kart meşgul"):
        mesgul = {"once_mib": 2001, "once_yuk": 0}
        calistir(tmp_path, SahteModel(), bolme="hiz", olc=lambda: mesgul)
    assert (tmp_path / "cikti.jsonl").read_bytes() == once  # hatalı satır silinmedi

    model = SahteModel()
    sonuc = calistir(tmp_path, model, bolme="hiz")
    assert model.cagrilar == [0, 1, 2, 3, 4]
    assert sonuc["oturum_sayisi"] == 1 and sonuc["sayim"]["hatali"] == 0
    assert len(ciktilari_oku(tmp_path / "cikti.jsonl")) == 5
    # Hatasız bitmiş hız koşusu olduğu gibi kalır.
    model = SahteModel()
    assert calistir(tmp_path, model, bolme="hiz") == sonuc and model.cagrilar == []


@pytest.mark.parametrize("bolme", ["test", "dev"])
def test_baska_commit_ile_yalniz_test_kosusu_surdurulemez(tmp_path, bolme):
    yeni = ORTAM | {"git": {"commit": "b" * 40, "temiz": True}}
    with pytest.raises(KeyboardInterrupt):
        calistir(tmp_path, SahteModel(kesilen=3), bolme=bolme)
    if bolme == "dev":
        assert calistir(tmp_path, SahteModel(), bolme=bolme, ortam=yeni)["durum"] == "bitti"
        return
    once = (tmp_path / "cikti.jsonl").read_bytes(), (tmp_path / "kosu.json").read_bytes()
    with pytest.raises(KosuHatasi, match=f"{'a' * 40}.*{'b' * 40}"):
        calistir(tmp_path, SahteModel(), bolme=bolme, ortam=yeni)
    assert once == ((tmp_path / "cikti.jsonl").read_bytes(), (tmp_path / "kosu.json").read_bytes())
    # Aynı commit sürdürür; bitmiş koşu başka commit'ten çağrılınca değişmeden döner.
    sonuc = calistir(tmp_path, SahteModel(), bolme=bolme)
    assert calistir(tmp_path, SahteModel(), bolme=bolme, ortam=yeni) == sonuc


def test_vad_konusma_bulamazsa_model_cagrilmaz(tmp_path):
    model = SahteModel()
    calistir(tmp_path, model, sistem="silero", kesici=lambda ses, vad: [])
    assert model.cagrilar == []
    ciktilar = ciktilari_oku(tmp_path / "cikti.jsonl")
    assert all(c.metin == "" and c.bolutler == [] and c.vad_konusma_s == 0 for c in ciktilar)
    assert kosu_oku(tmp_path / "kosu.json")["vad"]["bitis_esigi"] == 0.35


def test_vad_bolut_zamanlari_asil_sese_cevrilir(tmp_path):
    class Model:
        def transcribe(self, ses, **ayarlar):
            assert ayarlar["vad_filter"] is False
            bolut = SimpleNamespace(
                start=0.0, end=0.25, text=" a", no_speech_prob=0.1, avg_logprob=-0.2, words=None
            )
            return iter([bolut] if len(ses) == 8000 else []), None

    calistir(
        tmp_path, Model(), n=1, sistem="silero", kesici=lambda s, v: [{"start": 8000, "end": 16000}]
    )
    (cikti,) = ciktilari_oku(tmp_path / "cikti.jsonl")
    assert (cikti.bolutler[0].bas, cikti.bolutler[0].son) == (0.5, 0.75)
    assert cikti.vad_konusma_s == 0.5


def test_sistem_adlari():
    secim = {
        "temel": "ham_serbest",
        "ham_serbest_zaman_damgasi": False,
        "silero_ayarli": {"esik": 0.7, "en_az_konusma_ms": 250},
    }

    def coz(ad):
        return sistem_coz(ad, SISTEMLER, secim)

    ham = coz("ham")
    assert ham["cozumleme"]["suppress_blank"] and not ham["cozumleme"]["without_timestamps"]
    assert ham["cozumleme"]["no_speech_threshold"] is None
    assert coz("ham_serbest")["cozumleme"] == coz("ham_serbest_zd0")["cozumleme"]
    assert coz("yerlesik")["cozumleme"]["no_speech_threshold"] == 0.6
    assert coz("yerlesik")["cozumleme"]["suppress_blank"] is False
    assert coz("silero_ayarli")["vad"] == coz("silero_e70_k250")["vad"]
    assert coz("silero_e50_k0")["vad"] == coz("silero")["vad"]
    assert coz("ten_e90_k0")["vad"]["ad"] == "ten"
    assert coz("ham_serbest_zd0")["cozumleme"]["beam_size"] == 1
    assert coz("ham_serbest_zd1")["cozumleme"]["beam_size"] == 5
    assert coz("ham_zd0")["cozumleme"]["beam_size"] == 5
    zd1, zd0 = coz("mubit_zd1"), coz("mubit_zd0")
    assert zd1["model"] == zd0["model"] == "mubit"
    assert zd1["cozumleme"] == ham["cozumleme"]
    assert zd0["cozumleme"] == coz("ham_serbest_zd0")["cozumleme"]
    for damgali, beklenen in ((True, zd1), (False, zd0)):
        secilen = sistem_coz("mubit", SISTEMLER, {"mubit_zaman_damgasi": damgali})
        assert secilen["sistem"] == "mubit" and secilen["cozumleme"] == beklenen["cozumleme"]
    with pytest.raises(KosuHatasi, match="mubit_zaman_damgasi"):
        sistem_coz("mubit", SISTEMLER, {"temel": "ham"})
    for ad in ("kelime", "silero_kelime", "yok_boyle"):
        with pytest.raises(KosuHatasi):
            coz(ad)
    with pytest.raises(KosuHatasi, match="secim.toml"):
        sistem_coz("silero", SISTEMLER, None)


def test_silero_mubit_vadi_silero_ayarli_cozumlemesi_mubit():
    secim = toml_oku(KOK / "configs" / "secim.toml")
    birlikte = sistem_coz("silero_mubit", SISTEMLER, secim)
    mubit, silero = (sistem_coz(ad, SISTEMLER, secim) for ad in ("mubit", "silero_ayarli"))
    assert (birlikte["model"], birlikte["cozumleme"]) == (mubit["model"], mubit["cozumleme"])
    assert birlikte["vad"] == silero["vad"]
    assert (birlikte["vad"]["esik"], birlikte["vad"]["en_az_konusma_ms"]) == (0.7, 250)


def test_secenek_verilmezse_klasorler_eskisi_gibi():
    assert klasorleri_coz("data", "runs/asama1", ["ham", "mubit"]) == (
        (KOK / "data").resolve(),
        (KOK / "runs" / "asama1").resolve(),
    )


@pytest.mark.parametrize(
    ("veri", "cikti", "sistem"),
    [
        ("data/ek1", "runs/asama1", "ham"),
        ("data", "runs/asama1", "silero_mubit"),
        ("data/ek1", "runs/asama1/ek", "ham"),
    ],
)
def test_ek_olcum_asama1_klasorune_yazmaz(veri, cikti, sistem):
    with pytest.raises(KosuHatasi, match="asama1"):
        klasorleri_coz(veri, cikti, [sistem])

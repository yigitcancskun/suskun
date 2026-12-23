"""Elle yazılmış küçük örnek koşudan uçtan uca seçim ve rapor (tests/ornek/)."""

import json
import shutil
import tomllib
from pathlib import Path

import pytest

from suskun import kosucu, rapor
from suskun.sozlesme import Bolut, Cikti, ciktilari_yaz, klipleri_oku, kosu_yaz

KOK = Path(__file__).resolve().parents[1]
ORNEK = KOK / "tests" / "ornek"
with open(ORNEK / "ciktilar.toml", "rb") as dosya:
    CIKTILAR = tomllib.load(dosya)


# Koşular bu seçimle yapılmış sayılır; örnek verinin seçtiği ayarlarla aynıdır.
KURULUS_SECIMI = {
    "temel": "ham",
    "ham_serbest_zaman_damgasi": True,
    "mubit_zaman_damgasi": True,
    "silero_ayarli": {"esik": 0.5, "en_az_konusma_ms": 0},
}


def kosu_kur(
    kok, bolme, sistem, metinler=None, secim=None, veri="data", cikti="runs/asama1", **degisen
):
    """`metinler` dışındaki kliplerde çıktı referanstır."""
    depo = rapor.Depo(kok, veri, cikti)
    sistemler = kosucu.toml_oku(kok / "configs" / "sistemler.toml")
    cozulen = kosucu.sistem_coz(sistem, sistemler, secim or KURULUS_SECIMI)
    klipler = depo.hiz_klipleri() if bolme == "hiz" else depo.bolme(bolme)
    ciktilar = []
    isinma = {k.id for k in klipler[: rapor.HIZ_ISINMA]} if bolme == "hiz" else set()
    for klip in klipler:
        metin = (metinler or {}).get(klip.id, klip.referans)
        bolutler = [Bolut(0.0, 1.0, metin, 0.1, -0.1)] if metin else []
        gecikme = 100_000.0 if klip.id in isinma else 100.0 * klip.sure_s
        ciktilar.append(Cikti(klip.id, sistem, metin, bolutler, gecikme, None, None))
    kayit = {
        "sozlesme_surumu": 1, "sistem": sistem, "bolme": bolme, "durum": "bitti",
        "baslangic": "2026-01-01T00:00:00+00:00", "bitis": "2026-01-01T00:01:00+00:00",
        "oturum_sayisi": 1,
        "model": kosucu.model_kaydi(sistemler["model"][cozulen["model"]]),
        "cozumleme": cozulen["cozumleme"],
        "vad": cozulen["vad"],
        "manifestler": [
            {"kume": kume, "yol": f"manifest/{kume}.jsonl", "sha256": sha,
             "klip_sayisi": sum(k.kume == kume for k in klipler)}
            for kume, sha in depo.sha.items()
            if bolme != "hiz" or kume == "konusma"
        ],
        "sayim": {"beklenen": len(klipler), "yazilan": len(klipler), "hatali": 0,
                  "isinma": len(isinma)},
        "bellek": {"once_mib": 1330, "tepe_mib": 3930, "ornekleme_ms": 50},
        "gpu": {"ad": "g", "surucu": "s", "toplam_mib": 8151, "once_yuk": 0},
        "ortam": {"isletim_sistemi": "w", "python": "3.12",
                  "paketler": dict.fromkeys(
                      ("faster-whisper", "ctranslate2", "onnxruntime", "numpy"), "1")},
        "git": {"commit": "0" * 40, "temiz": True},
    } | degisen  # fmt: skip
    klasor = depo.klasor(bolme, sistem)
    ciktilari_yaz(klasor / "cikti.jsonl", ciktilar)
    kosu_yaz(klasor / "kosu.json", kayit)


def dev_kur(kok):
    ham = CIKTILAR["dev"]["ham"]
    sessiz = {f"gercek_ses/d{i}": "" for i in (2, 3, 4)}
    for sistem in ("ham", *rapor.HAM_SERBEST_ADAYLARI, *rapor.MUBIT_ADAYLARI):
        kosu_kur(kok, "dev", sistem, ham)
    kosu_kur(kok, "dev", "ham_zd0", sessiz)  # K=0 ama yalnız tanı için
    for ad in rapor.izgara_adlari("silero"):
        kosu_kur(kok, "dev", ad, ham | {"gercek_ses/d3": "", "gercek_ses/d4": ""} if "e50" not in ad
                 else sessiz | {"gercek_ses/d2": "Altyazı M.K."})  # fmt: skip
    # En düşük K, ama kısık konuşmayı siliyor: güvenli değil.
    kosu_kur(kok, "dev", "silero_e70_k0", sessiz | {"kisik/d1": ""})


def kosulari_kur(kok):
    ham = CIKTILAR["test"]["ham"]
    iyi = ham | CIKTILAR["test"]["iyi"]
    for sistem in ("ham", "ham_serbest", "yerlesik"):
        kosu_kur(kok, "test", sistem, ham)
    for sistem in ("silero", "silero_ayarli", "mubit"):
        kosu_kur(kok, "test", sistem, iyi)
    kosu_kur(kok, "hiz", "ham")


@pytest.fixture
def kok(tmp_path):
    shutil.copytree(ORNEK / "manifest", tmp_path / "data" / "manifest")
    shutil.copytree(KOK / "configs", tmp_path / "configs", ignore=shutil.ignore_patterns("secim*"))
    dev_kur(tmp_path)
    kosulari_kur(tmp_path)
    return tmp_path


def secim(kok):
    rapor.main(["secim", "--kok", str(kok)])
    with open(kok / "configs" / "secim.toml", "rb") as dosya:
        return tomllib.load(dosya)


def karar(kok):
    rapor.main(["karar", "--kok", str(kok)])
    reports = kok / "reports"
    return (reports / "asama1.md").read_text(encoding="utf-8"), json.loads(
        (reports / "karar.json").read_text(encoding="utf-8")
    )


def test_ornek_listeler_sozlesmeye_uyuyor():
    assert sum(len(klipleri_oku(d)) for d in (ORNEK / "manifest").glob("*.jsonl")) == 35


def test_iki_cagrili_secim(kok):
    ilk = secim(kok)
    assert ilk == {"temel": "ham", "ham_serbest_zaman_damgasi": True}  # ham_zd0 seçilmedi
    ikinci = secim(kok)
    assert ikinci == ilk | {
        "mubit_zaman_damgasi": True,  # eşitlikte damga açık
        "silero_ayarli": {"esik": 0.5, "en_az_konusma_ms": 0},  # eşitlikte düşük eşik, kısa süre
    }


def test_kosucu_yazilan_secimi_okur(kok):
    secim(kok)
    ayarlar = secim(kok)
    with open(KOK / "configs" / "sistemler.toml", "rb") as dosya:
        sistemler = tomllib.load(dosya)
    adlar = [*rapor.OLCULEN[:-2], "mubit", *rapor.izgara_adlari("silero")]
    for ad in adlar:  # ten_ayarli hariç: örnekte TEN ölçülmedi
        assert kosucu.sistem_coz(ad, sistemler, ayarlar)["sistem"] == ad


def test_ham_serbest_dusuk_k_ile_temel_olur(kok):
    kosu_kur(kok, "dev", "ham_serbest_zd0", {"gercek_ses/d2": "uydurma cümle"})
    assert secim(kok) == {"temel": "ham_serbest", "ham_serbest_zaman_damgasi": False}


def test_guvensiz_ham_serbest_temel_olmaz(kok):
    kosu_kur(kok, "dev", "ham_serbest_zd0", {"kalip/d1": "", "gercek_ses/d2": "uydurma cümle"})
    assert secim(kok)["temel"] == "ham"


def test_mubit_dusuk_k_damgasiz(kok):
    kosu_kur(kok, "dev", "mubit_zd0", {})
    secim(kok)
    assert secim(kok)["mubit_zaman_damgasi"] is False


def test_uctan_uca_rapor(kok):
    secim(kok)
    secim(kok)
    metin, veri = karar(kok)
    assert metin.splitlines()[2].startswith("**DEVAM**")
    assert "Bu sonuç yapay kalıp seslerine dayanıyor." in metin
    assert veri["yalniz_kalip_yuzunden"] == ["kelime", "silero_kelime"]
    # Karar ve tablo önce gelir; kayıp klipler sayısı yazan kapalı bölümlerdedir.
    assert metin.index("## Ana tablo") < metin.index("<details>")
    assert metin.count("<details>") == metin.count("</details>") == 2
    assert "<code>kelime</code> yalnızca kalıp kaybı yüzünden elendi: 3 klip" in metin
    assert metin.count("- `kalip/t1`: Abone olmayı unutmayın. → (boş)") == 2
    # Örnekte no_speech_prob 0,1 ve TEN yok: koşuya özgü sınır satırları yazılmaz.
    assert "`yerlesik`, `ham` ile aynı çıktı" not in metin and "0,7 eşiği" not in metin
    assert (veri["kod_k"], veri["kod_k_tum"], veri["temel"]) == ("DEVAM", "DEVAM", "ham")
    assert veri["olculemeyen"] == ["ten_ayarli"] and "`ten_ayarli` ölçülemedi." in metin
    assert len(veri["sistemler"]) == 8
    ham, kelime = veri["sistemler"]["ham"], veri["sistemler"]["kelime"]
    assert (ham["k"], ham["k_tum"]) == (0.75, 1.0)
    # Liste dosyası ve dev'de 3 kez üretilen "çok güzel bir gün" silinir; etiket kalır.
    assert (kelime["k"], kelime["k_tum"]) == (0.0, 0.25)
    assert ham["maliyet"] == {"hiz_medyan": 0.1, "hiz_p95": 0.1, "bellek_mib": 2600}
    assert kelime["maliyet"] == ham["maliyet"]
    assert "2600 MiB" in metin and "ölçülmedi" in metin and "✗" in metin
    assert (kok / "reports" / "grafik.png").stat().st_size > 10_000


def test_yerlesik_siniri_olasilik_sifirsa_yazilir(kok):
    yol = kok / "runs" / "asama1" / "test" / "yerlesik" / "cikti.jsonl"
    eski = yol.read_text(encoding="utf-8")
    yol.write_text(eski.replace('"no_speech_prob": 0.1', '"no_speech_prob": 0.0'), encoding="utf-8")
    secim(kok)
    secim(kok)
    assert "`yerlesik`, `ham` ile aynı çıktı" in karar(kok)[0]


def test_hiz_kosusu_yoksa_karar_uretilir(kok):
    shutil.rmtree(kok / "runs" / "asama1" / "hiz")
    secim(kok)
    secim(kok)
    assert karar(kok)[1]["sistemler"]["ham"]["maliyet"] is None


def satirlari_degistir(kok, islem):
    yol = kok / "runs" / "asama1" / "test" / "mubit" / "cikti.jsonl"
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yol.write_text("".join(islem(satirlar)), encoding="utf-8")


def hatali_yap(satirlar):
    kayit = json.loads(satirlar[0]) | {"hata": "RuntimeError: x"}
    return [json.dumps(kayit, ensure_ascii=False) + "\n", *satirlar[1:]]


@pytest.mark.parametrize(
    ("bozma", "mesaj"),
    [
        (lambda k: satirlari_degistir(k, hatali_yap), "hatalı klip"),
        (lambda k: satirlari_degistir(k, lambda s: s[1:]), "1 klip eksik"),
        (lambda k: satirlari_degistir(k, lambda s: [*s, s[0]]), "iki kez"),
        (lambda k: kosu_kur(k, "test", "mubit", durum="suruyor", bitis=None), "bitmemiş"),
        (lambda k: shutil.rmtree(k / "runs" / "asama1" / "test" / "mubit"), "koşu yok"),
        (
            lambda k: (k / "data" / "manifest" / "sessizlik.jsonl").write_bytes(
                (k / "data" / "manifest" / "sessizlik.jsonl").read_bytes() + b"\n"
            ),
            "klip listesi farklı",
        ),
    ],
)
def test_bozuk_kosuda_karar_uretilmez(kok, bozma, mesaj):
    secim(kok)
    secim(kok)
    bozma(kok)
    with pytest.raises(SystemExit, match=f"Karar üretilmedi.*{mesaj}"):
        rapor.main(["karar", "--kok", str(kok)])
    assert not (kok / "reports").exists()


def kaydi_degistir(kok, sistem, degistir, bolme="test"):
    yol = kok / "runs" / "asama1" / bolme / sistem / "kosu.json"
    kayit = json.loads(yol.read_text(encoding="utf-8"))
    degistir(kayit)
    yol.write_text(json.dumps(kayit), encoding="utf-8")


def isin_bir(kok):
    kaydi_degistir(kok, "silero_ayarli", lambda k: k["cozumleme"].update(beam_size=1))


def mubit_modeli(kok):
    sistemler = kosucu.toml_oku(kok / "configs" / "sistemler.toml")
    mubit = kosucu.model_kaydi(sistemler["model"]["mubit"])
    kaydi_degistir(kok, "ham", lambda k: k.update(model=mubit))


def esik_degisti(kok):
    yol = kok / "configs" / "secim.toml"
    metin = yol.read_text(encoding="utf-8")
    assert "esik = 0.5\n" in metin
    yol.write_text(metin.replace("esik = 0.5\n", "esik = 0.7\n"), encoding="utf-8")


@pytest.mark.parametrize(
    ("bozma", "mesaj"),
    [
        (isin_bir, r"test/silero_ayarli: ayar farklı: cozumleme\.beam_size: 1 \(beklenen 5\)"),
        (mubit_modeli, r"test/ham: ayar farklı: model\.ad: 'MubitLabs/"),
        (esik_degisti, r"test/silero_ayarli: ayar farklı: .*vad\.esik: 0\.5 \(beklenen 0\.7\)"),
        (
            lambda k: kaydi_degistir(k, "ham", lambda x: x["cozumleme"].update(beam_size=1), "hiz"),
            r"hiz/ham: ayar farklı: cozumleme\.beam_size",
        ),
        (
            lambda k: kaydi_degistir(k, "ham", lambda x: x["cozumleme"].update(beam_size=1), "dev"),
            r"dev/ham: ayar farklı: cozumleme\.beam_size",
        ),
    ],
)
def test_baska_ayarla_yapilmis_kosuda_karar_uretilmez(kok, bozma, mesaj):
    secim(kok)
    secim(kok)
    bozma(kok)
    with pytest.raises(SystemExit, match=f"Karar üretilmedi: {mesaj}"):
        rapor.main(["karar", "--kok", str(kok)])
    assert not (kok / "reports").exists()


@pytest.mark.parametrize(
    ("eski", "yeni", "alan"),
    [
        ('temel = "ham"', 'temel = "ham_serbest"', "temel"),
        (
            "ham_serbest_zaman_damgasi = true",
            "ham_serbest_zaman_damgasi = false",
            "ham_serbest_zaman_damgasi",
        ),
    ],
)
def test_ikinci_cagri_dev_ile_uyusmayan_secimde_durur(kok, eski, yeni, alan):
    secim(kok)
    yol = kok / "configs" / "secim.toml"
    metin = yol.read_text(encoding="utf-8")
    assert eski in metin
    yol.write_text(metin.replace(eski, yeni), encoding="utf-8")
    once = yol.read_bytes()
    with pytest.raises(SystemExit, match=rf"uyuşmuyor \({alan}: .*silip `rapor secim`"):
        rapor.main(["secim", "--kok", str(kok)])
    assert yol.read_bytes() == once


def test_dev_verisi_degisince_ikinci_cagri_durur(kok):
    secim(kok)
    kosu_kur(kok, "dev", "ham_serbest_zd1", {"gercek_ses/d2": "uydurma cümle"})
    with pytest.raises(SystemExit, match="uyuşmuyor .temel: 'ham' .beklenen 'ham_serbest'"):
        rapor.main(["secim", "--kok", str(kok)])


# `dev`'de `ham`'ın K'sini düşüren ama kaliteyi bozan çıktılar.
SESSIZ = {f"gercek_ses/d{i}": "" for i in (2, 3, 4)}
WER_BOZUK = SESSIZ | {"konusma/d1": "bambaşka sözler"}
SILEN = SESSIZ | {"kisik/d1": ""}


@pytest.mark.parametrize("bozuk", [WER_BOZUK, SILEN], ids=["wer", "kisik"])
def test_kaliteyi_bozan_ham_serbest_temel_olmaz(kok, bozuk):
    for aday in rapor.HAM_SERBEST_ADAYLARI:
        kosu_kur(kok, "dev", aday, bozuk)
    assert secim(kok)["temel"] == "ham"


@pytest.mark.parametrize("bozuk", [WER_BOZUK, SILEN], ids=["wer", "kisik"])
def test_ham_serbest_adaylarindan_guvenli_olan_secilir(kok, bozuk):
    # Damga açık aday daha düşük K'li ama güvensiz; damgasız aday güvenli.
    kosu_kur(kok, "dev", "ham_serbest_zd1", bozuk)
    kosu_kur(kok, "dev", "ham_serbest_zd0", CIKTILAR["dev"]["ham"] | {"gercek_ses/d2": ""})
    assert secim(kok) == {"temel": "ham_serbest", "ham_serbest_zaman_damgasi": False}


def test_silero_kelime_silero_ayarliya_dayanir(kok):
    secim(kok)
    secim(kok)
    # Yalnız silero_ayarli'ın ürettiği, listede olmayan bir uydurma.
    iyi = CIKTILAR["test"]["ham"] | CIKTILAR["test"]["iyi"]
    kosu_kur(kok, "test", "silero_ayarli", iyi | {"gercek_ses/t4": "yalnız ayarlıda çıkan söz"})
    sistemler = karar(kok)[1]["sistemler"]
    assert sistemler["silero_kelime"]["k"] == 0.25 == sistemler["silero_ayarli"]["k"] - 0.25


def manifesti_cikar(kayit):
    kayit["manifestler"] = [m for m in kayit["manifestler"] if m["kume"] != "kisik"]


def klipsiz_listenin_shasini_boz(kayit):
    liste = next(m for m in kayit["manifestler"] if m["kume"] == "sessizlik")
    assert liste["klip_sayisi"] == 0
    liste["sha256"] = "0" * 64


@pytest.mark.parametrize(
    ("degistir", "kume"),
    [(manifesti_cikar, "kisik"), (klipsiz_listenin_shasini_boz, "sessizlik")],
)
def test_kayittaki_liste_ozetleri_dosyalarla_karsilastirilir(kok, degistir, kume):
    kaydi_degistir(kok, "ham", degistir, "dev")
    with pytest.raises(SystemExit, match=f"dev/ham: klip listesi farklı: {kume}"):
        rapor.main(["secim", "--kok", str(kok)])


def test_reddedilen_karardan_sonra_eski_rapor_guncel_sayilmaz(kok):
    secim(kok)
    secim(kok)
    karar(kok)
    once = (kok / "reports" / "asama1.md").read_bytes()
    shutil.rmtree(kok / "runs" / "asama1" / "test" / "mubit")
    with pytest.raises(SystemExit, match="koşu yok"):
        rapor.main(["karar", "--kok", str(kok)])
    for ad in rapor.RAPOR_DOSYALARI:
        assert not (kok / "reports" / ad).exists()
    assert (kok / "reports" / "asama1.md.eski").read_bytes() == once


def test_en_iyi_rakip_ham_ise_bir_kez_yazilir(kok, monkeypatch):
    secim(kok)
    secim(kok)
    monkeypatch.setattr(rapor, "en_iyi_rakip", lambda *a: "ham")
    bolum = karar(kok)[0].split("## En sık uydurulan cümleler")[1].split("\n## ")[0]
    assert bolum.count("`ham`:") == 1


def test_uzun_metin_kisaltilir_ve_uzunlugu_yazilir():
    assert rapor.kisalt("a" * 60) == "a" * 60
    assert rapor.kisalt("a" * 61) == "a" * 60 + "… (61 karakter)"

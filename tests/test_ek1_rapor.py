import json
import shutil

import pytest
from test_rapor import CIKTILAR, KOK, ORNEK, kosu_kur

from suskun import ek1_rapor, rapor
from suskun.karar import KararYok
from suskun.kosucu import toml_oku
from suskun.olcum import Olcum, oran_farki_araligi, wilson
from suskun.sozlesme import Klip, klipleri_yaz

SINIRLAR, _ = ek1_rapor.ayar_oku(KOK / "configs" / "ek1.toml")


# --- karar kuralı: elle kurulmuş ölçümler ---


def yeni_olcum(uydurma=(), tum=(), hata=0, n=20) -> Olcum:
    """`n` konuşmasız klip ve 1000 kelimelik tek konuşma klibi."""
    return Olcum(
        gercek={f"g{i}": (i in uydurma, i in uydurma or i in tum) for i in range(n)},
        konusma={"k0": (hata, 1000)},
    )


def eski_olcum(silinen=0, yakalanan=100) -> Olcum:
    """100 kısık ve 100 kalıp klibi."""
    return Olcum(
        kisik={f"s{i}": i < silinen for i in range(100)},
        kalip={f"c{i}": i < yakalanan for i in range(100)},
    )


def karar_ver(aday=None, rakip=None, aday_eski=None):
    aday = aday or yeni_olcum(hata=105)
    rakip = rakip or yeni_olcum(uydurma=range(10))
    yeni = {"ham": yeni_olcum(hata=100), "silero_ayarli": rakip, "silero_mubit": aday}
    eski = {"ham": eski_olcum(), "silero_mubit": aday_eski or eski_olcum(2, 95)}
    kimlikler = {f"g{i}": f"g{i}" for i in range(600)} | {"k0": "k0"}
    return ek1_rapor.karar_ver(yeni, eski, kimlikler, SINIRLAR)


def test_sinirlar_dosyadan_okunur():
    assert [float(x) for x in vars(SINIRLAR).values()] == [0.005, 0.02, 0.05, 0.05]


def test_uc_kosul_tam_sinirda_tutar():
    # WER 10,5 − 10,0 = 0,5 puan, kısık silinme 2 puan, kalıp kaybı %5: hepsi sınırın kendisi.
    karar = karar_ver()
    assert (karar.kod, karar.tutmayan) == ("BIRLIKTE_DAHA_IYI", ())


@pytest.mark.parametrize(
    "degisen, tutmayan",
    [
        ({"aday": yeni_olcum(uydurma=range(10), hata=105)},
         ("uydurma", "uydurma_etiketler_dahil")),
        ({"aday": yeni_olcum(hata=106)}, ("wer",)),
        ({"aday_eski": eski_olcum(3, 95)}, ("kisik_silinme",)),
        ({"aday_eski": eski_olcum(2, 94)}, ("kalip_kaybi",)),
        # Yalnız etiketli sayımda fark yok: 1. koşul yine tutmaz.
        ({"aday": yeni_olcum(tum=range(10), hata=105)}, ("uydurma_etiketler_dahil",)),
    ],
)  # fmt: skip
def test_her_kosul_tek_basina_tutmayabilir(degisen, tutmayan):
    karar = karar_ver(**degisen)
    assert (karar.kod, karar.tutmayan) == ("BIRLIKTE_GEREKMEZ", tutmayan)


def test_araligin_ust_ucu_tam_sifira_degerse_tutmaz():
    # 10 klipten yalnız biri farklı: tekrarların yaklaşık %35'inde o klip seçilmez, fark 0 olur.
    aday, rakip = yeni_olcum(n=10, hata=100), yeni_olcum(uydurma={0}, n=10)
    kimlikler = {f"g{i}": f"g{i}" for i in range(10)}
    alt, ust = oran_farki_araligi(aday, rakip, kimlikler, "gercek")
    assert alt < 0 and ust == 0.0
    assert aday.oran("gercek") < rakip.oran("gercek")
    karar = karar_ver(aday=aday, rakip=rakip)
    assert karar.tutmayan == ("uydurma", "uydurma_etiketler_dahil")


@pytest.mark.parametrize("k, beklenen", [(40, "kapali"), (41, "acik")])
def test_egitim_sorusu_600_klipte_41de_acilir(k, beklenen):
    assert (wilson(k, 600)[0] > 0.05) == (beklenen == "acik")
    aday = yeni_olcum(uydurma=range(k), hata=105, n=600)
    karar = karar_ver(aday=aday, rakip=yeni_olcum(uydurma=range(100), n=600))
    assert (karar.kod, karar.egitim_sorusu) == ("BIRLIKTE_DAHA_IYI", beklenen)


def test_egitim_sorusunda_iki_sayim_farkliysa_sahibe_sorulur():
    aday = yeni_olcum(uydurma=range(40), tum=range(41), n=600)
    assert ek1_rapor.egitim_sorusu(aday, SINIRLAR) == "sahibe_sor"


# --- uçtan uca ---

SECIM = toml_oku(KOK / "configs" / "secim.toml")
BOS = {f"gercek_ses/y{i}": "" for i in range(10)}
UYDURAN = BOS | {f"gercek_ses/y{i}": "Altyazı M.K." for i in range(6)}


def klip(kume, ad, sure=3.0, **ek):
    kaynak = "fsd50k" if kume == "gercek_ses" else "mediaspeech"
    referans = "" if kume == "gercek_ses" else "bir iki üç dört beş"
    return Klip(f"{kume}/{ad}", f"{kume}/{ad}.wav", kume, "test", sure, referans, kaynak, ad,
                "CC0 1.0", ek)  # fmt: skip


def kur(kok, veri, cikti, sistem, metinler=None):
    kosu_kur(kok, "test", sistem, metinler, secim=SECIM, veri=veri, cikti=cikti)


def listeleri_yaz(kok):
    """Yeni listeler ve sha256 değerleri yazılı `ek1.toml`."""
    klipleri_yaz(
        kok / "data/ek1/manifest/gercek_ses.jsonl",
        [klip("gercek_ses", f"y{i}", tur="muzik" if i < 5 else "gurultu") for i in range(10)],
    )
    klipleri_yaz(
        kok / "data/ek1/manifest/konusma.jsonl", [klip("konusma", f"m{i}") for i in range(2)]
    )
    klipleri_yaz(
        kok / "data/ek1_beden/manifest/gercek_ses.jsonl",
        [klip("gercek_ses", f"b{i}", tur="gurultu") for i in range(2)],
    )
    ayar = (KOK / "configs" / "ek1.toml").read_text(encoding="utf-8")
    for veri in ("data/ek1", "data/ek1_beden"):
        for kume, sha in rapor.Depo(kok, veri).sha.items():
            ayar = ayar.replace(f'"{veri}/{kume}" = ""', f'"{veri}/{kume}" = "{sha}"')
    (kok / "configs" / "ek1.toml").write_text(ayar, encoding="utf-8")


@pytest.fixture
def kok(tmp_path):
    shutil.copytree(ORNEK / "manifest", tmp_path / "data" / "manifest")
    shutil.copytree(KOK / "configs", tmp_path / "configs")
    listeleri_yaz(tmp_path)
    for sistem in ek1_rapor.SISTEMLER:
        uyduran = sistem in ("ham", "silero_ayarli")
        kur(tmp_path, "data/ek1", ek1_rapor.YENI, sistem, UYDURAN if uyduran else BOS)
        beden = {"gercek_ses/b0": "", "gercek_ses/b1": "öhö öhö" if sistem == "mubit" else ""}
        kur(tmp_path, "data/ek1_beden", ek1_rapor.BEDEN, sistem, beden)
    ham = CIKTILAR["test"]["ham"]
    kur(tmp_path, "data", "runs/asama1", "ham", ham)
    kur(tmp_path, "data", "runs/asama1", "silero_ayarli", ham)
    kur(tmp_path, "data", ek1_rapor.ESKI, "silero_mubit", ham | CIKTILAR["test"]["iyi"])
    return tmp_path


def rapor_uret(kok):
    ek1_rapor.main(["--kok", str(kok)])
    reports = kok / "reports"
    return (reports / "ek1.md").read_text(encoding="utf-8"), json.loads(
        (reports / "ek1.json").read_text(encoding="utf-8")
    )


def degistir(yol, eski, yeni, kez=-1):
    metin = yol.read_text(encoding="utf-8")
    assert eski in metin
    yol.write_text(metin.replace(eski, yeni, kez), encoding="utf-8")


def test_uctan_uca(kok):
    metin, veri = rapor_uret(kok)
    assert metin.splitlines()[0] == "# Ek ölçüm: iki hazır çözüm birlikte"
    assert metin.splitlines()[2] == ek1_rapor.ILK_CUMLE
    assert (veri["kod"], veri["tutmayan"]) == ("BIRLIKTE_DAHA_IYI", [])
    basliklar = [x for x in metin.splitlines() if x.startswith("## ")]
    assert [b.split(":")[0].split(" (")[0] for b in basliklar] == [
        "## Doğrulama", "## Koşullar", "## Beden sesleri", "## Keşif", "## Kalan hatalar",
        "## Sınırlar",
    ]  # fmt: skip
    sm, ayarli = veri["dogrulama"]["silero_mubit"], veri["dogrulama"]["silero_ayarli"]
    assert sm["gercek"] == {"uydurma": 0, "klip": 10}
    # İlk 5 klip müzik, sonraki 5 gürültü; uyduran ilk 6'sı.
    assert (ayarli["muzik"]["uydurma"], ayarli["gurultu"]["uydurma"]) == (5, 1)
    assert veri["beden_metinli_klip"] == {
        "ham": 0, "silero_ayarli": 0, "mubit": 1, "silero_mubit": 0,
    }  # fmt: skip
    assert "öhö öhö" in metin and "kuyruk, etiketler dahil" in metin
    # Rapordaki sınırlar tanım belgesindekilerle aynı.
    belge = (KOK / "docs" / "ek1.md").read_text(encoding="utf-8")
    bolum = belge.split("## 9. Sınırlar")[1].split("## ")[0]
    assert [x for x in bolum.splitlines() if x] == metin.split("## Sınırlar\n\n")[1].splitlines()


def test_bos_birakilmayan_yeni_klipler_listelenir(kok):
    shutil.rmtree(kok / ek1_rapor.YENI / "test" / "silero_mubit")
    kur(kok, "data/ek1", ek1_rapor.YENI, "silero_mubit", BOS | {"gercek_ses/y7": "Alkış"})
    metin, _ = rapor_uret(kok)
    assert "| `gercek_ses/y7` | gürültü | Alkış |" in metin.split("## Kalan hatalar")[1]


def test_beden_sesleri_karara_girmez(kok):
    once = rapor_uret(kok)[1]
    for sistem in ek1_rapor.SISTEMLER:
        shutil.rmtree(kok / ek1_rapor.BEDEN / "test" / sistem)
        metinler = {f"gercek_ses/b{i}": "Abone olun." for i in range(2)}
        kur(kok, "data/ek1_beden", ek1_rapor.BEDEN, sistem, metinler)
    sonra = rapor_uret(kok)[1]
    assert sonra.pop("beden_metinli_klip") != once.pop("beden_metinli_klip")
    assert sonra == once


def eksik_kosu(kok):
    shutil.rmtree(kok / ek1_rapor.BEDEN / "test" / "mubit")


def eksik_klip(kok):
    yol = kok / ek1_rapor.YENI / "test" / "mubit" / "cikti.jsonl"
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yol.write_text("".join(satirlar[1:]), encoding="utf-8")


def hatali_klip(kok):
    yol = kok / ek1_rapor.ESKI / "test" / "silero_mubit" / "cikti.jsonl"
    degistir(yol, '"hata": null', '"hata": "x"', 1)


def yanlis_ayar(kok):
    yol = kok / ek1_rapor.YENI / "test" / "silero_mubit" / "kosu.json"
    degistir(yol, '"esik": 0.7', '"esik": 0.5')


def bos_sha(kok):
    shutil.copy(KOK / "configs" / "ek1.toml", kok / "configs" / "ek1.toml")


def degisen_yeni_liste(kok):
    degistir(kok / "data/ek1/manifest/konusma.jsonl", '"sure_s": 3.0', '"sure_s": 4.0')


def degisen_eski_liste(kok):
    # Birinci aşamanın koşuları eski listeyle, `silero_mubit` yenisiyle yapılmış olur.
    degistir(kok / "data/manifest/konusma.jsonl", '"lisans": "', '"lisans": "x ', 1)
    shutil.rmtree(kok / ek1_rapor.ESKI)
    kur(kok, "data", ek1_rapor.ESKI, "silero_mubit")


def farkli_vad_suresi(kok):
    yol = kok / ek1_rapor.ESKI / "test" / "silero_mubit" / "cikti.jsonl"
    degistir(yol, '"vad_konusma_s": null', '"vad_konusma_s": 1.0', 1)


@pytest.mark.parametrize(
    "boz, mesaj",
    [
        (eksik_kosu, "test/mubit: koşu yok"),
        (eksik_klip, "1 klip eksik"),
        (hatali_klip, "1 hatalı klip"),
        (yanlis_ayar, "ayar farklı"),
        (bos_sha, "configs/ek1.toml ile aynı değil"),
        (degisen_yeni_liste, "configs/ek1.toml ile aynı değil: data/ek1/konusma"),
        (degisen_eski_liste, "klip listesi farklı: konusma"),
        (farkli_vad_suresi, "vad_konusma_s"),
    ],
)
def test_bozuk_kosuda_karar_uretilmez(kok, boz, mesaj):
    rapor_uret(kok)
    boz(kok)
    with pytest.raises(SystemExit, match=mesaj):
        ek1_rapor.main(["--kok", str(kok)])
    reports = kok / "reports"
    assert not (reports / "ek1.md").exists() and (reports / "ek1.md.eski").exists()


def test_eski_ham_kalip_yakalamadiysa_karar_yok():
    with pytest.raises(KararYok, match="hiçbir kalıp"):
        ek1_rapor.karar_ver(
            {a: yeni_olcum() for a in ("ham", "silero_ayarli", "silero_mubit")},
            {"ham": eski_olcum(yakalanan=0), "silero_mubit": eski_olcum()},
            {f"g{i}": f"g{i}" for i in range(20)},
            SINIRLAR,
        )

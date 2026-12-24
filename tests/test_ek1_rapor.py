import json
import re
import shutil
import sys
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf
from test_rapor import CIKTILAR, KOK, ORNEK, kosu_kur

from suskun import ek1_rapor, kosucu, rapor
from suskun.karar import KararYok
from suskun.olcum import Olcum, oran_farki_araligi, wilson
from suskun.sozlesme import Klip, klipleri_oku, klipleri_yaz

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


def karar_ver(yeni=None, eski=None, kimlikler=None):
    """Varsayılan durum: 2. ve 3. koşulun hepsi tam sınırda, uydurma farkı 50 puan."""
    yeni = {
        "ham": yeni_olcum(hata=100),
        "silero_ayarli": yeni_olcum(uydurma=range(10), hata=100),
        "silero_mubit": yeni_olcum(hata=105),
    } | (yeni or {})
    eski = {
        "ham": eski_olcum(),
        "silero_ayarli": eski_olcum(),
        "silero_mubit": eski_olcum(2, 95),
    } | (eski or {})
    kimlikler = {f"g{i}": f"y{i}" for i in range(600)} | {"k0": "k0"} | (kimlikler or {})
    return ek1_rapor.karar_ver(yeni, eski, kimlikler, SINIRLAR)


def test_sinirlar_dosyadan_okunur():
    assert [float(x) for x in vars(SINIRLAR).values()] == [0.01, 0.005, 0.02, 0.05, 0.05]


def test_butun_kosullar_tam_sinirda_tutar():
    karar = karar_ver()
    assert (karar.kod, karar.tutmayan) == ("BIRLIKTE_DAHA_IYI", ())


ADAY, AYARLI = "silero_mubit", "silero_ayarli"
UYDURMA = ("fark", "fark_etiketler_dahil", "aralik", "aralik_etiketler_dahil")


@pytest.mark.parametrize(
    "yeni, eski, tutmayan",
    [
        ({ADAY: yeni_olcum(uydurma=range(10), hata=105)}, {}, UYDURMA),
        ({ADAY: yeni_olcum(tum=range(10), hata=105)}, {},
         ("fark_etiketler_dahil", "aralik_etiketler_dahil")),
        ({ADAY: yeni_olcum(hata=106)}, {}, ("wer_ham", "wer_ayarli")),
        # `ham`a göre iyi, `silero_ayarli`ya göre 0,7 puan kötü.
        ({"ham": yeni_olcum(hata=110), ADAY: yeni_olcum(hata=107)}, {}, ("wer_ayarli",)),
        ({AYARLI: yeni_olcum(uydurma=range(10), hata=110), ADAY: yeni_olcum(hata=107)}, {},
         ("wer_ham",)),
        ({}, {AYARLI: eski_olcum(1), ADAY: eski_olcum(3, 95)}, ("kisik_ham",)),
        ({}, {"ham": eski_olcum(1), ADAY: eski_olcum(3, 95)}, ("kisik_ayarli",)),
        ({}, {AYARLI: eski_olcum(yakalanan=98), ADAY: eski_olcum(2, 94)}, ("kalip_ham",)),
        ({}, {"ham": eski_olcum(yakalanan=98), ADAY: eski_olcum(2, 94)}, ("kalip_ayarli",)),
    ],
)  # fmt: skip
def test_her_kosul_tek_basina_tutmayabilir(yeni, eski, tutmayan):
    karar = karar_ver(yeni, eski)
    assert (karar.kod, karar.tutmayan) == ("BIRLIKTE_GEREKMEZ", tutmayan)


@pytest.mark.parametrize("klip, tutmayan", [(6, ()), (5, ("fark", "fark_etiketler_dahil"))])
def test_600_klipte_en_az_6_klip_fark(klip, tutmayan):
    yeni = {
        AYARLI: yeni_olcum(uydurma=range(klip), hata=100, n=600),
        ADAY: yeni_olcum(hata=100, n=600),
    }
    assert karar_ver(yeni).tutmayan == tutmayan


def test_alti_klip_tek_yukleyicidense_aralik_kosulu_tutmaz():
    yeni = {
        AYARLI: yeni_olcum(uydurma=range(6), hata=100, n=600),
        ADAY: yeni_olcum(hata=100, n=600),
    }
    karar = karar_ver(yeni, kimlikler={f"g{i}": "tek" for i in range(6)})
    assert karar.tutmayan == ("aralik", "aralik_etiketler_dahil")


def test_araligin_ust_ucu_tam_sifira_degerse_tutmaz():
    # 10 klipten yalnız biri farklı: tekrarların yaklaşık %35'inde o klip seçilmez, fark 0 olur.
    aday, rakip = yeni_olcum(n=10, hata=100), yeni_olcum(uydurma={0}, n=10, hata=100)
    kimlikler = {f"g{i}": f"g{i}" for i in range(10)}
    alt, ust = oran_farki_araligi(aday, rakip, kimlikler, "gercek")
    assert alt < 0 and ust == 0.0
    assert karar_ver({ADAY: aday, AYARLI: rakip}).tutmayan == ("aralik", "aralik_etiketler_dahil")


@pytest.mark.parametrize("k, beklenen", [(40, "kapali"), (41, "acik")])
def test_egitim_sorusu_600_klipte_41de_acilir(k, beklenen):
    assert (wilson(k, 600)[0] > 0.05) == (beklenen == "acik")
    yeni = {
        ADAY: yeni_olcum(uydurma=range(k), hata=100, n=600),
        AYARLI: yeni_olcum(uydurma=range(100), hata=100, n=600),
    }
    karar = karar_ver(yeni)
    assert (karar.kod, karar.egitim_sorusu) == ("BIRLIKTE_DAHA_IYI", beklenen)


def test_egitim_sorusunda_iki_sayim_farkliysa_sahibe_sorulur():
    aday = yeni_olcum(uydurma=range(40), tum=range(41), n=600)
    assert ek1_rapor.egitim_sorusu(aday, SINIRLAR) == "sahibe_sor"


@pytest.mark.parametrize("ad", ["ham", AYARLI])
def test_karsilastirilan_sistem_kalip_yakalamadiysa_karar_yok(ad):
    with pytest.raises(KararYok, match="hiçbir kalıp"):
        karar_ver(eski={ad: eski_olcum(yakalanan=0)})


# --- uçtan uca ---

SECIM = kosucu.toml_oku(KOK / "configs" / "secim.toml")
BOS = {f"gercek_ses/y{i}": "" for i in range(10)}
UYDURAN = BOS | {f"gercek_ses/y{i}": "Altyazı M.K." for i in range(6)}


def klip(kume, ad, sure=3.0, **ek):
    kaynak = "fsd50k" if kume == "gercek_ses" else "mediaspeech"
    referans = "" if kume == "gercek_ses" else "bir iki üç dört beş"
    return Klip(f"{kume}/{ad}", f"{kume}/{ad}.wav", kume, "test", sure, referans, kaynak, ad,
                "CC0 1.0", ek)  # fmt: skip


def kur(kok, veri, cikti, sistem, metinler=None):
    kosu_kur(kok, "test", sistem, metinler, secim=SECIM, veri=veri, cikti=cikti)


def listeleri_yaz(kok, yukleyicisiz=(), ayni_yukleyici=()):
    """Yeni listeler ve sha256 değerleri yazılı `ek1.toml`."""

    def ses(ad, tur):
        yukleyici = "tek" if ad in ayni_yukleyici else f"u-{ad}"
        ek = {"tur": tur} | ({} if ad in yukleyicisiz else {"yukleyici": yukleyici})
        return klip("gercek_ses", ad, **ek)

    klipleri_yaz(
        kok / "data/ek1/manifest/gercek_ses.jsonl",
        [ses(f"y{i}", "muzik" if i < 5 else "gurultu") for i in range(10)],
    )
    klipleri_yaz(
        kok / "data/ek1/manifest/konusma.jsonl", [klip("konusma", f"m{i}") for i in range(2)]
    )
    klipleri_yaz(
        kok / "data/ek1_beden/manifest/gercek_ses.jsonl",
        [ses(f"b{i}", "gurultu") for i in range(2)],
    )
    ayar = (KOK / "configs" / "ek1.toml").read_text(encoding="utf-8")
    for veri in ("data/ek1", "data/ek1_beden"):
        for kume, sha in rapor.Depo(kok, veri).sha.items():
            ayar = re.sub(f'("{veri}/{kume}") = ".*"', f'\\1 = "{sha}"', ayar)
    (kok / "configs" / "ek1.toml").write_text(ayar, encoding="utf-8")


def kosulari_kur(kok):
    for sistem in ek1_rapor.SISTEMLER:
        uyduran = sistem in ("ham", "silero_ayarli")
        kur(kok, "data/ek1", ek1_rapor.YENI, sistem, UYDURAN if uyduran else BOS)
        beden = {"gercek_ses/b0": "", "gercek_ses/b1": "öhö öhö" if sistem == "mubit" else ""}
        kur(kok, "data/ek1_beden", ek1_rapor.BEDEN, sistem, beden)
    ham = CIKTILAR["test"]["ham"]
    iyi = ham | CIKTILAR["test"]["iyi"]
    kur(kok, "data", "runs/asama1", "ham", ham)
    kur(kok, "data", "runs/asama1", "silero_ayarli", ham)
    kur(kok, "data", "runs/asama1", "mubit", iyi)
    kur(kok, "data", ek1_rapor.ESKI, "silero_mubit", iyi)


def siniflar(monkeypatch, taklit=(), etiket=(), cumle=()):
    monkeypatch.setattr(
        ek1_rapor, "BEDEN_SINIFLARI",
        {"taklit": list(taklit), "etiket": list(etiket), "cumle": list(cumle)},
    )  # fmt: skip


@pytest.fixture
def kok(tmp_path, monkeypatch):
    siniflar(monkeypatch)  # örnekte `silero_mubit` beden kliplerine metin yazmaz
    shutil.copytree(ORNEK / "manifest", tmp_path / "data" / "manifest")
    shutil.copytree(KOK / "configs", tmp_path / "configs")
    listeleri_yaz(tmp_path)
    kosulari_kur(tmp_path)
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


def bolum(metin, baslik):
    return metin.split(f"## {baslik}")[1].split("\n## ")[0]


def satirlar(metin):
    """Tablo satırları, başlık ve ayraç dahil, hücre listesi olarak."""
    return [
        [h.strip() for h in x.strip("|").split(" | ")]
        for x in metin.splitlines()
        if x.startswith("| ")
    ]


def test_uctan_uca(kok):
    metin, veri = rapor_uret(kok)
    assert metin.splitlines()[0] == "# Ek ölçüm: iki hazır çözüm birlikte"
    assert metin.splitlines()[2] == ek1_rapor.ILK_CUMLE
    assert (veri["kod"], veri["tutmayan"]) == ("BIRLIKTE_DAHA_IYI", [])
    basliklar = [x for x in metin.splitlines() if x.startswith("## ")]
    assert [b.split(":")[0].split(" (")[0] for b in basliklar] == [
        "## Doğrulama", "## Koşullar", "## Beden sesleri", "## Keşif", "## Kalan hatalar",
        "## Koşu kaydı", "## Sınırlar",
    ]  # fmt: skip
    sm, ayarli = veri["dogrulama"][ADAY], veri["dogrulama"][AYARLI]
    assert sm["gercek"] == {"uydurma": 0, "klip": 10}
    # İlk 5 klip müzik, sonraki 5 gürültü; uyduran ilk 6'sı.
    assert (ayarli["muzik"]["uydurma"], ayarli["gurultu"]["uydurma"]) == (5, 1)
    assert veri["beden_metinli_klip"] == {
        "ham": 0, "silero_ayarli": 0, "mubit": 1, "silero_mubit": 0,
    }  # fmt: skip
    assert "öhö öhö" in metin and "kuyruk, etiketler dahil" in metin
    assert "`silero_ayarli`ya göre" in metin and "`silero_ayarli`a göre" not in metin
    # WER cümlesi tanım belgesindekiyle aynı.
    belge_metni = (KOK / "docs" / "ek1.md").read_text(encoding="utf-8")
    cumle = next(x for x in bolum(metin, "Doğrulama").splitlines() if x.startswith("Metinlerde"))
    assert cumle in belge_metni
    # Bütün konuşma klipleri doğru: WER notu yazılmaz, büyük kayıp yok.
    assert "2. koşul nokta tahminine bakar" not in metin
    assert "`silero_mubit` 0 (2 klipte). Tümden boş kalan konuşma klibi yok." in metin
    # Keşifte dört sistem var.
    assert list(veri["kesif"]) == list(ek1_rapor.SISTEMLER)
    assert [s[0] for s in satirlar(bolum(metin, "Keşif"))].count("`mubit`") == 2
    # Eğitim sorusu: üst sınır ve açılmamanın anlamı.
    kosullar = bolum(metin, "Koşullar")
    assert "Üst sınır: etiketler hariç %27,8, etiketler dahil %27,8." in kosullar
    assert "Sorunun açılmaması, eğitimin gereksiz olduğunu göstermez." in kosullar
    # Her koşunun commit'i, birinci aşamadan alınanlar dahil.
    kayit = satirlar(bolum(metin, "Koşu kaydı"))[1:]
    assert len(kayit) == 12 == len(veri["kosu_commitleri"])
    assert ["`runs/asama1/test/mubit`", f"`{'0' * 40}`"] in kayit
    # Rapordaki sınırlar tanım belgesindekilerle aynı.
    belge = (KOK / "docs" / "ek1.md").read_text(encoding="utf-8")
    bolum9 = belge.split("## 9. Sınırlar")[1].split("\n## ")[0]
    assert [x for x in bolum9.splitlines() if x] == metin.split("## Sınırlar\n\n")[1].splitlines()


def test_kosullar_tablosu_olculen_ve_sonuc(kok):
    # Uydurma farkı her tekrarda −100 puan. WER: 2 klip 5'er kelime; `silero_mubit` ilkinde 2,
    # `silero_ayarli` 1 hata yapar, `ham` hiç. Aralıklar elle: 0…40 ve 0…20 puan.
    hepsi = {f"gercek_ses/y{i}": "Altyazı M.K." for i in range(10)}
    for sistem, metinler in (
        (AYARLI, hepsi | {"konusma/m0": "bir iki üç dört"}),
        (ADAY, BOS | {"konusma/m0": "bir iki üç"}),
    ):
        kur(kok, "data/ek1", ek1_rapor.YENI, sistem, metinler)
    metin, veri = rapor_uret(kok)
    assert veri["tutmayan"] == ["wer_ham", "wer_ayarli"]
    olculen = {
        "fark": "fark -100,00 puan",
        "aralik": "%95 aralık -100,00 … -100,00 puan",
        "wer_ham": "fark +20,00 puan, %95 aralık +0,00 … +40,00",
        "wer_ayarli": "fark +10,00 puan, %95 aralık +0,00 … +20,00",
    }
    olculen |= {f"{a}_etiketler_dahil": olculen[a] for a in ("fark", "aralik")}
    olculen |= {f"kisik_{k}": "fark +0,00 puan (keşif)" for k in ("ham", "ayarli")}
    olculen |= {f"kalip_{k}": "kayıp %0,00 (keşif)" for k in ("ham", "ayarli")}
    assert "Aralığın üst ucu iki karşılaştırmada da 0,5 puanı aştığı" in metin
    assert satirlar(bolum(metin, "Koşullar"))[1:] == [
        [ad_metni, olculen[ad], "tutmuyor" if ad.startswith("wer") else "tutuyor"]
        for ad, ad_metni in ek1_rapor.KOSULLAR.items()
    ]


def test_muzik_ve_gurultu_sutunlari_etiketi_ayri_sayar(kok):
    # y1 müzik, y6 gürültü: yalnız etiket. y0 müzik: cümle.
    metinler = BOS | {
        "gercek_ses/y0": "Altyazı M.K.", "gercek_ses/y1": "Alkış", "gercek_ses/y6": "Alkış",
    }  # fmt: skip
    kur(kok, "data/ek1", ek1_rapor.YENI, AYARLI, metinler)
    metin, veri = rapor_uret(kok)
    haric, dahil = bolum(metin, "Doğrulama").split("Etiketler dahil:")
    for parca, muzik, gurultu in ((haric, 1, 0), (dahil, 2, 1)):
        satir = next(s for s in satirlar(parca) if s[0] == f"`{AYARLI}`")
        assert satir[1:3] == [rapor.aralikli(muzik, 5), rapor.aralikli(gurultu, 5)]
    ayarli = veri["dogrulama"][AYARLI]
    assert (ayarli["muzik"]["uydurma"], ayarli["gurultu"]["uydurma"]) == (1, 0)


def test_bos_birakilmayan_yeni_klipler_listelenir(kok):
    kur(kok, "data/ek1", ek1_rapor.YENI, ADAY, BOS | {"gercek_ses/y7": "Alkış"})
    metin, _ = rapor_uret(kok)
    assert "| `gercek_ses/y7` | gürültü | Alkış |" in bolum(metin, "Kalan hatalar")


def test_wer_notu_asan_karsilastirma_sayisini_yazar(kok):
    # `silero_mubit` ile `silero_ayarli` aynı hatayı yapar: yalnız `ham`a göre aralık sınırı aşar.
    for sistem in (AYARLI, ADAY):
        metinler = (BOS if sistem == ADAY else UYDURAN) | {"konusma/m0": "bir iki üç dört"}
        kur(kok, "data/ek1", ek1_rapor.YENI, sistem, metinler)
    metin = rapor_uret(kok)[0]
    assert "Aralığın üst ucu 1 karşılaştırmada 0,5 puanı aştığı" in metin


def test_yarisindan_azi_eslesen_ve_bos_klipler_kayitlardan_sayilir(kok):
    # 5 kelimede 2 eşleşme yarıdan azdır, 3 eşleşme değildir.
    kur(kok, "data/ek1", ek1_rapor.YENI, AYARLI, UYDURAN | {"konusma/m0": "bir iki üç"})
    kur(kok, "data/ek1", ek1_rapor.YENI, ADAY, BOS | {"konusma/m0": "bir iki", "konusma/m1": ""})
    metin = rapor_uret(kok)[0]
    assert (
        "klipleri: `ham` 0, `silero_ayarli` 0, `mubit` 0, `silero_mubit` 2 (2 klipte). "
        "Bunların tümden boş kalanları: `ham` 0, `silero_ayarli` 0, `mubit` 0, "
        "`silero_mubit` 1."
    ) in metin


def beden_yaz(kok, sm):
    """Beden klipleri `b` yerine `noise_<n>` adlıdır; `sm` yalnız `silero_mubit` metinleri."""
    klipleri_yaz(
        kok / "data/ek1_beden/manifest/gercek_ses.jsonl",
        [klip("gercek_ses", f"noise_{n}", tur="gurultu", yukleyici=f"u{n}") for n in (1, 2, 3, 4)],
    )
    yol = kok / "configs" / "ek1.toml"
    sha = rapor.Depo(kok, "data/ek1_beden").sha["gercek_ses"]
    yol.write_text(
        re.sub('("data/ek1_beden/gercek_ses") = ".*"', f'\\1 = "{sha}"',
               yol.read_text(encoding="utf-8")),
        encoding="utf-8",
    )  # fmt: skip
    for sistem in ek1_rapor.SISTEMLER:
        metinler = {f"gercek_ses/noise_{n}": "" for n in (1, 2, 3, 4)}
        if sistem == ADAY:
            metinler |= {f"gercek_ses/noise_{n}": m for n, m in sm.items()}
        elif sistem in ("ham", "mubit"):
            metinler["gercek_ses/noise_3"] = "Awww"
        kur(kok, "data/ek1_beden", ek1_rapor.BEDEN, sistem, metinler)


SM_BEDEN = {1: "Öhö öhö", 2: "MÜZİK", 3: "Allah'a emanet olun."}


def test_beden_dagilimi_yazilir(kok, monkeypatch):
    beden_yaz(kok, SM_BEDEN)
    siniflar(monkeypatch, ["1"], ["2"], ["3"])
    metin = bolum(rapor_uret(kok)[0], "Beden sesleri")
    assert (
        "metin yazdığı 3 klibin dağılımı: 1 ses taklidi, 1 ses etiketi (`noise_2` “MÜZİK”; "
        "künyelerine göre bunlarda müzik yok), 1 söylenmemiş cümle (`noise_3` “Allah'a emanet "
        "olun.”; `ham` ve `mubit` “Awww” yazmış, cümle yalnızca birleşimde çıkıyor). "
        "Sınıflama metne ve klip künyesine bakılarak elle yapıldı; klipler dinlenmedi."
    ) in metin
    assert "tabloda söylenmemiş cümleler de var" in metin


@pytest.mark.parametrize("sm", [SM_BEDEN | {4: "Ha ha"}, {1: "Öhö öhö", 2: "MÜZİK"}])
def test_beden_listesi_siniflamayla_uyusmazsa_rapor_durur(kok, monkeypatch, sm):
    beden_yaz(kok, sm)
    siniflar(monkeypatch, ["1"], ["2"], ["3"])
    with pytest.raises(SystemExit, match="beden sınıflaması koşuyla uyuşmuyor"):
        ek1_rapor.main(["--kok", str(kok)])
    assert not (kok / "reports" / "ek1.md").exists()


def test_elle_siniflama_20_2_1_ve_yinelemesiz():
    sayilar = {ad: len(x) for ad, x in ek1_rapor.BEDEN_SINIFLARI.items()}
    assert sayilar == {"taklit": 20, "etiket": 2, "cumle": 1}
    assert len({n for x in ek1_rapor.BEDEN_SINIFLARI.values() for n in x}) == 23


def test_beden_sesleri_karara_girmez(kok, monkeypatch):
    beden_yaz(kok, {})
    once = rapor_uret(kok)[1]
    beden_yaz(kok, {n: "Abone olun." for n in (1, 2, 3, 4)})
    siniflar(monkeypatch, cumle=["1", "2", "3", "4"])
    sonra = rapor_uret(kok)[1]
    assert sonra.pop("beden_metinli_klip") != once.pop("beden_metinli_klip")
    assert sonra == once


def test_rapor_araligi_yukleyiciye_gore_kumeler(kok):
    # Uydurulan 6 klibin hepsi tek yükleyicinin: fark 60 puan olsa da aralık sıfıra değer.
    listeleri_yaz(kok, ayni_yukleyici={f"y{i}" for i in range(6)})
    kosulari_kur(kok)
    assert rapor_uret(kok)[1]["tutmayan"] == ["aralik", "aralik_etiketler_dahil"]


@pytest.mark.parametrize("ad", ["y3", "b1"])
def test_yukleyicisi_bos_klip_varsa_karar_yok(kok, ad):
    listeleri_yaz(kok, yukleyicisiz={ad})
    kosulari_kur(kok)
    with pytest.raises(SystemExit, match=f"ek.yukleyici boş, ilki gercek_ses/{ad}"):
        ek1_rapor.main(["--kok", str(kok)])


def eksik_kosu(kok):
    shutil.rmtree(kok / ek1_rapor.BEDEN / "test" / "mubit")


def eksik_eski_mubit(kok):
    shutil.rmtree(kok / "runs" / "asama1" / "test" / "mubit")


def eksik_klip(kok):
    yol = kok / ek1_rapor.YENI / "test" / "mubit" / "cikti.jsonl"
    satir = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yol.write_text("".join(satir[1:]), encoding="utf-8")


def hatali_klip(kok):
    yol = kok / ek1_rapor.ESKI / "test" / "silero_mubit" / "cikti.jsonl"
    degistir(yol, '"hata": null', '"hata": "x"', 1)


def yanlis_ayar(kok):
    yol = kok / ek1_rapor.YENI / "test" / "silero_mubit" / "kosu.json"
    degistir(yol, '"esik": 0.7', '"esik": 0.5')


def bos_sha(kok):
    yol = kok / "configs" / "ek1.toml"
    yol.write_text(
        re.sub(r'= "[0-9a-f]{64}"', '= ""', yol.read_text(encoding="utf-8")), encoding="utf-8"
    )


def degisen_yeni_liste(kok):
    degistir(kok / "data/ek1/manifest/konusma.jsonl", '"sure_s": 3.0', '"sure_s": 4.0')


def degisen_eski_liste(kok):
    # Birinci aşamanın koşuları eski listeyle, `silero_mubit` yenisiyle yapılmış olur.
    degistir(kok / "data/manifest/konusma.jsonl", '"lisans": "', '"lisans": "x ', 1)
    shutil.rmtree(kok / ek1_rapor.ESKI)
    kur(kok, "data", ek1_rapor.ESKI, "silero_mubit")


def farkli_vad(kok, klasor):
    yol = kok / klasor / "test" / "silero_mubit" / "cikti.jsonl"
    degistir(yol, '"vad_konusma_s": null', '"vad_konusma_s": 1.0', 1)


def farkli_vad_yeni(kok):
    farkli_vad(kok, ek1_rapor.YENI)


def farkli_vad_beden(kok):
    farkli_vad(kok, ek1_rapor.BEDEN)


def farkli_vad_eski(kok):
    farkli_vad(kok, ek1_rapor.ESKI)


@pytest.mark.parametrize(
    "boz, mesaj",
    [
        (eksik_kosu, "test/mubit: koşu yok"),
        (eksik_eski_mubit, "test/mubit: koşu yok"),
        (eksik_klip, "1 klip eksik"),
        (hatali_klip, "1 hatalı klip"),
        (yanlis_ayar, "ayar farklı"),
        (bos_sha, "configs/ek1.toml ile aynı değil"),
        (degisen_yeni_liste, "configs/ek1.toml ile aynı değil: data/ek1/konusma"),
        (degisen_eski_liste, "klip listesi farklı: konusma"),
        (farkli_vad_yeni, "yeni kayıtlarda 1 klibin vad_konusma_s"),
        (farkli_vad_beden, "beden seslerinde 1 klibin vad_konusma_s"),
        (farkli_vad_eski, "eski kayıtlarda 1 klibin vad_konusma_s"),
    ],
)
def test_bozuk_kosuda_karar_uretilmez(kok, boz, mesaj):
    rapor_uret(kok)
    boz(kok)
    with pytest.raises(SystemExit, match=mesaj):
        ek1_rapor.main(["--kok", str(kok)])
    reports = kok / "reports"
    assert not (reports / "ek1.md").exists() and (reports / "ek1.md.eski").exists()


def test_kosucu_sesi_verilen_veri_klasorunden_okur(kok, monkeypatch):
    """`--veri data/ek1` iken listedeki `yol`, `data/` altından değil o klasörden açılır."""
    liste = klipleri_oku(kok / "data/ek1/manifest/gercek_ses.jsonl")
    for veri, deger in (("data", 0.25), ("data/ek1", 0.5)):
        for k in liste:
            yol = kok / veri / k.yol
            yol.parent.mkdir(parents=True, exist_ok=True)
            sf.write(yol, np.full(160, deger, dtype=np.float32), 16000, subtype="PCM_16")
    okunan = []

    def sahte_kos(klipler, manifestler, sistem, bolme, klasor, model_yukle, ses_oku, *a, **kw):
        ses_klibi = next(k for k in klipler if k.kume == "gercek_ses")
        okunan.append(float(ses_oku(ses_klibi)[0]))
        return {"durum": "bitti", "sayim": {}, "bellek": {}}

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=None))
    monkeypatch.setenv("HF_HOME", str(kok / "hf"))
    monkeypatch.setattr(kosucu, "KOK", kok)
    monkeypatch.setattr(kosucu, "kos", sahte_kos)
    monkeypatch.setattr(kosucu, "Kart", lambda: SimpleNamespace(bilgi=dict))
    monkeypatch.setattr(kosucu, "cuda_dll_yollarini_ekle", lambda: None)
    monkeypatch.setattr(kosucu, "model_klasoru", lambda tanim: kok)
    monkeypatch.setattr(kosucu, "version", lambda ad: "1")
    monkeypatch.setattr(kosucu, "git", lambda *a: "")
    kosucu.main(
        ["--bolme", "test", "--sistem", "ham", "--veri", "data/ek1", "--cikti", "runs/deneme"]
    )
    assert okunan == [0.5]

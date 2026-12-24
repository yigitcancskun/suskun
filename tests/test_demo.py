import json

import pytest

from suskun import demo
from suskun.sozlesme import Cikti, Klip, ciktilari_yaz, klipleri_yaz

VIDEO = f"konusma/mediaspeech_{demo.VIDEO}"
METINLER = {
    demo.VANTILATOR: ("İzlediğiniz için teşekkür ederim.", ""),
    VIDEO: ("Kanalımıza abone olun.", "Yorum yapmayı unutmayın, <abone> olun."),
    demo.IC_CEKIS: ("Awww", "Allah'a emanet olun."),
    demo.OKSURUK: ("Hıh", "Öhö öhö öhö"),
}


def klip(kimlik, lisans):
    kume = kimlik.split("/")[0]
    ad = kimlik.split("/")[1]
    ses = kume == "gercek_ses"
    return Klip(
        id=kimlik,
        yol=f"wav/{kimlik}.wav",
        kume=kume,
        bolme="test",
        sure_s=3.75,
        referans="" if ses else "yorum yapmayı unutmayın",
        kaynak="fsd50k" if ses else "mediaspeech",
        kaynak_id=ad.removeprefix("noise_"),
        lisans=lisans,
        ek={"tur": "gurultu", "yukleyici": "biri"} if ses else {},
    )


def kur(kok, metinler=METINLER, lisanslar=None):
    lisanslar = lisanslar or {}
    listeler = (
        ("ek1", "gercek_ses", "yeni", [demo.VANTILATOR, demo.OKSURUK]),
        ("ek1", "konusma", None, ["konusma/baska"]),
        ("ek1_beden", "gercek_ses", "beden", [demo.IC_CEKIS]),
        ("demo_klip", "konusma", "demo", [VIDEO]),
    )
    for veri, kume, kosu, kimlikler in listeler:
        klipler = [klip(k, lisanslar.get(k, "CC0 1.0")) for k in kimlikler]
        klipleri_yaz(kok / "data" / veri / "manifest" / f"{kume}.jsonl", klipler)
        for k in klipler:
            (kok / "data" / veri / k.yol).parent.mkdir(parents=True, exist_ok=True)
            (kok / "data" / veri / k.yol).write_bytes(b"RIFF" + k.id.encode())
        if kosu is None:
            continue
        ara = ("runs", "demo") if kosu == "demo" else ("runs", "ek1", kosu)
        for i, sistem in enumerate(demo.SISTEMLER):
            ciktilar = [Cikti(k, sistem, metinler[k][i], [], 1.0, None, None) for k in kimlikler]
            ciktilari_yaz(kok.joinpath(*ara, "test", sistem, "cikti.jsonl"), ciktilar)

    def sonuc(uydurma, dahil):
        return {
            "gercek": {"uydurma": uydurma, "klip": 40},
            "gercek_etiketler_dahil": {"uydurma": dahil, "klip": 40},
            "wer": 0.125,
        }

    ek1 = {
        "dogrulama": {
            "ham": sonuc(33, 40),
            "silero_ayarli": sonuc(7, 8),
            "mubit": sonuc(6, 9),
            "silero_mubit": sonuc(1, 2),
        },
        "beden_metinli_klip": {"ham": 9, "silero_mubit": 3},
    }
    (kok / "reports").mkdir(exist_ok=True)
    (kok / "reports" / "ek1.json").write_text(json.dumps(ek1), encoding="utf-8")
    return kok


def degistir(kimlik, ham, suskun):
    return {**METINLER, kimlik: (ham, suskun)}


def test_sayfa_dosyadaki_metin_ve_sayilarla_uretilir(tmp_path):
    assert demo.main(["--kok", str(kur(tmp_path))]) == 0
    sayfa = (tmp_path / "data" / "demo" / "suskun.html").read_text(encoding="utf-8")
    assert sayfa.count("data:audio/wav;base64,") == 3
    assert "<script" not in sayfa and "$" not in sayfa
    # Metin kısaltılmaz, yalnızca HTML için kaçırılır.
    assert "Yorum yapmayı unutmayın, &lt;abone&gt; olun." in sayfa
    assert "Söylenen cümleyi atladı." in sayfa and "Söylenen cümleyi yazdı." in sayfa
    assert "1 kaydın 3&#x27;ünde Suskun" in sayfa and "Düz Whisper 9&#x27;unda" in sayfa
    assert "%12,5" in sayfa and "https://freesound.org/s/434634/" in sayfa
    assert sayfa.count('<i class="dolu"></i>') == 34
    assert sayfa.count("<i></i>") == 7 + 39


def test_sayilar_bolumu_dosyadan_ve_kosu_kaydindan_okunur(tmp_path):
    sayfa = demo.sayfa(kur(tmp_path, degistir(demo.OKSURUK, "Hıh", "Kh <kh>")))
    assert "<h2>40 kayıtta sonuç</h2>" in sayfa
    assert "<h3>Düz Whisper: 33</h3>" in sayfa and "<h3>Suskun: 1</h3>" in sayfa
    assert "bir öksürük; “Kh &lt;kh&gt;” yazdı." in sayfa and "Öhö" not in sayfa
    assert "sayılırsa düz Whisper 40, Suskun 2." in sayfa
    assert (
        "Aynı 40 kayıtta düz Whisper'a yalnız Silero eklenince 7, "
        "yalnız Mubit kullanılınca 6 kayıtta uydurma çıkıyor."
    ) in sayfa


def test_sahne_adlarinda_sure_yok(tmp_path):
    sayfa = demo.sayfa(kur(tmp_path))
    assert "<h2>Yorgun bir iç çekiş</h2>" in sayfa
    assert 'aria-label="Ses kaydı: Yorgun bir iç çekiş"' in sayfa
    assert " sn<" not in sayfa and ' sn"' not in sayfa


def test_kaynak_satirlarinda_atif_ve_lisans_baglantisi(tmp_path):
    sayfa = demo.sayfa(kur(tmp_path, lisanslar={VIDEO: "CC BY 4.0"}))
    assert "MediaSpeech (Kolobov ve diğerleri, 2021), <a " in sayfa
    assert '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>' in sayfa
    cc0 = '<a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 1.0</a>'
    assert sayfa.count(cc0) == 2


def test_uretici_durunca_eski_sayfa_yerinde_kalmaz(tmp_path):
    cikti = kur(tmp_path) / "data" / "demo" / "suskun.html"
    assert demo.main(["--kok", str(tmp_path)]) == 0
    kur(tmp_path, degistir(demo.VANTILATOR, "", ""))
    assert demo.main(["--kok", str(tmp_path)]) == 1
    assert not cikti.exists() and cikti.with_name("suskun.html.eski").exists()


@pytest.mark.parametrize(
    "icerik",
    ["{", "[]", "{}", '{"dogrulama": {}, "beden_metinli_klip": {}}', None],
)
def test_bozuk_ek1_tek_satirlik_hata_verir(tmp_path, icerik, capsys):
    yol = kur(tmp_path) / "reports" / "ek1.json"
    if icerik is None:  # anahtarlar tam, bir değer sayı değil
        icerik = yol.read_text(encoding="utf-8").replace('"wer": 0.125', '"wer": "x"', 1)
    yol.write_text(icerik, encoding="utf-8")
    assert demo.main(["--kok", str(tmp_path)]) == 1
    hata = capsys.readouterr().err
    assert hata.startswith("hata: ") and "ek1.json" in hata
    assert hata.count("\n") == 1


@pytest.mark.parametrize("lisans", ["CC BY-NC 4.0", "CC BY-SA 4.0", "Sampling+"])
@pytest.mark.parametrize("kimlik", [demo.VANTILATOR, VIDEO, demo.IC_CEKIS])
def test_cc0_veya_cc_by_olmayan_lisans_durdurur(tmp_path, kimlik, lisans, capsys):
    assert demo.main(["--kok", str(kur(tmp_path, lisanslar={kimlik: lisans}))]) == 1
    assert "lisans" in capsys.readouterr().err
    assert not (tmp_path / "data" / "demo").exists()


def test_cc_by_kabul_edilir(tmp_path):
    assert demo.sayfa(kur(tmp_path, lisanslar={VIDEO: "CC BY 4.0"}))


@pytest.mark.parametrize(
    "metinler",
    [
        degistir(demo.VANTILATOR, "", ""),
        degistir(demo.VANTILATOR, "Bir şey.", "Bir şey."),
        degistir(demo.IC_CEKIS, "Awww", ""),
        degistir(demo.IC_CEKIS, "", "Bir şey."),
        degistir(demo.OKSURUK, "Hıh", ""),
    ],
)
def test_aciklama_kayitla_celisirse_durur(tmp_path, metinler):
    with pytest.raises(demo.DemoHatasi, match="çelişiyor"):
        demo.sayfa(kur(tmp_path, metinler))


def test_hatali_satir_bos_metin_sayilmaz(tmp_path):
    kur(tmp_path)
    dosya = tmp_path / "runs" / "ek1" / "yeni" / "test" / "silero_mubit" / "cikti.jsonl"
    satirlar = [
        Cikti(demo.VANTILATOR, "silero_mubit", "", [], 1.0, None, "bellek"),
        Cikti(demo.OKSURUK, "silero_mubit", "Öhö", [], 1.0, None, None),
    ]
    ciktilari_yaz(dosya, satirlar)
    with pytest.raises(demo.DemoHatasi, match="hatalı"):
        demo.sayfa(tmp_path)


@pytest.mark.parametrize(
    ("sayi", "ek"),
    [(1, "inde"), (23, "ünde"), (149, "unda"), (6, "sında"), (40, "ında"), (100, "ünde")],
)
def test_iyelik_eki(sayi, ek):
    assert demo.iyelik(sayi) == "'" + ek

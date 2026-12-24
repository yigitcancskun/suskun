"""`python -m suskun.yaz` davranışları. GPU ve model dosyası gerekmez."""

import numpy as np
import pytest
import soundfile as sf

from suskun import kosucu, yaz


class CagrilmamaliModel:
    def transcribe(self, *args, **kwargs):
        raise AssertionError("konuşma yokken model çağrılmamalı")


@pytest.fixture
def model_var(monkeypatch, tmp_path):
    """Model dosyası ve GPU yerine sahtesi; VAD gerçektir."""
    monkeypatch.setattr(yaz, "model_klasoru", lambda tanim: tmp_path)
    monkeypatch.setattr(yaz, "model_yukle", lambda klasor: CagrilmamaliModel())


def sessiz_kayit(tmp_path, saniye):
    yol = tmp_path / "sessiz.wav"
    sf.write(yol, np.zeros(int(saniye * 16000), dtype=np.int16), 16000)
    return str(yol)


def test_metin_cikmazsa_cikti_bos_ve_kod_sifir(tmp_path, model_var, capsys):
    assert yaz.main([sessiz_kayit(tmp_path, 3)]) == 0
    cikti = capsys.readouterr()
    assert cikti.out == ""
    assert cikti.err.strip() == "Konuşma bulunamadı, metin yazılmadı."


def test_metin_yalniz_standart_ciktiya_yazilir(tmp_path, model_var, monkeypatch, capsys):
    gorulen = {}

    def sahte_coz(model, ses, sistem):
        gorulen.update(sistem)
        return "Merhaba dünya.", [], 1.0

    monkeypatch.setattr(yaz, "klip_coz", sahte_coz)
    assert yaz.main([sessiz_kayit(tmp_path, 3)]) == 0
    cikti = capsys.readouterr()
    assert (cikti.out, cikti.err) == ("Merhaba dünya.\n", "")
    assert gorulen["sistem"] == "silero_mubit" and gorulen["model"] == "mubit"
    assert (gorulen["vad"]["ad"], gorulen["vad"]["esik"]) == ("silero", 0.7)


@pytest.mark.parametrize(("saniye", "uyarir"), [(30, False), (31, True)])
def test_otuz_saniyeden_uzun_kayit_uyarir_ve_surer(tmp_path, model_var, capsys, saniye, uyarir):
    assert yaz.main([sessiz_kayit(tmp_path, saniye)]) == 0
    cikti = capsys.readouterr()
    assert cikti.out == ""
    uyari = "Uyarı: 30 saniyeden uzun kayıtlar ölçülmedi, sonuç daha kötü olabilir."
    assert (uyari in cikti.err) == uyarir
    assert "Konuşma bulunamadı" in cikti.err


def test_cevrilmis_model_yoksa_kurulum_komutlari(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(kosucu, "KOK", tmp_path)  # model_klasoru burada model.bin arar
    assert yaz.main([sessiz_kayit(tmp_path, 1)]) == 1
    cikti = capsys.readouterr()
    assert cikti.out == ""
    assert "uv sync --group donustur" in cikti.err
    assert "uv run python scripts/mubit_cevir.py" in cikti.err


@pytest.mark.parametrize("icerik", [None, b"bu bir ses dosyasi degil", b""])
def test_dosya_yok_veya_okunamiyor_tek_satir_hata(tmp_path, capsys, icerik):
    yol = tmp_path / "kayit.mp3"
    if icerik is not None:
        yol.write_bytes(icerik)
    assert yaz.main([str(yol)]) == 1
    cikti = capsys.readouterr()
    assert cikti.out == ""
    assert cikti.err.startswith("Hata: ") and len(cikti.err.strip().splitlines()) == 1


@pytest.mark.parametrize("argumanlar", [[], ["a.wav", "b.wav"]])
def test_tek_arguman_ister(argumanlar, capsys):
    assert yaz.main(argumanlar) == 1
    assert capsys.readouterr().err.startswith("Kullanım:")

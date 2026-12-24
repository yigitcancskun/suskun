import importlib.util
import shutil
import subprocess

import pytest

from suskun import kosucu

_tanim = importlib.util.spec_from_file_location(
    "mubit_cevir", kosucu.KOK / "scripts" / "mubit_cevir.py"
)
mubit_cevir = importlib.util.module_from_spec(_tanim)
_tanim.loader.exec_module(mubit_cevir)


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    """Ölçüm verisi olmayan boş bir kök; indirme ve çevirici taklit edilir."""
    shutil.copytree(kosucu.KOK / "configs", tmp_path / "configs")
    monkeypatch.setattr(kosucu, "KOK", tmp_path)
    monkeypatch.setattr("huggingface_hub.snapshot_download", lambda *a, **k: None)
    durum = {"kes": False, "cagri": 0}

    def cevirici(komut, check):
        cikti = komut[komut.index("--output_dir") + 1]
        durum["cagri"] += 1
        cikti.mkdir(parents=True)  # gerçek çevirici de var olan klasöre yazmaz
        (cikti / "model.bin").write_text("yarim" if durum["kes"] else "tam")
        if durum["kes"]:
            raise subprocess.CalledProcessError(1, komut)

    monkeypatch.setattr(subprocess, "run", cevirici)
    return tmp_path / "models" / "mubit-ct2", durum


def test_yarida_kesilen_ceviri_bitmis_sayilmaz(ortam, capsys):
    ct2, durum = ortam
    durum["kes"] = True
    with pytest.raises(subprocess.CalledProcessError):
        mubit_cevir.main()
    assert not ct2.exists()
    assert "Çeviri bitti" not in capsys.readouterr().out

    durum["kes"] = False
    mubit_cevir.main()
    assert (ct2 / "model.bin").read_text() == "tam"
    assert not ct2.with_name("mubit-ct2.yeni").exists()
    assert durum["cagri"] == 2
    assert "Çeviri bitti" in capsys.readouterr().out


def test_modelsiz_klasor_yeniden_cevrilir(ortam):
    ct2, durum = ortam
    ct2.mkdir(parents=True)
    (ct2 / "config.json").write_text("{}")
    mubit_cevir.main()
    assert (ct2 / "model.bin").read_text() == "tam"
    assert durum["cagri"] == 1


def test_saglam_klasore_dokunulmaz(ortam):
    ct2, durum = ortam
    ct2.mkdir(parents=True)
    (ct2 / "model.bin").write_text("eski")
    mubit_cevir.main()
    assert (ct2 / "model.bin").read_text() == "eski"
    assert durum["cagri"] == 0

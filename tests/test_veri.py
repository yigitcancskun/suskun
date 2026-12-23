import io

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import soundfile as sf

from suskun.sozlesme import klipleri_yaz
from suskun.veri import fsd50k_bolmesi, gercek_ses, konusma


def ses_baytlari(sure_s, deger=0.25):
    tampon = io.BytesIO()
    sf.write(tampon, np.full(int(sure_s * 16000), deger), 16000, format="WAV", subtype="FLOAT")
    return tampon.getvalue()


def test_bolme_kurali_sha1_mod_5():
    # sha1("1") = 356a192b... ; mod 5 == 0 olan kimlikler dev'dir.
    import hashlib

    for kimlik in map(str, range(50)):
        beklenen = "dev" if int(hashlib.sha1(kimlik.encode()).hexdigest(), 16) % 5 == 0 else "test"
        assert fsd50k_bolmesi(kimlik) == beklenen
    assert {fsd50k_bolmesi(str(i)) for i in range(50)} == {"dev", "test"}


def test_gercek_ses_16_bit_wav_ve_ayni_bayt(tmp_path):
    parquet = tmp_path / "a.parquet"
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "id": f"music_{i}",
                    "audio": {"bytes": ses_baytlari(1), "path": f"music_{i}.wav"},
                    "kind": "music",
                    "fsd50k_id": str(i),
                    "license": "CC BY 4.0",
                }
                for i in (2, 1)
            ]
        ),
        parquet,
    )
    klipler, atlanan = gercek_ses(parquet, tmp_path)
    assert [k.id for k in klipler] == ["gercek_ses/music_1", "gercek_ses/music_2"]
    assert atlanan == [] and klipler[0].sure_s == 1.0
    wav = tmp_path / klipler[0].yol
    bilgi = sf.info(wav)
    assert (bilgi.samplerate, bilgi.channels, bilgi.subtype) == (16000, 1, "PCM_16")
    assert sf.read(wav, dtype="int16")[0][0] == 8192

    klipleri_yaz(tmp_path / "1.jsonl", klipler)
    ilk_wav = wav.read_bytes()
    klipleri_yaz(tmp_path / "2.jsonl", gercek_ses(parquet, tmp_path)[0])
    assert (tmp_path / "1.jsonl").read_bytes() == (tmp_path / "2.jsonl").read_bytes()
    assert wav.read_bytes() == ilk_wav


def test_konusma_tekrar_eden_cumle_kimligi_ve_uzun_klip(tmp_path):
    parquet = tmp_path / "k.parquet"
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "id": 7,
                    "audio": {"bytes": ses_baytlari(sure), "path": f"{ad}.wav"},
                    "raw_transcription": "Merhaba.",
                }
                for ad, sure in (("111", 2), ("222", 2), ("333", 31))
            ]
        ),
        parquet,
    )
    klipler, atlanan = konusma({"dev": parquet}, tmp_path)
    assert [k.id for k in klipler] == ["konusma/dev_111", "konusma/dev_222"]
    assert [k.kaynak_id for k in klipler] == ["7", "7"]
    assert atlanan == ["konusma/dev_333 (31.00 sn)"]
    assert not (tmp_path / "wav/konusma/dev_333.wav").exists()

"""Test kayıtlarını indirir ve klip listelerini üretir: `python -m suskun.veri` (A2).

`gercek_ses` (Scicom `nonspeech`) ve `konusma` (FLEURS `tr_tr`). Ses 16 kHz tek kanal
16 bit WAV olarak `data/wav/<kume>/` altına, liste `data/manifest/<kume>.jsonl` dosyasına yazılır.
"""

import hashlib
import io
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from suskun.sozlesme import (
    EN_UZUN_SURE_S,
    KAYNAK_FSD50K,
    Klip,
    bolmeleri_dogrula,
    klipleri_yaz,
)

KOK = Path(__file__).resolve().parents[2]
HIZ = 16000
# Scicom `kind` değeri → sözleşmedeki `ek.tur`.
TURLER = {"music": "muzik", "noise": "gurultu"}

SCICOM = ("Scicom-intl/Whisper-Hallucination", "8126be4a4b83afefeef9394ff1312b635a499d82")
SCICOM_DOSYA = "data/nonspeech/test-00000-of-00001.parquet"
FLEURS = ("google/fleurs", "70bb2e84b976b7e960aa89f1c648e09c59f894dd")
FLEURS_DOSYALARI = {
    "dev": "parquet-data/tr_tr/validation-00000-of-00001.parquet",
    "test": "parquet-data/tr_tr/test-00000-of-00001.parquet",
}


def indir(depo: tuple[str, str], dosya: str, klasor: Path) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(
        hf_hub_download(depo[0], dosya, repo_type="dataset", revision=depo[1], local_dir=klasor)
    )


def fsd50k_bolmesi(kimlik: str) -> str:
    return "dev" if int(hashlib.sha1(kimlik.encode()).hexdigest(), 16) % 5 == 0 else "test"


def satirlar(parquet: Path):
    for parca in pq.ParquetFile(parquet).iter_batches(batch_size=64):
        yield from parca.to_pylist()


def wav_yaz(ses_baytlari: bytes, hedef: Path) -> float:
    """Sesi 16 bit WAV olarak yazar, süresini döndürür. 30 sn'yi aşarsa yazmaz."""
    ses, hiz = sf.read(io.BytesIO(ses_baytlari), dtype="float64")
    if hiz != HIZ or ses.ndim != 1:
        raise ValueError(f"{hedef.name}: 16 kHz tek kanal beklenirdi, gelen {hiz} {ses.shape}")
    sure = len(ses) / HIZ
    if sure <= EN_UZUN_SURE_S:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        pcm = np.clip(np.round(ses * 32768), -32768, 32767).astype(np.int16)
        sf.write(hedef, pcm, HIZ, subtype="PCM_16", format="WAV")
    return sure


def gercek_ses(parquet: Path, veri: Path) -> tuple[list[Klip], list[str]]:
    klipler, atlanan = [], []
    for satir in satirlar(parquet):
        yol = f"wav/gercek_ses/{satir['id']}.wav"
        sure = wav_yaz(satir["audio"]["bytes"], veri / yol)
        if sure > EN_UZUN_SURE_S:
            atlanan.append(f"gercek_ses/{satir['id']} ({sure:.2f} sn)")
            continue
        klipler.append(
            Klip(
                id=f"gercek_ses/{satir['id']}",
                yol=yol,
                kume="gercek_ses",
                bolme=fsd50k_bolmesi(satir["fsd50k_id"]),
                sure_s=sure,
                referans="",
                kaynak=KAYNAK_FSD50K,
                kaynak_id=satir["fsd50k_id"],
                lisans=satir["license"],
                ek={"tur": TURLER[satir["kind"]]},
            )
        )
    return sorted(klipler, key=lambda k: k.id), atlanan


def konusma(parquetler: dict[str, Path], veri: Path) -> tuple[list[Klip], list[str]]:
    klipler, atlanan = [], []
    for bolme, parquet in parquetler.items():
        for satir in satirlar(parquet):
            # FLEURS `id` cümle kimliğidir ve tekrar eder; klip adı ses dosyasından gelir.
            ad = f"{bolme}_{Path(satir['audio']['path']).stem}"
            yol = f"wav/konusma/{ad}.wav"
            sure = wav_yaz(satir["audio"]["bytes"], veri / yol)
            if sure > EN_UZUN_SURE_S:
                atlanan.append(f"konusma/{ad} ({sure:.2f} sn)")
                continue
            klipler.append(
                Klip(
                    id=f"konusma/{ad}",
                    yol=yol,
                    kume="konusma",
                    bolme=bolme,
                    sure_s=sure,
                    referans=satir["raw_transcription"],
                    kaynak="fleurs",
                    kaynak_id=str(satir["id"]),
                    lisans="CC BY 4.0",
                    ek={},
                )
            )
    return sorted(klipler, key=lambda k: k.id), atlanan


def main() -> None:
    veri = KOK / "data"
    ses_parquet = indir(SCICOM, SCICOM_DOSYA, veri / "ham" / "scicom")
    fleurs = {b: indir(FLEURS, d, veri / "ham" / "fleurs") for b, d in FLEURS_DOSYALARI.items()}

    kumeler = {"gercek_ses": gercek_ses(ses_parquet, veri), "konusma": konusma(fleurs, veri)}
    bolmeleri_dogrula([k for klipler, _ in kumeler.values() for k in klipler])
    for kume, (klipler, atlanan) in kumeler.items():
        yol = veri / "manifest" / f"{kume}.jsonl"
        klipleri_yaz(yol, klipler)
        sayilar = Counter(k.bolme for k in klipler)
        print(f"{kume}: dev {sayilar['dev']}, test {sayilar['test']}, atlanan {len(atlanan)}")
        for satir in atlanan:
            print(f"  atlandı (30 sn üstü): {satir}")
        print(f"  {yol.name} sha256 {hashlib.sha256(yol.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()

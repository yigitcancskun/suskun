"""`configs/cumleler.txt` cümlelerini yapay seslerle okutur (A5).

    cd araclar/kalip_uret
    uv run python uret.py --veri ../../data --sesler kadin_genc erkek_genc

Her ses için önce OmniVoice'un "ses tasarımı" kipiyle nötr bir Türkçe cümleden tek bir
örnek üretilir, 40 cümlenin hepsi o örnekten kopyalanarak okunur; böylece bir sesin
klipleri aynı kişiye benzer ve hiçbir gerçek kişinin sesi kopyalanmaz.

Çıktı: `<veri>/wav/kalip/<ses>/<no>.wav` (16 kHz, tek kanal, 16 bit, başta ve sonda 0,5 sn
sessizlik) ve `<veri>/manifest/kalip.jsonl`. Ses dosyaları depoya girmez: OmniVoice
ağırlıkları CC BY-NC lisanslıdır.
"""

import argparse
import os
import sys
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "src"))

from suskun.sozlesme import Klip, klipleri_oku, klipleri_yaz

MODEL = "k2-fsa/OmniVoice"
SURUM = "3fc979d1cd72492cd679c5ac2611e0d7ac047ba1"
LISANS = "CC BY-NC 4.0"
HIZ = 16000
KENAR_S = 0.5
ORNEK_CUMLE = "Merhaba, bugün sizinle kısa bir konu hakkında konuşmak istiyorum."
CINSIYETLER = {"kadin": "female", "erkek": "male"}
YASLAR = {
    "genc": "teenager",
    "genc_yetiskin": "young adult",
    "orta_yasli": "middle-aged",
    "yasli": "elderly",
}
SESLER = {f"{c}_{y}": f"{CINSIYETLER[c]}, {YASLAR[y]}" for c in CINSIYETLER for y in YASLAR}
DEV_SESLERI = ("kadin_genc", "erkek_genc")


def okunus(cumle: str) -> str:
    """Motora verilen metin; klip listesinde cümlenin kendisi durur."""
    return cumle.replace("Altyazı M.K.", "altyazı em ka")


def cumleleri_oku(yol: Path) -> list[str]:
    cumleler = [s.strip() for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    if len(cumleler) != 40:
        raise SystemExit(f"{yol}: 40 cümle beklenirdi, {len(cumleler)} var")
    return cumleler


def tohum(ses: str, no: int) -> int:
    return zlib.crc32(f"{ses}/{no}".encode())


def klip(ses: str, no: int, cumle: str, sure_s: float) -> Klip:
    return Klip(
        id=f"kalip/{ses}_{no:02d}",
        yol=f"wav/kalip/{ses}/{no:02d}.wav",
        kume="kalip",
        bolme="dev" if ses in DEV_SESLERI else "test",
        sure_s=sure_s,
        referans=cumle,
        kaynak="omnivoice",
        kaynak_id=f"{ses}/{no}",
        lisans=LISANS,
        ek={"konusmaci": ses, "cumle_no": no, "motor": "omnivoice", "tohum": tohum(ses, no)},
    )


def main() -> None:
    ayirici = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ayirici.add_argument("--veri", type=Path, default=KOK / "data")
    ayirici.add_argument("--cumleler", type=Path, default=KOK / "configs" / "cumleler.txt")
    ayirici.add_argument("--sesler", nargs="+", choices=list(SESLER), default=list(SESLER))
    secenekler = ayirici.parse_args()
    cumleler = cumleleri_oku(secenekler.cumleler)

    # transformers, ayrı çekirdek kodunu Hub'dan indirip çalıştırabiliyor; gereksiz ve
    # Windows'ta çalışmıyor. Yalnız kurulu paketler kullanılsın.
    os.environ["USE_HUB_KERNELS"] = "NO"

    import torch
    import torchaudio
    from huggingface_hub import snapshot_download
    from omnivoice import OmniVoice

    model = OmniVoice.from_pretrained(
        snapshot_download(MODEL, revision=SURUM), device_map="cuda:0", dtype=torch.float16
    )

    def uret(metin: str, sayi: int, **ayar) -> np.ndarray:
        torch.manual_seed(sayi)
        return model.generate(text=metin, language="tr", **ayar)[0]

    liste = secenekler.veri / "manifest" / "kalip.jsonl"
    klipler = {k.id: k for k in klipleri_oku(liste)} if liste.exists() else {}
    for ses in secenekler.sesler:
        ornek = uret(ORNEK_CUMLE, tohum(ses, 0), instruct=SESLER[ses])
        ornek_yolu = secenekler.veri / "wav" / "kalip_ornek" / f"{ses}.wav"
        ornek_yolu.parent.mkdir(parents=True, exist_ok=True)
        sf.write(ornek_yolu, ornek, model.sampling_rate, subtype="PCM_16")
        kopya = model.create_voice_clone_prompt(ref_audio=str(ornek_yolu), ref_text=ORNEK_CUMLE)
        for no, cumle in enumerate(cumleler, 1):
            dalga = uret(okunus(cumle), tohum(ses, no), voice_clone_prompt=kopya)
            dalga = torchaudio.functional.resample(
                torch.from_numpy(np.asarray(dalga, dtype=np.float32)), model.sampling_rate, HIZ
            ).numpy()
            bosluk = np.zeros(int(KENAR_S * HIZ), dtype=np.float32)
            dalga = np.concatenate([bosluk, dalga, bosluk])
            yeni = klip(ses, no, cumle, len(dalga) / HIZ)
            yol = secenekler.veri / yeni.yol
            yol.parent.mkdir(parents=True, exist_ok=True)
            pcm = np.clip(np.round(dalga * 32768), -32768, 32767).astype(np.int16)
            sf.write(yol, pcm, HIZ, subtype="PCM_16")
            klipler[yeni.id] = yeni
        klipleri_yaz(liste, sorted(klipler.values(), key=lambda k: k.id))
        print(f"{ses}: {len(cumleler)} klip", flush=True)


if __name__ == "__main__":
    main()

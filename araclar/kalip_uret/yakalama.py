"""A5 kabul denetimi: `ham` ayarlı Turbo her sesin 40 cümlesinden kaçını yakalıyor?

Depo kökünden, ana ortamla:

    uv run python araclar/kalip_uret/yakalama.py --veri data --model models/turbo

Yakalama ölçüsü: normalleştirmeden sonra CER <= 0,20 (docs/tasarim.md bölüm 5).
"""

import argparse
import os
import sys
from collections import defaultdict
from pathlib import Path

import soundfile as sf

from suskun.olcum import yakalandi
from suskun.sozlesme import klipleri_oku

KOK = Path(__file__).resolve().parents[2]


def main() -> None:
    ayirici = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ayirici.add_argument("--veri", type=Path, default=KOK / "data")
    ayirici.add_argument("--model", type=Path, default=KOK / "models" / "turbo")
    ayirici.add_argument("--ayrinti", action="store_true", help="kaçırılan klipleri yaz")
    secenekler = ayirici.parse_args()

    paketler = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    os.environ["PATH"] = os.pathsep.join(
        [str(paketler / ad / "bin") for ad in ("cublas", "cudnn")] + [os.environ["PATH"]]
    )
    from faster_whisper import WhisperModel

    model = WhisperModel(str(secenekler.model), device="cuda", compute_type="float16")
    # Tasarım bölüm 3'ün ortak ayarları ve `ham` (susma yasağı açık, zaman damgası açık).
    ayar = {
        "language": "tr",
        "task": "transcribe",
        "beam_size": 5,
        "temperature": 0,
        "condition_on_previous_text": False,
        "compression_ratio_threshold": None,
        "hallucination_silence_threshold": None,
        "no_speech_threshold": None,
        "log_prob_threshold": None,
        "suppress_blank": True,
        "without_timestamps": False,
    }
    sayim = defaultdict(lambda: [0, 0])  # ses -> [kalıp 1-25, karşılaştırma 26-40]
    for klip in klipleri_oku(secenekler.veri / "manifest" / "kalip.jsonl"):
        ses, _ = sf.read(secenekler.veri / klip.yol, dtype="float32")  # koşucuyla aynı okuma
        bolutler, _ = model.transcribe(ses, **ayar)
        cikti = "".join(b.text for b in bolutler).strip()
        oldu = yakalandi(klip.referans, cikti)
        sayim[klip.ek["konusmaci"]][klip.ek["cumle_no"] > 25] += oldu
        if secenekler.ayrinti and not oldu:
            print(f"  kaçtı {klip.id}: {klip.referans!r} -> {cikti!r}")
    for ses, (kalip, diger) in sorted(sayim.items()):
        print(f"{ses}: {kalip + diger}/40 (kalıp {kalip}/25, karşılaştırma {diger}/15)")


if __name__ == "__main__":
    main()

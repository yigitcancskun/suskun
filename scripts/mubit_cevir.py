"""A4: Mubit'i CTranslate2 (float16) biçimine çevirir ve 10 klipte `transformers` ile karşılaştırır.

`uv sync --group donustur` gerekir. `transformers` CPU'da float32 koşar; iki tarafta da
`mubit_zd0` ayarı: dil tr, ışın 1, zaman damgasız ve susma yasağı kapalı.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import soundfile as sf

from suskun import kosucu

KLIP_SAYISI = 5  # her kümeden


def main() -> None:
    kok = kosucu.KOK
    sistemler = kosucu.toml_oku(kok / "configs" / "sistemler.toml")
    tanim = sistemler["model"]["mubit"]
    hf, ct2 = kok / "models" / "mubit-hf", kok / tanim["klasor"]

    from huggingface_hub import snapshot_download

    snapshot_download(tanim["depo"], revision=tanim["commit"], local_dir=hf)
    # Yarıda kesilen çeviri bitmiş sanılmasın diye yan klasöre yapılır, sonra adı değişir.
    yan = ct2.with_name(ct2.name + ".yeni")
    if yan.exists():
        shutil.rmtree(yan)
    if not (ct2 / "model.bin").exists():
        cevirici = Path(sys.executable).with_name("ct2-transformers-converter.exe")
        subprocess.run(
            [cevirici, "--model", hf, "--output_dir", yan, "--quantization", "float16"]
            + ["--copy_files", "tokenizer.json", "preprocessor_config.json"],
            check=True,
        )
        if ct2.exists():
            shutil.rmtree(ct2)
        yan.rename(ct2)

    if not any((kok / "data" / "manifest").glob("*.jsonl")):
        print("Çeviri bitti. Ölçüm verisi olmadığı için karşılaştırma atlandı.")
        return

    klipler, _ = kosucu.klipleri_topla(kok / "data", "dev")
    secilen = []
    for kume in ("konusma", "gercek_ses"):
        adaylar = [k for k in klipler if k.kume == kume]
        secilen += adaylar[:: len(adaylar) // KLIP_SAYISI][:KLIP_SAYISI]
    sesler = [sf.read(kok / "data" / k.yol, dtype="float32")[0] for k in secilen]

    kosucu.cuda_dll_yollarini_ekle()
    import torch
    from faster_whisper import WhisperModel
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    sistem = kosucu.sistem_coz("mubit_zd0", sistemler, None)
    model = WhisperModel(str(ct2), device="cuda", compute_type="float16")
    ct2_metin = [kosucu.klip_coz(model, ses, sistem)[0] for ses in sesler]
    del model

    islemci = WhisperProcessor.from_pretrained(hf)
    hf_model = WhisperForConditionalGeneration.from_pretrained(hf, dtype=torch.float32).eval()
    hf_model.generation_config.begin_suppress_tokens = None
    hf_metin = []
    for ses in sesler:
        girdi = islemci(ses, sampling_rate=16000, return_tensors="pt").input_features
        with torch.no_grad():
            cikti = hf_model.generate(
                girdi, language="tr", task="transcribe", num_beams=1, return_timestamps=False
            )
        hf_metin.append(islemci.batch_decode(cikti, skip_special_tokens=True)[0].strip())

    for klip, a, b in zip(secilen, ct2_metin, hf_metin, strict=True):
        print(f"{'AYNI ' if a == b else 'FARKLI'} {klip.id}\n  ct2: {a!r}\n  hf : {b!r}")
    ayni = sum(a == b for a, b in zip(ct2_metin, hf_metin, strict=True))
    print(f"{ayni}/{len(secilen)} klipte metin birebir aynı")


if __name__ == "__main__":
    main()

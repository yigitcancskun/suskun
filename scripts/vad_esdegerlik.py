"""A3 bitti koşulu: 20 klipte `silero`, kütüphanenin `vad_filter=True` sonucuyla aynı metni verir."""

import soundfile as sf

from suskun import kosucu
from suskun.vad import HIZ, konusma_araliklari


def main() -> None:
    kok = kosucu.KOK
    sistemler = kosucu.toml_oku(kok / "configs" / "sistemler.toml")
    sistem = kosucu.sistem_coz("silero", sistemler, {"temel": "ham"})
    klipler, _ = kosucu.klipleri_topla(kok / "data", "dev")
    # Her kümeden, listeye eşit aralıkla yayılmış 10 klip.
    secilen = []
    for kume in ("gercek_ses", "konusma"):
        adaylar = [k for k in klipler if k.kume == kume]
        secilen += adaylar[:: len(adaylar) // 10][:10]

    kosucu.cuda_dll_yollarini_ekle()
    from faster_whisper import WhisperModel

    model = WhisperModel(
        str(kosucu.model_klasoru(sistemler["model"]["turbo"])),
        device="cuda",
        compute_type="float16",
    )
    ayni = kesilen = bos = 0
    for klip in secilen:
        ses, _hiz = sf.read(kok / "data" / klip.yol, dtype="float32")
        bizim, bolutler, konusma_s = kosucu.klip_coz(model, ses, sistem)
        kutuphane = list(model.transcribe(ses, vad_filter=True, **sistem["cozumleme"])[0])
        onlarin = "".join(b.text for b in kutuphane).strip()
        zaman = [(b.bas, b.son) for b in bolutler] == [(b.start, b.end) for b in kutuphane]
        ayni += bizim == onlarin and zaman
        kesilen += konusma_s < len(ses) / HIZ - 0.05
        bos += not konusma_araliklari(ses, sistem["vad"])
        if bizim != onlarin or not zaman:
            print(f"FARK {klip.id}: {bizim!r} / {onlarin!r} zaman_aynı={zaman}")
    print(
        f"{ayni}/{len(secilen)} klipte metin ve bölüt zamanları aynı "
        f"(VAD'in kestiği {kesilen}, hiç konuşma bulmadığı {bos})"
    )


if __name__ == "__main__":
    main()

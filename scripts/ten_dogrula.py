"""TEN VAD denetimi (GPU gerekmez).

1. `vad.ten_olasiliklari`, TEN deposundaki resmi Python sarmalayıcısıyla pencere pencere aynı mı?
2. Zaman kayması: 2 sn dijital sıfır + konuşma + 2 sn sıfır dizisinde, ilk ve son "konuşma"
   penceresi bilinen başlangıç ve bitişten kaç ms sapıyor? (Silero da yan yana ölçülür.)
"""

import importlib.util

import numpy as np
import soundfile as sf

from suskun import vad
from suskun.kosucu import KOK, klipleri_topla

SESSIZ = 2 * vad.HIZ


def resmi_sarmalayici():
    yol = KOK / "models" / "ten-vad" / "include" / "ten_vad.py"
    tanim = importlib.util.spec_from_file_location("ten_vad_resmi", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul.TenVad


def secilen(klipler, kume, adet):
    adaylar = [k for k in klipler if k.kume == kume]
    return adaylar[:: len(adaylar) // adet][:adet]


def esitlik(klipler) -> None:
    TenVad = resmi_sarmalayici()
    pencere_sayisi = farkli = 0
    en_buyuk = 0.0
    for klip in secilen(klipler, "konusma", 10) + secilen(klipler, "gercek_ses", 10):
        yol = KOK / "data" / klip.yol
        # Resmi örnek gibi: int16 doğrudan dosyadan; sondaki eksik pencere işlenmez.
        pcm = sf.read(yol, dtype="int16")[0]
        resmi = TenVad(hop_size=vad.TEN_PENCERE, threshold=0.5)
        beklenen = np.array(
            [
                resmi.process(pcm[i : i + vad.TEN_PENCERE])[0]
                for i in range(0, len(pcm) - vad.TEN_PENCERE + 1, vad.TEN_PENCERE)
            ],
            dtype=np.float32,
        )
        bizim = vad.ten_olasiliklari(sf.read(yol, dtype="float32")[0])[0]
        fark = np.abs(bizim[: len(beklenen)] - beklenen)
        pencere_sayisi += len(beklenen)
        farkli += int((fark > 0).sum())
        en_buyuk = max(en_buyuk, float(fark.max()))
        assert len(bizim) - len(beklenen) in (0, 1), (klip.id, len(bizim), len(beklenen))
    print(f"eşitlik: 20 klip, {pencere_sayisi} pencere, farklı {farkli}, en büyük fark {en_buyuk}")


def enerjili_bolum(ses: np.ndarray) -> np.ndarray:
    """Baştaki ve sondaki sessizliği 20 ms'lik RMS eşiğiyle kırpar."""
    n = vad.HIZ // 50
    rms = np.sqrt((ses[: len(ses) // n * n].reshape(-1, n) ** 2).mean(axis=1))
    dolu = np.flatnonzero(rms > 0.1 * np.percentile(rms, 95))
    return ses[dolu[0] * n : (dolu[-1] + 1) * n]


def kayma(klipler) -> None:
    sonuc = {ad: ([], []) for ad in vad.OLASILIK_KAYNAKLARI}
    for klip in secilen(klipler, "konusma", 20):
        konusma = enerjili_bolum(sf.read(KOK / "data" / klip.yol, dtype="float32")[0])
        bos = np.zeros(SESSIZ, dtype=np.float32)
        dizi = np.concatenate([bos, konusma, bos])
        bitis = SESSIZ + len(konusma)
        for ad, (baslar, sonlar) in sonuc.items():
            olasiliklar, pencere = vad.OLASILIK_KAYNAKLARI[ad](dizi)
            dolu = np.flatnonzero(olasiliklar >= 0.5)
            baslar.append((dolu[0] * pencere - SESSIZ) / 16)
            sonlar.append(((dolu[-1] + 1) * pencere - bitis) / 16)
    for ad, (baslar, sonlar) in sonuc.items():
        for etiket, degerler in (("başlangıç", baslar), ("bitiş", sonlar)):
            print(
                f"kayma {ad:6} {etiket:9} (ms, + = geç): medyan {np.median(degerler):+.0f}, "
                f"en küçük {min(degerler):+.0f}, en büyük {max(degerler):+.0f} ({len(degerler)} klip)"
            )


def main() -> None:
    klipler, _ = klipleri_topla(KOK / "data", "dev")
    esitlik(klipler)
    kayma(klipler)


if __name__ == "__main__":
    main()

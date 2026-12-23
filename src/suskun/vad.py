"""Silero ve TEN VAD için ortak aralık birleştirme, kenar payı ve kesme yolu.

`araliklar`, faster-whisper 1.2.1 `get_speech_timestamps` mantığının (en uzun konuşma
sınırı olmadan) olasılık dizisi alan halidir; testler ikisinin aynı sonucu verdiğini sınar.
"""

import numpy as np

HIZ = 16000
SILERO_PENCERE = 512


def araliklar(
    olasiliklar,
    pencere: int,
    ses_uzunlugu: int,
    esik: float,
    en_az_konusma_ms: int,
    en_az_sessizlik_ms: int = 2000,
    kenar_payi_ms: int = 400,
) -> list[dict]:
    """Pencere başına konuşma olasılıklarından `[{"start", "end"}]` (örnek sırası) üretir."""
    alt_esik = max(esik - 0.15, 0.01)
    en_az_konusma = HIZ * en_az_konusma_ms / 1000
    en_az_sessizlik = HIZ * en_az_sessizlik_ms / 1000
    pay = HIZ * kenar_payi_ms / 1000

    bulunan = []
    bas = None
    gecici_son = 0
    for i, olasilik in enumerate(olasiliklar):
        konum = pencere * i
        if olasilik >= esik:
            gecici_son = 0
            if bas is None:
                bas = konum
        elif olasilik < alt_esik and bas is not None:
            gecici_son = gecici_son or konum
            if konum - gecici_son >= en_az_sessizlik:
                if gecici_son - bas > en_az_konusma:
                    bulunan.append({"start": bas, "end": gecici_son})
                bas = None
                gecici_son = 0
    if bas is not None and ses_uzunlugu - bas > en_az_konusma:
        bulunan.append({"start": bas, "end": ses_uzunlugu})

    for i, aralik in enumerate(bulunan):
        if i == 0:
            aralik["start"] = int(max(0, aralik["start"] - pay))
        if i == len(bulunan) - 1:
            aralik["end"] = int(min(ses_uzunlugu, aralik["end"] + pay))
            continue
        sonraki = bulunan[i + 1]
        bosluk = sonraki["start"] - aralik["end"]
        if bosluk < 2 * pay:
            aralik["end"] += int(bosluk // 2)
            sonraki["start"] = int(max(0, sonraki["start"] - bosluk // 2))
        else:
            aralik["end"] = int(min(ses_uzunlugu, aralik["end"] + pay))
            sonraki["start"] = int(max(0, sonraki["start"] - pay))
    return bulunan


def silero_olasiliklari(ses: np.ndarray) -> tuple[np.ndarray, int]:
    from faster_whisper.vad import get_vad_model

    # Kütüphaneyle aynı: sondaki eksik pencere sıfırla doldurulur (tam ise bir pencere eklenir).
    dolgulu = np.pad(ses, (0, SILERO_PENCERE - len(ses) % SILERO_PENCERE))
    return np.ravel(get_vad_model()(dolgulu)), SILERO_PENCERE


OLASILIK_KAYNAKLARI = {"silero": silero_olasiliklari}


def konusma_araliklari(ses: np.ndarray, vad: dict) -> list[dict]:
    olasiliklar, pencere = OLASILIK_KAYNAKLARI[vad["tur"]](ses)
    return araliklar(
        olasiliklar,
        pencere,
        len(ses),
        vad["esik"],
        vad["en_az_konusma_ms"],
        vad["en_az_sessizlik_ms"],
        vad["kenar_payi_ms"],
    )

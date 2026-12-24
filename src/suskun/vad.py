"""Silero ve TEN VAD için ortak aralık birleştirme, kenar payı ve kesme yolu.

`araliklar`, faster-whisper 1.2.1 `get_speech_timestamps` mantığının (en uzun konuşma
sınırı olmadan) olasılık dizisi alan halidir; testler ikisinin aynı sonucu verdiğini sınar.

`araliklar` şu MIT lisanslı kodlardan uyarlanmıştır; izin metni LICENSE dosyasındakiyle aynıdır:
Copyright (c) 2023 SYSTRAN (faster-whisper)
Copyright (c) 2020-present Silero Team (silero-vad)
"""

import ctypes
from pathlib import Path

import numpy as np

HIZ = 16000
SILERO_PENCERE = 512
TEN_PENCERE = 256
# TEN deposu git dışındadır; README'deki sabit commit ile klonlanır.
TEN_DLL = Path(__file__).resolve().parents[2] / "models/ten-vad/lib/Windows/x64/ten_vad.dll"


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


def ten_olasiliklari(ses: np.ndarray) -> tuple[np.ndarray, int]:
    """TEN VAD'in hazır Windows DLL'i; her klip için yeni (durumsuz) bir tutamaç açılır."""
    dll = ctypes.CDLL(str(TEN_DLL))
    tutamac = ctypes.c_void_p()
    if dll.ten_vad_create(ctypes.byref(tutamac), ctypes.c_size_t(TEN_PENCERE), ctypes.c_float(0.5)):
        raise RuntimeError("ten_vad_create başarısız")
    pcm = np.clip(np.round(ses * 32768), -32768, 32767).astype(np.int16)
    pcm = np.pad(pcm, (0, -len(pcm) % TEN_PENCERE))
    olasilik, bayrak = ctypes.c_float(), ctypes.c_int()
    olasiliklar = np.empty(len(pcm) // TEN_PENCERE, dtype=np.float32)
    try:
        for i in range(len(olasiliklar)):
            cerceve = pcm[i * TEN_PENCERE : (i + 1) * TEN_PENCERE]
            if dll.ten_vad_process(
                tutamac,
                cerceve.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)),
                ctypes.c_size_t(TEN_PENCERE),
                ctypes.byref(olasilik),
                ctypes.byref(bayrak),
            ):
                raise RuntimeError("ten_vad_process başarısız")
            olasiliklar[i] = olasilik.value
    finally:
        dll.ten_vad_destroy(ctypes.byref(tutamac))
    return olasiliklar, TEN_PENCERE


OLASILIK_KAYNAKLARI = {"silero": silero_olasiliklari, "ten": ten_olasiliklari}


def konusma_araliklari(ses: np.ndarray, vad: dict) -> list[dict]:
    olasiliklar, pencere = OLASILIK_KAYNAKLARI[vad["ad"]](ses)
    return araliklar(
        olasiliklar,
        pencere,
        len(ses),
        vad["esik"],
        vad["en_az_konusma_ms"],
        vad["en_az_sessizlik_ms"],
        vad["kenar_payi_ms"],
    )

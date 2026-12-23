"""Bir sistemi bir bölmenin bütün kliplerinde koşar (A3).

    python -m suskun.kosucu --bolme dev --sistem ham

Çıktı `runs/asama1/<bolme>/<sistem>/{cikti.jsonl,kosu.json}`. Koşu adları, `kosu.json`
anahtarları ve okunan `secim.toml` alanları: docs/kosu-sozlesmesi.md
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import tomllib
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import soundfile as sf

from suskun import vad as vad_modulu
from suskun.sozlesme import (
    Bolut,
    Cikti,
    Klip,
    bolmeleri_dogrula,
    cikti_ekle,
    ciktilari_yaz,
    klipleri_oku,
)

KOK = Path(__file__).resolve().parents[2]
PAKETLER = (
    "faster-whisper",
    "ctranslate2",
    "onnxruntime",
    "numpy",
    "nvidia-cublas-cu12",
    "nvidia-cudnn-cu12",
)
# Devam ederken bunlardan biri değişmişse eski klasöre yazılmaz.
AYAR_ANAHTARLARI = ("sistem", "bolme", "model", "cozumleme", "vad", "paketler")
# Bunları GPU gerektirmeyen son işlem olarak Parça B üretir.
SON_ISLEM = ("kelime", "silero_kelime")
IZGARA = re.compile(r"(silero|ten)_e(\d{2})_k(\d+)")


class KosuHatasi(RuntimeError):
    pass


# --- sistem tanımı ---


def _yoklari_cevir(ayar: dict) -> dict:
    return {ad: None if deger == "yok" else deger for ad, deger in ayar.items()}


def sistem_coz(ad: str, sistemler: dict, secim: dict | None) -> dict:
    """Koşu adından `{"sistem", "model", "cozumleme", "vad"}` üretir."""
    if ad == "silero_e50_k0":
        ad = "silero"
    if ad in SON_ISLEM:
        raise KosuHatasi(f"{ad}: son işlemdir, koşucu çalıştırmaz (Parça B)")

    def sec(anahtar):
        if secim is None or anahtar not in secim:
            raise KosuHatasi(f"{ad}: configs/secim.toml içinde '{anahtar}' gerekli")
        return secim[anahtar]

    def sabit(adi):
        ayar = dict(sistemler["sabit"][adi])
        model = ayar.pop("model", "turbo")
        return model, _yoklari_cevir(sistemler["ortak"] | ayar)

    def serbest():
        damgali = sec("ham_serbest_zaman_damgasi")
        return sabit("ham_serbest_damgali" if damgali else "ham_serbest_damgasiz")

    def temel():
        secilen = sec("temel")
        if secilen not in ("ham", "ham_serbest"):
            raise KosuHatasi(f"secim.toml: temel 'ham' veya 'ham_serbest' olmalı: {secilen!r}")
        return serbest() if secilen == "ham_serbest" else sabit("ham")

    def vad(tur, esik, en_az_konusma_ms):
        return {"tur": tur, "esik": esik, "en_az_konusma_ms": en_az_konusma_ms} | sistemler["vad"]

    ses_kesici = None
    if ad in sistemler["sabit"]:
        model, cozumleme = sabit(ad)
    elif ad == "ham_serbest":
        model, cozumleme = serbest()
    elif ad == "yerlesik":
        model, cozumleme = temel()
        cozumleme = cozumleme | sistemler["yerlesik"]
    elif ad == "silero":
        model, cozumleme = temel()
        ses_kesici = vad("silero", 0.5, 0)
    elif ad in ("silero_ayarli", "ten_ayarli"):
        model, cozumleme = temel()
        secilen = sec(ad)
        ses_kesici = vad(ad.split("_")[0], secilen["esik"], secilen["en_az_konusma_ms"])
    elif eslesme := IZGARA.fullmatch(ad):
        model, cozumleme = temel()
        ses_kesici = vad(eslesme[1], int(eslesme[2]) / 100, int(eslesme[3]))
    else:
        raise KosuHatasi(f"bilinmeyen sistem: {ad}")
    return {"sistem": ad, "model": model, "cozumleme": cozumleme, "vad": ses_kesici}


# --- klip başına çözümleme ---


def klip_coz(model, ses: np.ndarray, sistem: dict, kesici=vad_modulu.konusma_araliklari):
    """`(metin, bölütler, vad_konusma_s)` döndürür. VAD konuşma bulamazsa model çağrılmaz."""
    from faster_whisper.transcribe import restore_speech_timestamps
    from faster_whisper.vad import collect_chunks

    parcalar, konusma_s = None, None
    if sistem["vad"] is not None:
        parcalar = kesici(ses, sistem["vad"])
        konusma_s = sum(p["end"] - p["start"] for p in parcalar) / vad_modulu.HIZ
        if not parcalar:
            return "", [], 0.0
        ses = np.concatenate(collect_chunks(ses, parcalar)[0], axis=0)
    bolutler, _bilgi = model.transcribe(ses, vad_filter=False, **sistem["cozumleme"])
    if parcalar:
        bolutler = restore_speech_timestamps(bolutler, parcalar, vad_modulu.HIZ)
    bolutler = [
        Bolut(
            bas=float(b.start),
            son=float(b.end),
            metin=b.text,
            no_speech_prob=float(b.no_speech_prob),
            avg_logprob=float(b.avg_logprob),
        )
        for b in bolutler
    ]
    return "".join(b.metin for b in bolutler).strip(), bolutler, konusma_s


# --- koşu ---


def klipleri_topla(veri: Path, bolme: str) -> tuple[list[Klip], dict[str, str]]:
    dosyalar = sorted((veri / "manifest").glob("*.jsonl"))
    if not dosyalar:
        raise KosuHatasi(f"klip listesi yok: {veri / 'manifest'} (önce python -m suskun.veri)")
    hepsi = [klip for dosya in dosyalar for klip in klipleri_oku(dosya)]
    bolmeleri_dogrula(hepsi)
    ozetler = {d.name: hashlib.sha256(d.read_bytes()).hexdigest() for d in dosyalar}
    return [k for k in hepsi if k.bolme == bolme], ozetler


def _json_yaz(yol: Path, veri: dict) -> None:
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(gecici, yol)


def onceki_ciktilar(yol: Path, sistem: str) -> list[Cikti]:
    """Yarım kalmış son satırı ve hatalı klipleri atar; bunlar yeniden koşulur."""
    if not yol.exists():
        return []
    tam = [s for s in yol.read_bytes().split(b"\n")[:-1] if s.strip()]
    ciktilar = [Cikti.sozlukten(json.loads(s)) for s in tam]
    if any(c.sistem != sistem for c in ciktilar):
        raise KosuHatasi(f"{yol}: başka sistemin çıktısı var")
    return [c for c in ciktilar if c.hata is None]


def simdi() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def kos(
    klipler: list[Klip],
    ozetler: dict[str, str],
    sistem: dict,
    bolme: str,
    klasor: Path,
    model_yukle,
    ses_oku,
    ortam: dict,
    kesici=vad_modulu.konusma_araliklari,
    bellek=None,
) -> dict:
    """`ortam`: model kimliği, paketler, gpu ve git bilgisi (kosu.json'a yazılır)."""
    klasor.mkdir(parents=True, exist_ok=True)
    kosu_yolu, cikti_yolu = klasor / "kosu.json", klasor / "cikti.jsonl"
    yeni = {
        "sema": 1,
        "sistem": sistem["sistem"],
        "bolme": bolme,
        "model": ortam["model"],
        "cozumleme": sistem["cozumleme"],
        "vad": sistem["vad"],
        "paketler": ortam["paketler"],
        "gpu": ortam["gpu"],
        "klip_listeleri": ozetler,
        "klip_sayisi": len(klipler),
        "hatali_klip_sayisi": None,
        "gpu_bellek_mib": {"tepe_toplam": None, "tepe_pay": None},
        "git_commit": ortam["git_commit"],
        "baslangic": simdi(),
        "bitis": None,
        "oturumlar": [],
    }
    if kosu_yolu.exists():
        eski = json.loads(kosu_yolu.read_text(encoding="utf-8"))
        degisen = [a for a in AYAR_ANAHTARLARI if eski[a] != yeni[a]]
        degisen += [
            f"klip listesi {ad}"
            for ad, ozet in eski["klip_listeleri"].items()
            if ozetler.get(ad) != ozet
        ]
        if degisen:
            raise KosuHatasi(
                f"{klasor}: ayar değişmiş ({', '.join(degisen)}). Bu klasöre yazılmaz; "
                "eskisini başka yere taşıyın."
            )
        for anahtar in ("baslangic", "git_commit", "oturumlar", "gpu_bellek_mib"):
            yeni[anahtar] = eski[anahtar]
    elif cikti_yolu.exists():
        raise KosuHatasi(f"{klasor}: cikti.jsonl var ama kosu.json yok")

    ciktilar = onceki_ciktilar(cikti_yolu, sistem["sistem"])
    bitmis = {c.id for c in ciktilar}
    kalan = [k for k in klipler if k.id not in bitmis]
    ciktilari_yaz(cikti_yolu, ciktilar)
    oturum = {
        "baslangic": simdi(),
        "bitis": None,
        "git_commit": ortam["git_commit"],
        "git_kirli": ortam["git_kirli"],
        "islenen": 0,
        "gpu_once_mib": None,
        "gpu_tepe_mib": None,
    }
    yeni["oturumlar"].append(oturum)
    _json_yaz(kosu_yolu, yeni)

    if kalan:
        izleyici = bellek() if bellek else None
        model = model_yukle()
        # Isınma: ilk kliplerin süresine yükleme maliyeti karışmasın.
        klip_coz(model, np.zeros(vad_modulu.HIZ, dtype=np.float32), sistem | {"vad": None})
        with open(cikti_yolu, "a", encoding="utf-8", newline="\n") as dosya:
            for klip in kalan:
                t0 = None
                try:
                    ses = ses_oku(klip)
                    t0 = time.perf_counter()
                    metin, bolutler, konusma_s = klip_coz(model, ses, sistem, kesici)
                    gecikme = (time.perf_counter() - t0) * 1000
                    cikti = Cikti(
                        klip.id, sistem["sistem"], metin, bolutler, gecikme, konusma_s, None
                    )
                except Exception as hata:  # noqa: BLE001 - tek klip koşuyu durdurmaz
                    gecikme = (time.perf_counter() - t0) * 1000 if t0 else 0.0
                    cikti = Cikti(
                        klip.id,
                        sistem["sistem"],
                        "",
                        [],
                        gecikme,
                        None,
                        f"{type(hata).__name__}: {hata}",
                    )
                cikti_ekle(dosya, cikti)
                ciktilar.append(cikti)
                oturum["islenen"] += 1
                if oturum["islenen"] % 100 == 0:
                    print(f"  {sistem['sistem']}: {oturum['islenen']}/{len(kalan)}", flush=True)
        if izleyici:
            once, tepe = izleyici.bitir()
            oturum["gpu_once_mib"], oturum["gpu_tepe_mib"] = once, tepe
            onceki = yeni["gpu_bellek_mib"]
            yeni["gpu_bellek_mib"] = {
                "tepe_toplam": max(tepe, onceki["tepe_toplam"] or 0),
                "tepe_pay": max(tepe - once, onceki["tepe_pay"] or 0),
            }

    oturum["bitis"] = yeni["bitis"] = simdi()
    yeni["hatali_klip_sayisi"] = sum(c.hata is not None for c in ciktilar)
    _json_yaz(kosu_yolu, yeni)
    return yeni


# --- gerçek ortam ---


def cuda_dll_yollarini_ekle() -> None:
    """Windows'ta pip ile gelen cuBLAS ve cuDNN DLL'leri PATH'e eklenmeden bulunmuyor."""
    paketler = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    ekler = [str(paketler / ad / "bin") for ad in ("cublas", "cudnn")]
    os.environ["PATH"] = os.pathsep.join(ekler + [os.environ["PATH"]])


class BellekIzleyici:
    """Kartın toplam kullanımını örnekler (WDDM süreç başına bellek bildirmiyor)."""

    def __init__(self):
        import pynvml

        self.nvml = pynvml
        pynvml.nvmlInit()
        self.kart = pynvml.nvmlDeviceGetHandleByIndex(0)
        self.once = self.tepe = self.kullanim()
        self.dur = threading.Event()
        self.is_parcacigi = threading.Thread(target=self._ornekle, daemon=True)
        self.is_parcacigi.start()

    def kullanim(self) -> int:
        return self.nvml.nvmlDeviceGetMemoryInfo(self.kart).used // 2**20

    def gpu(self) -> dict:
        return {
            "ad": self.nvml.nvmlDeviceGetName(self.kart),
            "surucu": self.nvml.nvmlSystemGetDriverVersion(),
        }

    def _ornekle(self):
        while not self.dur.wait(0.05):
            self.tepe = max(self.tepe, self.kullanim())

    def bitir(self) -> tuple[int, int]:
        self.dur.set()
        self.is_parcacigi.join()
        return self.once, self.tepe


def gpu_bosalana_kadar_bekle(sinir_mib: int) -> dict:
    """Kartı başkası kullanıyorsa sıraya girer. Kart bilgisini döndürür."""
    izleyici = BellekIzleyici()
    izleyici.bitir()
    while (dolu := izleyici.kullanim()) > sinir_mib:
        print(f"GPU'da {dolu} MiB dolu (> {sinir_mib}); 60 sn bekliyorum", flush=True)
        time.sleep(60)
    return izleyici.gpu()


def git(*argumanlar) -> str:
    return subprocess.run(
        ["git", *argumanlar], cwd=KOK, capture_output=True, text=True, check=True
    ).stdout.strip()


def toml_oku(yol: Path) -> dict:
    with open(yol, "rb") as dosya:
        return tomllib.load(dosya)


def model_klasoru(tanim: dict) -> Path:
    klasor = KOK / tanim["klasor"]
    if (klasor / "model.bin").exists():
        return klasor
    if tanim["klasor"] == "models/mubit-ct2":
        raise KosuHatasi("Mubit çevrilmemiş: scripts/mubit_cevir.py")
    from huggingface_hub import snapshot_download

    snapshot_download(tanim["depo"], revision=tanim["commit"], local_dir=klasor)
    return klasor


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.kosucu")
    ayirici.add_argument("--bolme", required=True, choices=["dev", "test"])
    ayirici.add_argument("--sistem", required=True, nargs="+")
    ayirici.add_argument(
        "--en-fazla-dolu", type=int, default=2500, help="başlamadan önce GPU'da dolu MiB sınırı"
    )
    secenekler = ayirici.parse_args(argumanlar)
    os.environ.setdefault("HF_HOME", str(KOK / "models" / "hf"))

    sistemler = toml_oku(KOK / "configs" / "sistemler.toml")
    secim_yolu = KOK / "configs" / "secim.toml"
    secim = toml_oku(secim_yolu) if secim_yolu.exists() else None
    # Hatalı ad varsa hiçbir koşu başlamadan söylensin.
    cozulen = [sistem_coz(ad, sistemler, secim) for ad in secenekler.sistem]
    klipler, ozetler = klipleri_topla(KOK / "data", secenekler.bolme)

    cuda_dll_yollarini_ekle()
    from faster_whisper import WhisperModel

    def ses_oku(klip):
        ses, hiz = sf.read(KOK / "data" / klip.yol, dtype="float32")
        if hiz != vad_modulu.HIZ or ses.ndim != 1:
            raise ValueError(f"{klip.yol}: 16 kHz tek kanal değil")
        return ses

    for sistem in cozulen:
        tanim = sistemler["model"][sistem["model"]]
        yol = model_klasoru(tanim)
        ortam = {
            "model": {"ad": sistem["model"], "depo": tanim["depo"], "commit": tanim["commit"]},
            "paketler": {ad: version(ad) for ad in PAKETLER},
            "gpu": gpu_bosalana_kadar_bekle(secenekler.en_fazla_dolu),
            "git_commit": git("rev-parse", "HEAD"),
            "git_kirli": bool(git("status", "--porcelain")),
        }
        print(f"{sistem['sistem']} ({secenekler.bolme}): {len(klipler)} klip", flush=True)
        sonuc = kos(
            klipler,
            ozetler,
            sistem,
            secenekler.bolme,
            KOK / "runs" / "asama1" / secenekler.bolme / sistem["sistem"],
            lambda yol=yol: WhisperModel(str(yol), device="cuda", compute_type="float16"),
            ses_oku,
            ortam,
            bellek=BellekIzleyici,
        )
        print(
            f"  bitti: {sonuc['oturumlar'][-1]['islenen']} yeni, "
            f"hatalı {sonuc['hatali_klip_sayisi']}, bellek {sonuc['gpu_bellek_mib']}",
            flush=True,
        )


if __name__ == "__main__":
    main()

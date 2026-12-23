"""Bir sistemi bir bölmenin bütün kliplerinde koşar (A3).

    python -m suskun.kosucu --bolme dev --sistem ham

Çıktı `<cikti>/<bolme>/<sistem>/{cikti.jsonl,kosu.json}`; `--cikti` varsayılanı `runs/asama1`,
klip listeleri ve ses `--veri` (varsayılan `data`) altından okunur. Koşu adları, `kosu.json`
anahtarları ve okunan `secim.toml` alanları: docs/kosu-sozlesmesi.md
"""

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import tomllib
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import soundfile as sf

from suskun import vad as vad_modulu
from suskun.sozlesme import (
    HIZ_ISINMA,
    KOSU_BOLMELERI,
    Bolut,
    Cikti,
    Klip,
    bolmeleri_dogrula,
    cikti_ekle,
    ciktilari_yaz,
    klipleri_oku,
    kosu_devam_farklari,
    kosu_oku,
    kosu_yaz,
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
# Bunları GPU gerektirmeyen son işlem olarak Parça B üretir.
SON_ISLEM = ("kelime", "silero_kelime")
IZGARA = re.compile(r"(silero|ten)_e(\d{2})_k(\d+)")
HIZ_KLIP = 105
HIZ_EN_FAZLA_MIB = 2000
HIZ_EN_FAZLA_YUK = 10
ORNEKLEME_MS = 50


class KosuHatasi(RuntimeError):
    pass


# --- sistem tanımı ---


def _yoklari_cevir(ayar: dict) -> dict:
    return {ad: None if deger == "yok" else deger for ad, deger in ayar.items()}


def sistem_coz(ad: str, sistemler: dict, secim: dict | None) -> dict:
    """Koşu adından `{"sistem", "model", "cozumleme", "vad"}` üretir."""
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
        return sabit("ham_serbest_zd1" if damgali else "ham_serbest_zd0")

    def temel():
        secilen = sec("temel")
        if secilen not in ("ham", "ham_serbest"):
            raise KosuHatasi(f"secim.toml: temel 'ham' veya 'ham_serbest' olmalı: {secilen!r}")
        return serbest() if secilen == "ham_serbest" else sabit("ham")

    def vad(tur, esik, en_az_konusma_ms):
        return {
            "ad": tur,
            "surum": sistemler["vad_surumu"][tur],
            "esik": esik,
            "bitis_esigi": round(max(esik - 0.15, 0.01), 4),
            "en_az_konusma_ms": en_az_konusma_ms,
        } | sistemler["vad"]

    def mubit():
        return sabit("mubit_zd1" if sec("mubit_zaman_damgasi") else "mubit_zd0")

    def ayarli(tur):
        secilen = sec(f"{tur}_ayarli")
        return vad(tur, secilen["esik"], secilen["en_az_konusma_ms"])

    ses_kesici = None
    if ad in sistemler["sabit"]:
        model, cozumleme = sabit(ad)
    elif ad == "ham_serbest":
        model, cozumleme = serbest()
    elif ad == "mubit":
        model, cozumleme = mubit()
    elif ad == "silero_mubit":
        model, cozumleme = mubit()
        ses_kesici = ayarli("silero")
    elif ad == "yerlesik":
        model, cozumleme = temel()
        cozumleme = cozumleme | sistemler["yerlesik"]
    elif ad == "silero":
        model, cozumleme = temel()
        ses_kesici = vad("silero", 0.5, 0)
    elif ad in ("silero_ayarli", "ten_ayarli"):
        model, cozumleme = temel()
        ses_kesici = ayarli(ad.split("_")[0])
    elif eslesme := IZGARA.fullmatch(ad):
        model, cozumleme = temel()
        ses_kesici = vad(eslesme[1], int(eslesme[2]) / 100, int(eslesme[3]))
    else:
        raise KosuHatasi(f"bilinmeyen sistem: {ad}")
    return {"sistem": ad, "model": model, "cozumleme": cozumleme, "vad": ses_kesici}


def klasorleri_coz(veri: str, cikti: str, sistemler: list[str]) -> tuple[Path, Path]:
    """`--veri` ve `--cikti` yolları (görelise depo köküne göre).

    Birinci aşamanın klasörü `runs/asama1`'e başka veriyle veya `silero_mubit` ile yazılmaz.
    """
    veri_yolu, cikti_yolu = (KOK / veri).resolve(), (KOK / cikti).resolve()
    ek = veri_yolu != (KOK / "data").resolve() or "silero_mubit" in sistemler
    if ek and cikti_yolu.is_relative_to((KOK / "runs" / "asama1").resolve()):
        raise KosuHatasi(
            "runs/asama1 birinci aşamanındır: --veri veya silero_mubit ile --cikti verin"
        )
    return veri_yolu, cikti_yolu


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


def klipleri_topla(veri: Path, bolme: str) -> tuple[list[Klip], list[dict]]:
    """Koşulacak klipler ve `kosu.json` için `manifestler` listesi."""
    dosyalar = sorted((veri / "manifest").glob("*.jsonl"))
    if not dosyalar:
        raise KosuHatasi(f"klip listesi yok: {veri / 'manifest'} (önce python -m suskun.veri)")
    listeler = {d: klipleri_oku(d) for d in dosyalar}
    bolmeleri_dogrula([k for liste in listeler.values() for k in liste])
    if bolme == "hiz":
        dosyalar = [d for d in dosyalar if d.stem == "konusma"]
        adaylar = sorted(
            (k for d in dosyalar for k in listeler[d] if k.bolme == "test"), key=lambda k: k.id
        )
        if len(adaylar) < HIZ_KLIP:
            raise KosuHatasi(f"hiz koşusu için {HIZ_KLIP} konusma test klibi gerekli")
        secilen = {d: adaylar[:HIZ_KLIP] for d in dosyalar}
    else:
        secilen = {d: [k for k in listeler[d] if k.bolme == bolme] for d in dosyalar}
    manifestler = [
        {
            "kume": d.stem,
            "yol": d.relative_to(veri).as_posix(),
            "sha256": hashlib.sha256(d.read_bytes()).hexdigest(),
            "klip_sayisi": len(secilen[d]),
        }
        for d in dosyalar
    ]
    return [k for d in dosyalar for k in secilen[d]], manifestler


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
    return datetime.now(UTC).isoformat(timespec="seconds")


def kos(
    klipler: list[Klip],
    manifestler: list[dict],
    sistem: dict,
    bolme: str,
    klasor: Path,
    model_yukle,
    ses_oku,
    ortam: dict,
    olc,
    izle=None,
    kesici=vad_modulu.konusma_araliklari,
) -> dict:
    """`ortam`: `kosu.json`'daki `model`, `gpu`, `ortam`, `git` alanları.

    `olc()` model yüklenmeden önce kartın `{"once_mib", "once_yuk"}` değerini verir.
    `izle()` kartı örnekleyen nesne döndürür; `bitir()` tepe MiB'dir.
    """
    klasor.mkdir(parents=True, exist_ok=True)
    kosu_yolu, cikti_yolu = klasor / "kosu.json", klasor / "cikti.jsonl"
    yeni = {
        "sozlesme_surumu": 1,
        "sistem": sistem["sistem"],
        "bolme": bolme,
        "model": ortam["model"],
        "cozumleme": sistem["cozumleme"],
        "vad": sistem["vad"],
        "manifestler": manifestler,
    }
    eski = kosu_oku(kosu_yolu) if kosu_yolu.exists() else None
    bastan = False
    if eski and bolme == "hiz" and eski["durum"] == "suruyor":
        # Yarıda kalan hız koşusu sürdürülmez, baştan başlar.
        eski, bastan = None, True
    if eski:
        degisen = kosu_devam_farklari(eski, yeni)
        if degisen:
            raise KosuHatasi(
                f"{klasor}: ayar değişmiş ({', '.join(degisen)}). Bu klasöre yazılmaz; "
                "eskisini başka yere taşıyın."
            )
        if bolme == "hiz" and eski["sayim"]["hatali"]:
            # Hatalı klip tek başına yeniden ölçülemez: hız koşusu tek oturumdur.
            eski, bastan = None, True
    elif not bastan and cikti_yolu.exists():
        raise KosuHatasi(f"{klasor}: cikti.jsonl var ama kosu.json yok")

    # Baştan başlayan koşunun eski dosyaları ancak kart denetimi geçilince üzerine yazılır.
    ciktilar = [] if bastan else onceki_ciktilar(cikti_yolu, sistem["sistem"])
    bitmis = {c.id for c in ciktilar}
    kalan = [k for k in klipler if k.id not in bitmis]
    if eski and eski["durum"] == "bitti" and not kalan:
        return eski
    if eski and bolme == "test" and eski["git"]["commit"] != ortam["git"]["commit"]:
        raise KosuHatasi(
            f"{klasor}: test koşusu {eski['git']['commit']} commit'iyle başladı, "
            f"{ortam['git']['commit']} ile sürdürülemez."
        )

    olcum = olc()
    if bolme == "hiz" and (
        olcum["once_mib"] > HIZ_EN_FAZLA_MIB or olcum["once_yuk"] > HIZ_EN_FAZLA_YUK
    ):
        raise KosuHatasi(
            f"kart meşgul ({olcum['once_mib']} MiB, yük %{olcum['once_yuk']}): hız ölçülmez "
            f"(sınır {HIZ_EN_FAZLA_MIB} MiB, %{HIZ_EN_FAZLA_YUK})"
        )
    if eski:
        kayit = eski | {"durum": "suruyor", "bitis": None}
        kayit["oturum_sayisi"] += 1
        kayit["git"] = kayit["git"] | {"temiz": eski["git"]["temiz"] and ortam["git"]["temiz"]}
    else:
        kayit = yeni | {
            "durum": "suruyor",
            "baslangic": simdi(),
            "bitis": None,
            "oturum_sayisi": 1,
            "sayim": {},
            "bellek": {
                "once_mib": olcum["once_mib"],
                "tepe_mib": olcum["once_mib"],
                "ornekleme_ms": ORNEKLEME_MS,
            },
            "gpu": ortam["gpu"] | {"once_yuk": olcum["once_yuk"]},
            "ortam": ortam["ortam"],
            "git": ortam["git"],
        }

    def kaydet():
        kayit["sayim"] = {
            "beklenen": len(klipler),
            "yazilan": len(ciktilar),
            "hatali": sum(c.hata is not None for c in ciktilar),
            "isinma": HIZ_ISINMA if bolme == "hiz" else 0,
        }
        kosu_yaz(kosu_yolu, kayit)

    ciktilari_yaz(cikti_yolu, ciktilar)
    kaydet()
    izleyici = izle() if izle else None
    try:
        if kalan:
            model = model_yukle()
            # Isınma: ilk kliplerin süresine yükleme maliyeti karışmasın.
            klip_coz(model, np.zeros(vad_modulu.HIZ, dtype=np.float32), sistem | {"vad": None})
            with open(cikti_yolu, "a", encoding="utf-8", newline="\n") as dosya:
                for klip in kalan:
                    cikti = _klip_kos(model, klip, sistem, ses_oku, kesici)
                    cikti_ekle(dosya, cikti)
                    ciktilar.append(cikti)
                    if len(ciktilar) % 100 == 0:
                        print(f"  {sistem['sistem']}: {len(ciktilar)}/{len(klipler)}", flush=True)
        kayit["durum"], kayit["bitis"] = "bitti", simdi()
    finally:
        if izleyici:
            kayit["bellek"]["tepe_mib"] = max(izleyici.bitir(), kayit["bellek"]["tepe_mib"])
        kaydet()
    return kayit


def _klip_kos(model, klip: Klip, sistem: dict, ses_oku, kesici) -> Cikti:
    t0 = None
    try:
        ses = ses_oku(klip)
        t0 = time.perf_counter()
        metin, bolutler, konusma_s = klip_coz(model, ses, sistem, kesici)
        gecikme = (time.perf_counter() - t0) * 1000
        return Cikti(klip.id, sistem["sistem"], metin, bolutler, gecikme, konusma_s, None)
    except Exception as hata:  # noqa: BLE001 - tek klip koşuyu durdurmaz
        gecikme = (time.perf_counter() - t0) * 1000 if t0 else 0.0
        mesaj = f"{type(hata).__name__}: {hata}"
        return Cikti(klip.id, sistem["sistem"], "", [], gecikme, None, mesaj)


# --- gerçek ortam ---


def cuda_dll_yollarini_ekle() -> None:
    """Windows'ta pip ile gelen cuBLAS ve cuDNN DLL'leri PATH'e eklenmeden bulunmuyor."""
    paketler = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    ekler = [str(paketler / ad / "bin") for ad in ("cublas", "cudnn")]
    os.environ["PATH"] = os.pathsep.join(ekler + [os.environ["PATH"]])


class Kart:
    """NVML ile kartın toplam kullanımı (Windows süreç başına bellek bildirmiyor)."""

    def __init__(self):
        import pynvml

        self.nvml = pynvml
        pynvml.nvmlInit()
        self.kart = pynvml.nvmlDeviceGetHandleByIndex(0)

    def kullanim_mib(self) -> int:
        return self.nvml.nvmlDeviceGetMemoryInfo(self.kart).used // 2**20

    def bilgi(self) -> dict:
        return {
            "ad": self.nvml.nvmlDeviceGetName(self.kart),
            "surucu": self.nvml.nvmlSystemGetDriverVersion(),
            "toplam_mib": self.nvml.nvmlDeviceGetMemoryInfo(self.kart).total // 2**20,
        }

    def olc(self, saniye: float = 5.0) -> dict:
        """Kartın kullanımını ve `saniye` boyunca ortalama yükünü ölçer."""
        yukler, mib = [], []
        for _ in range(int(saniye / 0.2)):
            yukler.append(self.nvml.nvmlDeviceGetUtilizationRates(self.kart).gpu)
            mib.append(self.kullanim_mib())
            time.sleep(0.2)
        return {"once_mib": max(mib), "once_yuk": round(sum(yukler) / len(yukler), 1)}


class Izleyici:
    def __init__(self, kart: Kart):
        self.kart = kart
        self.tepe = kart.kullanim_mib()
        self.dur = threading.Event()
        self.is_parcacigi = threading.Thread(target=self._ornekle, daemon=True)
        self.is_parcacigi.start()

    def _ornekle(self):
        while not self.dur.wait(ORNEKLEME_MS / 1000):
            self.tepe = max(self.tepe, self.kart.kullanim_mib())

    def bitir(self) -> int:
        self.dur.set()
        self.is_parcacigi.join()
        return self.tepe


def git(*argumanlar) -> str:
    return subprocess.run(
        ["git", *argumanlar], cwd=KOK, capture_output=True, text=True, check=True
    ).stdout.strip()


def toml_oku(yol: Path) -> dict:
    with open(yol, "rb") as dosya:
        return tomllib.load(dosya)


def model_kaydi(tanim: dict) -> dict:
    """`kosu.json`'daki `model` alanı."""
    return {
        "ad": tanim["depo"],
        "commit": tanim["commit"],
        "yerel_yol": tanim["klasor"] if tanim.get("cevrilmis") else None,
        "hesap_turu": "float16",
    }


def model_klasoru(tanim: dict) -> Path:
    klasor = KOK / tanim["klasor"]
    if (klasor / "model.bin").exists():
        return klasor
    if tanim.get("cevrilmis"):
        raise KosuHatasi(f"{tanim['klasor']} yok: scripts/mubit_cevir.py")
    from huggingface_hub import snapshot_download

    snapshot_download(tanim["depo"], revision=tanim["commit"], local_dir=klasor)
    return klasor


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.kosucu")
    ayirici.add_argument("--bolme", required=True, choices=KOSU_BOLMELERI)
    ayirici.add_argument("--sistem", required=True, nargs="+")
    ayirici.add_argument(
        "--en-fazla-dolu",
        type=int,
        default=2500,
        help="dev/test: kartta bundan fazla MiB doluysa boşalana kadar bekle",
    )
    ayirici.add_argument("--veri", default="data", help="klip listeleri ve ses klasörü")
    ayirici.add_argument("--cikti", default="runs/asama1", help="koşuların yazılacağı klasör")
    secenekler = ayirici.parse_args(argumanlar)
    bolme = secenekler.bolme
    os.environ.setdefault("HF_HOME", str(KOK / "models" / "hf"))
    if bolme == "hiz" and len(secenekler.sistem) != 1:
        raise KosuHatasi("hiz koşusunda her süreçte tek sistem ölçülür")

    veri, cikti = klasorleri_coz(secenekler.veri, secenekler.cikti, secenekler.sistem)
    sistemler = toml_oku(KOK / "configs" / "sistemler.toml")
    secim_yolu = KOK / "configs" / "secim.toml"
    secim = toml_oku(secim_yolu) if secim_yolu.exists() else None
    # Hatalı ad varsa hiçbir koşu başlamadan söylensin.
    cozulen = [sistem_coz(ad, sistemler, secim) for ad in secenekler.sistem]
    klipler, manifestler = klipleri_topla(veri, bolme)

    cuda_dll_yollarini_ekle()
    from faster_whisper import WhisperModel

    kart = Kart()

    def olc():
        # Hız koşusu beklemez, meşgulse reddeder (kos içinde); diğerleri sıraya girer.
        while bolme != "hiz" and (dolu := kart.kullanim_mib()) > secenekler.en_fazla_dolu:
            print(f"GPU'da {dolu} MiB dolu; 60 sn bekliyorum", flush=True)
            time.sleep(60)
        return kart.olc()

    def ses_oku(klip):
        ses, hiz = sf.read(veri / klip.yol, dtype="float32")
        if hiz != vad_modulu.HIZ or ses.ndim != 1:
            raise ValueError(f"{klip.yol}: 16 kHz tek kanal değil")
        return ses

    for sistem in cozulen:
        tanim = sistemler["model"][sistem["model"]]
        yol = model_klasoru(tanim)
        ortam = {
            "model": model_kaydi(tanim),
            "gpu": kart.bilgi(),
            "ortam": {
                "isletim_sistemi": platform.platform(),
                "python": platform.python_version(),
                "paketler": {ad: version(ad) for ad in PAKETLER},
            },
            "git": {
                "commit": git("rev-parse", "HEAD"),
                "temiz": not git("status", "--porcelain"),
            },
        }
        if bolme == "test" and not ortam["git"]["temiz"]:
            raise KosuHatasi("test koşusu için çalışma ağacı temiz olmalı")
        print(f"{sistem['sistem']} ({bolme}): {len(klipler)} klip", flush=True)
        sonuc = kos(
            klipler,
            manifestler,
            sistem,
            bolme,
            cikti / bolme / sistem["sistem"],
            lambda yol=yol: WhisperModel(str(yol), device="cuda", compute_type="float16"),
            ses_oku,
            ortam,
            olc,
            izle=lambda: Izleyici(kart),
        )
        print(f"  {sonuc['durum']}: {sonuc['sayim']}, bellek {sonuc['bellek']}", flush=True)


if __name__ == "__main__":
    main()

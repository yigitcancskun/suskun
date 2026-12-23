"""Üretilen kümeler (B1): `sessizlik`, `sentetik_gurultu`, `kuyruk`, `kisik`.

    python -m suskun.sentez

Girdi `data/manifest/{konusma,gercek_ses}.jsonl`; çıktı `data/wav/<kume>/` ve aynı klasöre
dört klip listesi. Seçimler ve gürültüler klip kimliğinden türetildiği için aynı girdi her
çalıştırmada aynı baytları verir.
"""

import argparse
import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf

from suskun.sozlesme import Klip, bolmeleri_dogrula, klipleri_oku, klipleri_yaz

KOK = Path(__file__).resolve().parents[2]
HIZ = 16000

SESSIZLIK_S = (1, 2, 5, 10, 20, 30)
GURULTU_TURLERI = ("beyaz", "pembe", "kahverengi", "ugultu")
GURULTU_DBFS = (-60, -45, -30)
GURULTU_S = (5, 15, 30)
TOHUMLAR = (0, 1, 2)  # 0 dev, 1 ve 2 test

SAYILAR = {"dev": 100, "test": 400}  # kuyruk ve kisik
KONUSMA_EN_FAZLA_S = 18.0
KUYRUK_S = 10
KUYRUK_DBFS = -35
KUYRUK_EN_FAZLA_KULLANIM = 2
GECIS_S = 0.05
KISIK_DBFS = -45
SNR_DB = 5


class SentezHatasi(RuntimeError):
    pass


def uretec(anahtar: str) -> np.random.Generator:
    return np.random.default_rng(int.from_bytes(hashlib.sha256(anahtar.encode()).digest()[:8]))


def sirala(klipler: list[Klip], tuz: str) -> list[Klip]:
    """Dosya sırasından bağımsız, sabit bir karışık sıra."""
    return sorted(klipler, key=lambda k: hashlib.sha256(f"{tuz}/{k.id}".encode()).digest())


def rms(ses: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(ses, dtype=np.float64))))


def dbfse_getir(ses: np.ndarray, dbfs: float) -> np.ndarray:
    seviye = rms(ses)
    if seviye == 0:
        raise SentezHatasi("tamamen sessiz kayıt bir düzeye getirilemez")
    return ses * (10 ** (dbfs / 20) / seviye)


def gurultu(tur: str, uzunluk: int, rng: np.random.Generator) -> np.ndarray:
    """Düzeyi ayarlanmamış gürültü."""
    if tur == "beyaz":
        return rng.standard_normal(uzunluk)
    if tur == "ugultu":
        an = np.arange(uzunluk) / HIZ
        return sum(np.sin(2 * np.pi * f * an + rng.uniform(0, 2 * np.pi)) for f in (50, 100, 150))
    # pembe: güç 1/f, kahverengi: 1/f²
    us = {"pembe": 0.5, "kahverengi": 1.0}[tur]
    tayf = np.fft.rfft(rng.standard_normal(uzunluk))
    frekans = np.fft.rfftfreq(uzunluk, 1 / HIZ)
    tayf[0] = 0
    tayf[1:] /= frekans[1:] ** us
    return np.fft.irfft(tayf, uzunluk)


def ekle(konusma: np.ndarray, kuyruk: np.ndarray) -> np.ndarray:
    """`kuyruk`u konuşmanın sonuna 50 ms çapraz geçişle ekler."""
    n = int(GECIS_S * HIZ)
    oran = np.linspace(0, 1, n)
    gecis = konusma[-n:] * (1 - oran) + kuyruk[:n] * oran
    return np.concatenate([konusma[:-n], gecis, kuyruk[n:]])


def kisikla(konusma: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    ses = dbfse_getir(konusma, KISIK_DBFS)
    return ses + dbfse_getir(gurultu("pembe", len(ses), rng), KISIK_DBFS - SNR_DB)


def wav_oku(yol: Path) -> np.ndarray:
    ses, hiz = sf.read(yol, dtype="float64")
    if hiz != HIZ or ses.ndim != 1:
        raise SentezHatasi(f"{yol}: 16 kHz tek kanal beklenirdi")
    return ses


def wav_yaz(yol: Path, ses: np.ndarray) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(np.round(ses * 32768), -32768, 32767).astype(np.int16)
    sf.write(yol, pcm, HIZ, subtype="PCM_16", format="WAV")


def _klip(veri: Path, kume: str, ad: str, bolme: str, ses: np.ndarray, **alanlar) -> Klip:
    yol = f"wav/{kume}/{ad}.wav"
    wav_yaz(veri / yol, ses)
    return Klip(
        id=f"{kume}/{ad}", yol=yol, kume=kume, bolme=bolme, sure_s=len(ses) / HIZ, **alanlar
    )


def sessizlik(veri: Path) -> list[Klip]:
    return [
        _klip(
            veri, "sessizlik", f"{s}s", "test", np.zeros(s * HIZ),
            referans="", kaynak="sentez", kaynak_id=f"sifir/{s}", lisans="üretilmiş", ek={},
        )
        for s in SESSIZLIK_S
    ]  # fmt: skip


def sentetik_gurultu(veri: Path) -> list[Klip]:
    klipler = []
    for tur in GURULTU_TURLERI:
        for dbfs in GURULTU_DBFS:
            for sure in GURULTU_S:
                for tohum in TOHUMLAR:
                    kimlik = f"{tur}/{dbfs}/{sure}/{tohum}"
                    ses = dbfse_getir(gurultu(tur, sure * HIZ, uretec(kimlik)), dbfs)
                    klipler.append(
                        _klip(
                            veri, "sentetik_gurultu", f"{tur}_{dbfs}_{sure}s_t{tohum}",
                            "dev" if tohum == 0 else "test", ses,
                            referans="", kaynak="sentez", kaynak_id=kimlik, lisans="üretilmiş",
                            ek={"tur": tur, "dbfs": dbfs, "tohum": tohum},
                        )
                    )  # fmt: skip
    return klipler


def _konusma_sec(konusmalar: list[Klip], bolme: str, sayi: int, tuz: str) -> list[Klip]:
    """Önce her cümleden bir okuma, yetmezse ikinci okumalar."""
    adaylar = sirala([k for k in konusmalar if k.bolme == bolme], tuz)
    okuma = Counter()
    sirali = []
    for sira, klip in enumerate(adaylar):
        sirali.append((okuma[klip.kaynak_id], sira, klip))
        okuma[klip.kaynak_id] += 1
    if len(sirali) < sayi:
        raise SentezHatasi(f"{tuz}/{bolme}: {sayi} konuşma klibi gerekli, {len(sirali)} var")
    return [klip for _, _, klip in sorted(sirali, key=lambda o: o[:2])[:sayi]]


def kuyruk(
    veri: Path, konusmalar: list[Klip], gercek: list[Klip], sayilar: dict = SAYILAR
) -> list[Klip]:
    klipler = []
    for bolme, sayi in sayilar.items():
        kisa = [k for k in konusmalar if k.sure_s <= KONUSMA_EN_FAZLA_S]
        secilen = _konusma_sec(kisa, bolme, sayi, "kuyruk")
        havuz = sirala([k for k in gercek if k.bolme == bolme and k.sure_s >= KUYRUK_S], "kuyruk")
        if len(havuz) * KUYRUK_EN_FAZLA_KULLANIM < sayi:
            raise SentezHatasi(f"kuyruk/{bolme}: {sayi} klip için {len(havuz)} kuyruk yetmiyor")
        # Havuz sırayla dolaşılır: aynı kuyruk ancak hepsi bir kez kullanıldıktan sonra döner
        # ve döndüğünde eşi başka bir konuşma klibidir.
        kullanim: dict[str, set[str]] = {}
        sira = 0
        for konusma in secilen:
            for _ in range(len(havuz)):
                aday = havuz[sira % len(havuz)]
                sira += 1
                cumleler = kullanim.setdefault(aday.id, set())
                if len(cumleler) < KUYRUK_EN_FAZLA_KULLANIM and konusma.kaynak_id not in cumleler:
                    cumleler.add(konusma.kaynak_id)
                    break
            else:
                raise SentezHatasi(f"kuyruk/{bolme}: {konusma.id} için uygun kuyruk kalmadı")
            ek_ses = wav_oku(veri / aday.yol)[: KUYRUK_S * HIZ]
            soz = wav_oku(veri / konusma.yol)
            klipler.append(
                _klip(
                    veri, "kuyruk", konusma.id.split("/", 1)[1], bolme,
                    ekle(soz, dbfse_getir(ek_ses, KUYRUK_DBFS)),
                    referans=konusma.referans, kaynak="sentez", kaynak_id=konusma.kaynak_id,
                    lisans=" + ".join(sorted({konusma.lisans, aday.lisans})),
                    ek={
                        "ebeveyn": [konusma.id, aday.id],
                        "konusma_bitis_s": len(soz) / HIZ,
                        "dbfs": KUYRUK_DBFS,
                    },
                )
            )  # fmt: skip
    return klipler


def kisik(veri: Path, konusmalar: list[Klip], sayilar: dict = SAYILAR) -> list[Klip]:
    klipler = []
    for bolme, sayi in sayilar.items():
        for konusma in _konusma_sec(konusmalar, bolme, sayi, "kisik"):
            ad = konusma.id.split("/", 1)[1]
            ses = kisikla(wav_oku(veri / konusma.yol), uretec(f"kisik/{ad}"))
            klipler.append(
                _klip(
                    veri, "kisik", ad, bolme, ses,
                    referans=konusma.referans, kaynak="sentez", kaynak_id=konusma.kaynak_id,
                    lisans=konusma.lisans,
                    ek={"ebeveyn": [konusma.id], "dbfs": KISIK_DBFS, "snr_db": SNR_DB},
                )
            )  # fmt: skip
    return klipler


def uret(veri: Path, sayilar: dict = SAYILAR) -> dict[str, list[Klip]]:
    konusmalar = klipleri_oku(veri / "manifest" / "konusma.jsonl")
    gercek = klipleri_oku(veri / "manifest" / "gercek_ses.jsonl")
    kumeler = {
        "sessizlik": sessizlik(veri),
        "sentetik_gurultu": sentetik_gurultu(veri),
        "kuyruk": kuyruk(veri, konusmalar, gercek, sayilar),
        "kisik": kisik(veri, konusmalar, sayilar),
    }
    hepsi = [k for klipler in kumeler.values() for k in klipler]
    bolmeleri_dogrula(konusmalar + gercek + hepsi)
    for kume, klipler in kumeler.items():
        kumeler[kume] = sorted(klipler, key=lambda k: k.id)
        klipleri_yaz(veri / "manifest" / f"{kume}.jsonl", kumeler[kume])
    return kumeler


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.sentez")
    ayirici.add_argument("--veri", type=Path, default=KOK / "data")
    veri = ayirici.parse_args(argumanlar).veri
    for kume, klipler in uret(veri).items():
        sayilar = Counter(k.bolme for k in klipler)
        ozet = hashlib.sha256((veri / "manifest" / f"{kume}.jsonl").read_bytes()).hexdigest()
        ses = hashlib.sha256()
        for klip in klipler:
            ses.update((veri / klip.yol).read_bytes())
        print(f"{kume}: dev {sayilar['dev']}, test {sayilar['test']}")
        print(f"  liste sha256 {ozet}")
        print(f"  ses sha256   {ses.hexdigest()}")


if __name__ == "__main__":
    main()

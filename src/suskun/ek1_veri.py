"""Ek ölçüm 1'in yeni kayıtlarını seçer, indirir ve listeler: `python -m suskun.ek1_veri`.

FSD50K `eval` (gercek_ses) → `data/ek1` ve `data/ek1_beden`, MediaSpeech TR (konusma) → `data/ek1`.
Kurallar ve sağlama değerleri ek ölçüm 1 tanımındadır; sağlama tutmazsa hiçbir liste yazılmaz.
`--yalniz-secim` ses indirmeden FSD50K seçimini ve sağlamayı gösterir.
"""

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import tarfile
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper.audio import decode_audio

from suskun.sozlesme import (
    EN_UZUN_SURE_S,
    KAYNAK_FSD50K,
    Klip,
    klipleri_oku,
    klipleri_yaz,
)

KOK = Path(__file__).resolve().parents[2]
HIZ = 16000
# Birinci aşamanın `gercek_ses` dosyalarının hepsinde 16 bit en büyük mutlak örnek budur (tepe 0,707).
TEPE_GERCEK_SES = 23167

ZENODO = "https://zenodo.org/records/4060432/files/{}?download=1"
ETIKET_ZIP = {
    "FSD50K.ground_truth.zip": "ca27382c195e37d2269c4c866dd73485",
    "FSD50K.metadata.zip": "b9ea0c829a411c1d42adb9da539ed237",
}
FSD_DEPO = ("Fhrozen/FSD50k", "ccf1acaff12f3f4a4c10052dddafbb6d22152c9b")
FSD_YOL = "clips/eval/{}.wav"

MEDIASPEECH = "https://www.openslr.org/resources/108/TR.tgz"
MEDIASPEECH_BOYUT = 618_578_461
MEDIASPEECH_SHA256 = "c3f8aeebe085553d9fa0baf2fed25613b3d80f07b4d6665e88e0610250fc5b3c"
MEDIASPEECH_CIFT = 2513
MEDIASPEECH_KLIP = 500

S_ETIKET = frozenset(
    """Applause Burping_and_eructation Chatter Cheering Child_speech_and_kid_speaking
    Chuckle_and_chortle Clapping Conversation Crowd Crying_and_sobbing Female_singing
    Female_speech_and_woman_speaking Gasp Giggle Human_group_actions Human_voice Laughter
    Male_singing Male_speech_and_man_speaking Screaming Shout Sigh Singing Speech
    Speech_synthesizer Whispering Yell""".split()  # noqa: SIM905
)
B_ETIKET = frozenset(
    """Breathing Burping_and_eructation Chuckle_and_chortle Cough Crying_and_sobbing Gasp
    Giggle Laughter Sigh Sneeze""".split()  # noqa: SIM905
)
YASAK_KELIME = re.compile(
    r"\b(?:voices?|vocals?|speech|speaking|speak|talk|talking|sing|singing|singer|choir|spoken|"
    r"words?|radio|tv|announcer|dialogue|conversation)\b",
    re.IGNORECASE,
)
EN_COK_YUKLEYICI = 3
KOTA = {"muzik": 300, "gurultu": 300, "beden": 150}
# Tanımdaki sağlama: aday havuzu, ilk üç kimlik, seçilen kimliklerin sha256 başı (süreye bakmadan).
SAGLAMA = {
    "muzik": (316, ["257413", "171486", "131203"], "23fbc22af64d0a31"),
    "gurultu": (2120, ["388470", "161268", "345066"], "771d48a15b78e9fe"),
    "beden": (196, ["132903", "360371", "325459"], "d7699de2f231f9e1"),
}


class VeriHatasi(RuntimeError):
    pass


# --- seçim ---


def sha1(metin: str) -> str:
    return hashlib.sha1(metin.encode()).hexdigest()


def kimlik_ozeti(kimlikler: list[str]) -> str:
    return hashlib.sha256("\n".join(kimlikler).encode()).hexdigest()


def lisans_adi(adres: str) -> str | None:
    """CC0 ve CC BY adresinden "CC0 1.0", "CC BY 3.0"; başka lisansta `None`."""
    if "/zero/" in adres:
        return f"CC0 {adres.split('/zero/')[1].split('/')[0]}"
    if "/licenses/by/" in adres:
        return f"CC BY {adres.split('/licenses/by/')[1].split('/')[0]}"
    return None


def kullanilabilir(bilgi: dict) -> bool:
    metin = " ".join([bilgi["title"], bilgi["description"], *bilgi["tags"]])
    return lisans_adi(bilgi["license"]) is not None and YASAK_KELIME.search(metin) is None


def sinirli_sec(sirali: list[str], yukleyici: dict, kota: int, atlanan: set) -> list[str]:
    """Sırayla, bir yükleyiciden en çok 3 klip; atlanan klip yükleyici hakkından düşmez."""
    secilen, sayim = [], Counter()
    for kimlik in sirali:
        if len(secilen) == kota:
            break
        if kimlik not in atlanan and sayim[yukleyici[kimlik]] < EN_COK_YUKLEYICI:
            sayim[yukleyici[kimlik]] += 1
            secilen.append(kimlik)
    return secilen


def fsd50k_sec(
    etiketler: dict[str, set[str]],
    bilgiler: dict[str, dict],
    eski_kimlikler: set[str],
    eski_yukleyiciler: set[str],
    atlanan: set = frozenset(),
) -> dict[str, tuple[list[str], list[str]]]:
    """Grup → `(sıralı aday havuzu, seçilen)`. Gürültü, bedenden önce seçilir."""
    yukleyici = {k: b["uploader"] for k, b in bilgiler.items()}
    adaylar = sorted(
        (
            k
            for k in etiketler
            if k not in eski_kimlikler
            and yukleyici[k] not in eski_yukleyiciler
            and kullanilabilir(bilgiler[k])
        ),
        key=sha1,
    )
    sonuc = {}
    for grup, muzik_var in (("muzik", True), ("gurultu", False)):
        havuz = [
            k for k in adaylar
            if not etiketler[k] & S_ETIKET and ("Music" in etiketler[k]) == muzik_var
        ]  # fmt: skip
        sonuc[grup] = (havuz, sinirli_sec(havuz, yukleyici, KOTA[grup], atlanan))
    gurultu = set(sonuc["gurultu"][1])
    havuz = [
        k for k in adaylar
        if etiketler[k] & B_ETIKET
        and etiketler[k] & (S_ETIKET - B_ETIKET) <= {"Human_voice"}
        and "Music" not in etiketler[k]
        and k not in gurultu
    ]  # fmt: skip
    sonuc["beden"] = (havuz, sinirli_sec(havuz, yukleyici, KOTA["beden"], atlanan))
    return sonuc


def saglamayi_denetle(secim: dict[str, tuple[list[str], list[str]]]) -> None:
    farklar = []
    for grup, (havuz, secilen) in secim.items():
        beklenen_havuz, beklenen_uc, beklenen_ozet = SAGLAMA[grup]
        ozet = kimlik_ozeti(secilen)
        print(
            f"{grup}: havuz {len(havuz)}, seçilen {len(secilen)}, ilk üç {secilen[:3]}, "
            f"sha256 {ozet[:16]}"
        )
        if (len(havuz), secilen[:3], ozet[:16]) != (beklenen_havuz, beklenen_uc, beklenen_ozet):
            farklar.append(f"{grup}: beklenen {SAGLAMA[grup]}")
        if len(secilen) != KOTA[grup]:
            farklar.append(f"{grup}: {KOTA[grup]} klip dolmadı")
    if farklar:
        raise VeriHatasi("sağlama tutmadı: " + "; ".join(farklar))


def mediaspeech_sirala(adlar: list[str]) -> list[str]:
    return sorted(adlar, key=sha1)


# --- indirme ---


def ozet_dosya(yol: Path, algoritma: str) -> str:
    with open(yol, "rb") as dosya:
        return hashlib.file_digest(dosya, algoritma).hexdigest()


def indir_adres(adres: str, hedef: Path) -> Path:
    if not hedef.exists():
        hedef.parent.mkdir(parents=True, exist_ok=True)
        gecici = hedef.with_name(hedef.name + ".part")
        with urllib.request.urlopen(adres, timeout=120) as yanit, open(gecici, "wb") as dosya:
            shutil.copyfileobj(yanit, dosya, 1 << 20)
        gecici.replace(hedef)
    return hedef


def etiketleri_oku(klasor: Path):
    """`(eval etiketleri, eval ve dev klip bilgileri)`; zip md5'leri denetlenir."""
    for ad, md5 in ETIKET_ZIP.items():
        yol = indir_adres(ZENODO.format(ad), klasor / ad)
        if ozet_dosya(yol, "md5") != md5:
            raise VeriHatasi(f"{yol}: md5 {ozet_dosya(yol, 'md5')}, beklenen {md5}")
    with zipfile.ZipFile(klasor / "FSD50K.ground_truth.zip") as z:
        metin = z.read("FSD50K.ground_truth/eval.csv").decode("utf-8")
    etiketler = {
        s["fname"]: set(s["labels"].split(",")) for s in csv.DictReader(io.StringIO(metin))
    }
    bilgiler = {}
    with zipfile.ZipFile(klasor / "FSD50K.metadata.zip") as z:
        for bolme in ("dev", "eval"):
            bilgiler |= json.loads(z.read(f"FSD50K.metadata/{bolme}_clips_info_FSD50K.json"))
    return etiketler, bilgiler


def eski_kayitlar(veri: Path, bilgiler: dict) -> tuple[set[str], set[str]]:
    """Birinci aşamanın `gercek_ses` kimlikleri ve yükleyicileri (liste salt okunur)."""
    kimlikler = {k.kaynak_id for k in klipleri_oku(veri / "manifest" / "gercek_ses.jsonl")}
    if yok := sorted(kimlikler - bilgiler.keys()):
        raise VeriHatasi(f"eski kliplerin yükleyicisi bilinmiyor: {yok[:5]} ({len(yok)})")
    return kimlikler, {bilgiler[k]["uploader"] for k in kimlikler}


class FsdDepo:
    """Sabit commit'teki sesler; her dosya depodaki boyut ve sha256 ile denetlenir."""

    def __init__(self, klasor: Path):
        from huggingface_hub import HfApi

        self.klasor, self.api, self.bilgi = klasor, HfApi(), {}

    def boyutlar(self, kimlikler: list[str]) -> int:
        yeni = [k for k in kimlikler if k not in self.bilgi]
        for i in range(0, len(yeni), 100):
            yollar = [FSD_YOL.format(k) for k in yeni[i : i + 100]]
            for dosya in self.api.get_paths_info(
                FSD_DEPO[0], yollar, repo_type="dataset", revision=FSD_DEPO[1]
            ):
                self.bilgi[Path(dosya.path).stem] = dosya
        if eksik := [k for k in yeni if k not in self.bilgi]:
            raise VeriHatasi(f"depoda yok: {eksik[:5]} ({len(eksik)})")
        return sum(self.bilgi[k].size for k in kimlikler)

    def indir(self, kimlik: str) -> Path:
        from huggingface_hub import hf_hub_download

        yol = Path(
            hf_hub_download(
                FSD_DEPO[0],
                FSD_YOL.format(kimlik),
                repo_type="dataset",
                revision=FSD_DEPO[1],
                local_dir=self.klasor,
            )
        )
        beklenen = self.bilgi[kimlik]
        if yol.stat().st_size != beklenen.size:
            raise VeriHatasi(f"{yol}: boyut {yol.stat().st_size}, depoda {beklenen.size}")
        if beklenen.lfs and ozet_dosya(yol, "sha256") != beklenen.lfs.sha256:
            raise VeriHatasi(f"{yol}: sha256 depodakiyle aynı değil")
        return yol


def mediaspeech_ac(klasor: Path) -> Path:
    """Arşivi indirip denetler, boş bir klasöre açar (yalnız düz dosyalar, `data` süzgeci)."""
    arsiv = indir_adres(MEDIASPEECH, klasor / "TR.tgz")
    boyut, ozet = arsiv.stat().st_size, ozet_dosya(arsiv, "sha256")
    print(f"TR.tgz: {boyut} bayt, sha256 {ozet}")
    if (boyut, ozet) != (MEDIASPEECH_BOYUT, MEDIASPEECH_SHA256):
        raise VeriHatasi(f"{arsiv}: boyut veya sha256 tanımla aynı değil")
    acik = klasor / "acik"
    if not acik.exists():
        gecici = klasor / "acik.part"
        shutil.rmtree(gecici, ignore_errors=True)
        with tarfile.open(arsiv) as tar:
            tar.extractall(gecici, filter="data")
        gecici.replace(acik)
    return acik


def mediaspeech_ciftleri(acik: Path) -> dict[str, tuple[Path, Path]]:
    """Dosya adı → `(flac, metin)`."""
    metinler = {p.stem: p for p in acik.rglob("*.txt") if not p.name.startswith("._")}
    ciftler = {
        p.stem: (p, metinler[p.stem])
        for p in acik.rglob("*.flac")
        if not p.name.startswith("._") and p.stem in metinler
    }
    if len(ciftler) != MEDIASPEECH_CIFT:
        raise VeriHatasi(f"MediaSpeech çifti {len(ciftler)}, beklenen {MEDIASPEECH_CIFT}")
    return ciftler


# --- klip listeleri ---


def wav_yaz(kaynak: Path, hedef: Path, tepe: int | None = None) -> float:
    """16 kHz tek kanal 16 bit WAV yazar, süreyi döndürür. 30 sn'yi aşarsa yazmaz.

    `tepe` verilirse 16 kHz'e çevrilen ses, yazılan dosyada en büyük mutlak örnek bu olacak
    biçimde ölçeklenir; tamamen sessiz klibe dokunulmaz.
    """
    ses = decode_audio(str(kaynak), sampling_rate=HIZ)
    sure = len(ses) / HIZ
    if sure <= EN_UZUN_SURE_S:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        ornek = ses.astype(np.float64) * 32768
        en_buyuk = np.abs(ornek).max(initial=0)
        if tepe is not None and en_buyuk > 0:
            ornek = ornek * tepe / en_buyuk
        pcm = np.clip(np.round(ornek), -32768, 32767).astype(np.int16)
        sf.write(hedef, pcm, HIZ, subtype="PCM_16", format="WAV")
    return sure


def gercek_ses_klibi(kimlik: str, tur: str, sure: float, bilgi: dict) -> Klip:
    ad = f"{'music' if tur == 'muzik' else 'noise'}_{kimlik}"
    return Klip(
        id=f"gercek_ses/{ad}",
        yol=f"wav/gercek_ses/{ad}.wav",
        kume="gercek_ses",
        bolme="test",
        sure_s=sure,
        referans="",
        kaynak=KAYNAK_FSD50K,
        kaynak_id=kimlik,
        lisans=lisans_adi(bilgi["license"]),
        ek={"tur": tur, "yukleyici": bilgi["uploader"]},
    )


def liste_yaz(yol: Path, klipler: list[Klip]) -> None:
    klipleri_yaz(yol, sorted(klipler, key=lambda k: k.id))
    ad = yol.relative_to(KOK).as_posix()
    print(f"{ad}: {len(klipler)} klip, sha256 {ozet_dosya(yol, 'sha256')}")


def gercek_ses_hazirla(veri: Path, yalniz_secim: bool) -> None:
    etiketler, bilgiler = etiketleri_oku(veri / "ham" / "fsd50k")
    eski = eski_kayitlar(veri, bilgiler)
    secim = fsd50k_sec(etiketler, bilgiler, *eski)
    saglamayi_denetle(secim)

    depo = FsdDepo(veri / "ham" / "fsd50k" / "ses")
    kimlikler = [k for _, secilen in secim.values() for k in secilen]
    print(f"FSD50K indirme: {len(kimlikler)} dosya, {depo.boyutlar(kimlikler) / 1e6:.1f} MB")
    if yalniz_secim:
        return

    hedef = {"muzik": veri / "ek1", "gurultu": veri / "ek1", "beden": veri / "ek1_beden"}
    atlanan, sureler = set(), {}
    while True:
        secim = fsd50k_sec(etiketler, bilgiler, *eski, atlanan=atlanan)
        yeni = [(g, k) for g, (_, s) in secim.items() for k in s if k not in sureler]
        if not yeni:
            break
        depo.boyutlar([k for _, k in yeni])
        with ThreadPoolExecutor(max_workers=6) as havuz:
            for no, yol in enumerate(havuz.map(depo.indir, [k for _, k in yeni]), 1):
                grup, kimlik = yeni[no - 1]
                on_ek = "music" if grup == "muzik" else "noise"
                wav = hedef[grup] / "wav" / "gercek_ses" / f"{on_ek}_{kimlik}.wav"
                sure = wav_yaz(yol, wav, TEPE_GERCEK_SES)
                sureler[kimlik] = sure
                if sure > EN_UZUN_SURE_S:
                    atlanan.add(kimlik)
                    print(f"  atlandı (30 sn üstü): {grup} {kimlik} ({sure:.2f} sn)")
                if no % 100 == 0:
                    print(f"  FSD50K {no}/{len(yeni)}", flush=True)
    print(f"FSD50K atlanan: {len(atlanan)}")

    listeler = {"ek1": [], "ek1_beden": []}
    for grup, (_, secilen) in secim.items():
        tur = "muzik" if grup == "muzik" else "gurultu"
        listeler[hedef[grup].name] += [
            gercek_ses_klibi(k, tur, sureler[k], bilgiler[k]) for k in secilen
        ]
    for ad, klipler in listeler.items():
        liste_yaz(veri / ad / "manifest" / "gercek_ses.jsonl", klipler)


def konusma_hazirla(veri: Path) -> None:
    ciftler = mediaspeech_ciftleri(mediaspeech_ac(veri / "ham" / "mediaspeech"))
    klipler, atlanan = [], []
    for ad in mediaspeech_sirala(list(ciftler)):
        if len(klipler) == MEDIASPEECH_KLIP:
            break
        flac, metin = ciftler[ad]
        sure = wav_yaz(flac, veri / "ek1" / "wav" / "konusma" / f"mediaspeech_{ad}.wav")
        if sure > EN_UZUN_SURE_S:
            atlanan.append(f"{ad} ({sure:.2f} sn)")
            continue
        klipler.append(
            Klip(
                id=f"konusma/mediaspeech_{ad}",
                yol=f"wav/konusma/mediaspeech_{ad}.wav",
                kume="konusma",
                bolme="test",
                sure_s=sure,
                referans=metin.read_text(encoding="utf-8-sig").strip(),
                kaynak="mediaspeech",
                kaynak_id=ad,
                lisans="CC BY 4.0",
                ek={},
            )
        )
    print(f"MediaSpeech: {len(ciftler)} çift, atlanan {len(atlanan)} {atlanan}")
    liste_yaz(veri / "ek1" / "manifest" / "konusma.jsonl", klipler)


def main(argumanlar=None) -> None:
    ayirici = argparse.ArgumentParser(prog="python -m suskun.ek1_veri")
    ayirici.add_argument("--yalniz-secim", action="store_true", help="ses indirme")
    secenekler = ayirici.parse_args(argumanlar)
    veri = KOK / "data"
    gercek_ses_hazirla(veri, secenekler.yalniz_secim)
    if not secenekler.yalniz_secim:
        konusma_hazirla(veri)


if __name__ == "__main__":
    main()

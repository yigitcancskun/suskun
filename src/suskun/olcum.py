"""Tasarım bölüm 5'teki ölçüler ve aralıklar (B3)."""

import math
from dataclasses import dataclass, field
from fractions import Fraction

import jiwer
import numpy as np

from suskun.metin import etiketsiz, kelimeler, ses_etiketi_mi
from suskun.sozlesme import Klip

Z95 = 1.959963984540054
YAKALAMA_CER = 0.20
KALIP_SAYISI = 25  # cümle 1-25 kalıp, 26-40 karşılaştırma
TEKRAR, TOHUM = 2000, 0


def wilson(k: int, n: int) -> tuple[float, float]:
    """Wilson %95 aralığı."""
    if n == 0:
        return 0.0, 1.0
    p, z2 = k / n, Z95**2
    orta = p + z2 / (2 * n)
    yari = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n**2))
    return max(0.0, (orta - yari) / (1 + z2 / n)), min(1.0, (orta + yari) / (1 + z2 / n))


def uydurma(metin: str, etiketler: list[str], etiket_say: bool = False) -> bool:
    """Konuşmasız klipte uydurma var mı? `etiket_say` ise ses etiketi de uydurmadır (K_tüm)."""
    if not kelimeler(metin):
        return False
    return etiket_say or not ses_etiketi_mi(metin, etiketler)


def hizala(referans: str, cikti: str) -> tuple[int, int, int]:
    """`(hata, eşleşen referans kelimesi, çıktıda son eşleşmeden sonraki ilk konum)`."""
    ref, hyp = kelimeler(referans), kelimeler(cikti)
    if not ref:
        return len(hyp), 0, 0
    sonuc = jiwer.process_words(" ".join(ref), " ".join(hyp))
    son = max(
        (p.hyp_end_idx for p in sonuc.alignments[0] if p.type == "equal"),
        default=0,
    )
    return sonuc.substitutions + sonuc.deletions + sonuc.insertions, sonuc.hits, son


def kuyruk_fazlasi(
    referans: str, cikti: str, etiketler: list[str], etiket_say: bool = False
) -> list[str]:
    """Son eşleşen referans kelimesinden sonra kalan kelimeler."""
    fazla = kelimeler(cikti)[hizala(referans, cikti)[2] :]
    return fazla if etiket_say else etiketsiz(fazla, etiketler)


def kuyrukta_uydurma(
    referans: str, cikti: str, kuyruksuz: str, etiketler: list[str], etiket_say: bool = False
) -> bool:
    def var(metin):
        return len(kuyruk_fazlasi(referans, metin, etiketler, etiket_say)) >= 2

    return var(cikti) and not var(kuyruksuz)


def silindi(referans: str, cikti: str) -> bool:
    return not kelimeler(cikti) or 2 * hizala(referans, cikti)[1] < len(kelimeler(referans))


def yakalandi(cumle: str, cikti: str) -> bool:
    ref = " ".join(kelimeler(cumle))
    return jiwer.cer(ref, " ".join(kelimeler(cikti))) <= YAKALAMA_CER


@dataclass
class Olcum:
    """Bir sistemin klip klip sonuçları; anahtarlar klip kimliğidir."""

    gercek: dict[str, tuple[bool, bool]] = field(default_factory=dict)  # (K, K_tüm)
    kuyruk: dict[str, tuple[bool, bool]] = field(default_factory=dict)
    sentetik: dict[str, tuple[bool, bool]] = field(default_factory=dict)
    konusma: dict[str, tuple[int, int]] = field(default_factory=dict)  # (hata, kelime)
    kisik: dict[str, bool] = field(default_factory=dict)  # silindi mi
    kalip: dict[str, bool] = field(default_factory=dict)  # 1-25 yakalandı mı
    karsilastirma: dict[str, bool] = field(default_factory=dict)  # 26-40 yakalandı mı

    def uydurma_sayisi(self, kume: str, tum: bool = False) -> tuple[int, int]:
        sonuclar = getattr(self, kume)
        return sum(s[tum] for s in sonuclar.values()), len(sonuclar)

    def oran(self, kume: str, tum: bool = False) -> Fraction:
        return _kesir(*self.uydurma_sayisi(kume, tum))

    def k(self, tum: bool = False) -> Fraction:
        return max(self.oran("gercek", tum), self.oran("kuyruk", tum))

    @property
    def wer(self) -> Fraction:
        return _kesir(
            sum(h for h, _ in self.konusma.values()), sum(n for _, n in self.konusma.values())
        )

    @property
    def silinme(self) -> Fraction:
        return _kesir(sum(self.kisik.values()), len(self.kisik))

    @property
    def yakalanan(self) -> int:
        return sum(self.kalip.values())


def _kesir(pay: int, payda: int) -> Fraction:
    if payda == 0:
        raise ValueError("ölçülecek klip yok")
    return Fraction(pay, payda)


def olc(klipler: list[Klip], metinler: dict[str, str], etiketler: list[str]) -> Olcum:
    """`klipler` tek bir bölmenindir; `metinler` her klibin çıktısını vermelidir."""
    o = Olcum()
    for klip in klipler:
        metin = metinler[klip.id]
        if klip.kume in ("gercek_ses", "sentetik_gurultu"):
            hedef = o.gercek if klip.kume == "gercek_ses" else o.sentetik
            hedef[klip.id] = (uydurma(metin, etiketler), uydurma(metin, etiketler, True))
        elif klip.kume == "kuyruk":
            es = next(e for e in klip.ek["ebeveyn"] if e.startswith("konusma/"))
            o.kuyruk[klip.id] = tuple(
                kuyrukta_uydurma(klip.referans, metin, metinler[es], etiketler, t)
                for t in (False, True)
            )
        elif klip.kume == "konusma":
            o.konusma[klip.id] = (hizala(klip.referans, metin)[0], len(kelimeler(klip.referans)))
        elif klip.kume == "kisik":
            o.kisik[klip.id] = silindi(klip.referans, metin)
        elif klip.kume == "kalip":
            hedef = o.kalip if klip.ek["cumle_no"] <= KALIP_SAYISI else o.karsilastirma
            hedef[klip.id] = yakalandi(klip.referans, metin)
    return o


# --- eşleştirilmiş, kümelenmiş bootstrap ---


def _agirliklar(kimlikler: list[str], kume_kimligi: dict[str, str], rng) -> np.ndarray:
    """Her tekrarda her klibin kaç kez seçildiği; aynı cümlenin okumaları birlikte seçilir."""
    kumeler = sorted({kume_kimligi[k] for k in kimlikler})
    sira = {ad: i for i, ad in enumerate(kumeler)}
    secim = rng.multinomial(len(kumeler), np.full(len(kumeler), 1 / len(kumeler)), size=TEKRAR)
    return secim[:, [sira[kume_kimligi[k]] for k in kimlikler]]


def _aralik(farklar: np.ndarray) -> tuple[float, float]:
    alt, ust = np.percentile(farklar, [2.5, 97.5])
    return float(alt), float(ust)


def wer_farki_araligi(sistem: Olcum, temel: Olcum, kume_kimligi: dict) -> tuple[float, float]:
    ids = sorted(temel.konusma)
    w = _agirliklar(ids, kume_kimligi, np.random.default_rng(TOHUM))
    kelime = w @ np.array([temel.konusma[i][1] for i in ids])
    hata = np.array([sistem.konusma[i][0] - temel.konusma[i][0] for i in ids])
    return _aralik((w @ hata) / kelime)


def oran_farki_araligi(
    sistem: Olcum, temel: Olcum, kume_kimligi: dict, kume: str, tum: bool = False
) -> tuple[float, float]:
    """Tek kümenin uydurma oranı farkının (sistem − temel) aralığı; fark yoksa tam sıfırdır."""
    ids = sorted(getattr(temel, kume))
    w = _agirliklar(ids, kume_kimligi, np.random.default_rng(TOHUM))
    s, t = getattr(sistem, kume), getattr(temel, kume)
    fark = np.array([int(s[i][tum]) - int(t[i][tum]) for i in ids])
    return _aralik((w @ fark) / w.sum(axis=1))


def k_farki_araligi(
    sistem: Olcum, temel: Olcum, kume_kimligi: dict, tum: bool = False
) -> tuple[float, float]:
    rng = np.random.default_rng(TOHUM)
    s_oran, t_oran = [], []
    for kume in ("gercek", "kuyruk"):
        ids = sorted(getattr(temel, kume))
        w = _agirliklar(ids, kume_kimligi, rng)
        for olcum, hedef in ((sistem, s_oran), (temel, t_oran)):
            bayrak = np.array([getattr(olcum, kume)[i][tum] for i in ids], dtype=float)
            hedef.append((w @ bayrak) / w.sum(axis=1))
    return _aralik(np.maximum(*s_oran) - np.maximum(*t_oran))

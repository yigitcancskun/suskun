# Koşu sözleşmesi: koşu adları, `kosu.json`, `secim.toml`

Tasarım bölüm 6'nın adlarını tanımlamadığı kısım. Koşucu (Parça A) bunları yazar ve okur,
Parça B bunlara göre okur ve `configs/secim.toml` üretir. Kayıt türleri: `src/suskun/sozlesme.py`.

## Koşu adları

Klasör: `runs/asama1/<bolme>/<sistem>/` içinde `cikti.jsonl` ve `kosu.json`.
`cikti.jsonl` içindeki `sistem` alanı klasör adıyla aynıdır.

| Ad | Tanım |
|---|---|
| `ham` | `suppress_blank=True`, zaman damgası açık |
| `ham_damgasiz` | `suppress_blank=True`, zaman damgası kapalı |
| `ham_serbest_damgali` | `suppress_blank=False`, zaman damgası açık |
| `ham_serbest_damgasiz` | `suppress_blank=False`, zaman damgası kapalı |
| `ham_serbest` | yukarıdaki iki serbest ayardan `secim.toml`'un seçtiği |
| `yerlesik` | `temel` + `no_speech_threshold=0.6`, `log_prob_threshold=-1.0` |
| `silero` | `temel` + Silero, eşik 0,5, en az konuşma 0 ms (`silero_e50_k0` aynı klasöre yazar) |
| `silero_e<eşik×100>_k<ms>` | Silero ızgarası, ör. `silero_e70_k250` |
| `ten_e<eşik×100>_k<ms>` | TEN ızgarası; `ten_e50_k0` de ızgara adıdır |
| `silero_ayarli`, `ten_ayarli` | `temel` + `secim.toml`'daki ayar |
| `mubit` | Mubit modeli, `suppress_blank=False`, zaman damgası kapalı |

`dev`'de dört ham ayar: `ham`, `ham_damgasiz`, `ham_serbest_damgali`, `ham_serbest_damgasiz`.
`kelime` ve `silero_kelime` koşucuda yoktur: GPU gerektirmeyen son işlemdir, Parça B üretir
(`temel` ve `silero_ayarli` çıktılarından; `kelime` için `temel`in klasörü `ham` ya da
`secim.toml` ile belli olan serbest klasördür).

Koşu: `uv run python -m suskun.kosucu --bolme dev --sistem ham [başka adlar...]`

## `configs/secim.toml` (B yazar, koşucu okur)

```toml
temel = "ham"                      # "ham" veya "ham_serbest"
ham_serbest_zaman_damgasi = false  # ham_serbest koşulacaksa veya temel oysa gerekli

[silero_ayarli]                    # ızgaradan sonra
esik = 0.7
en_az_konusma_ms = 250

[ten_ayarli]
esik = 0.5
en_az_konusma_ms = 0
```

Koşucu yalnız bu alanları okur; başka alan eklenebilir. `ham`, `ham_damgasiz`,
`ham_serbest_dam*` ve `mubit` için dosya gerekmez.

## `kosu.json`

| Anahtar | İçerik |
|---|---|
| `sema` | `1` |
| `sistem`, `bolme` | koşu adı, `dev` / `test` |
| `model` | `{"ad": "turbo"\|"mubit", "depo", "commit"}` |
| `cozumleme` | `transcribe`'a verilen bütün ayarlar; kullanılmayan eşik `null` |
| `vad` | `null` veya `{"tur", "esik", "en_az_konusma_ms", "en_az_sessizlik_ms", "kenar_payi_ms"}` |
| `paketler` | paket adı → sürüm |
| `gpu` | `{"ad", "surucu"}` |
| `klip_listeleri` | manifest dosya adı → sha256 (koşulan bölmenin değil, dosyanın tamamı) |
| `klip_sayisi` | bu bölmedeki klip sayısı |
| `hatali_klip_sayisi` | `hata` alanı dolu klip sayısı; koşu bitmediyse `null` |
| `gpu_bellek_mib` | `{"tepe_toplam", "tepe_pay"}`; `tepe_pay` = tepe − oturum öncesi, oturumların en büyüğü |
| `git_commit` | ilk oturumun commit'i |
| `baslangic`, `bitis` | ISO 8601; `bitis` `null` ise koşu yarım |
| `oturumlar` | `[{"baslangic", "bitis", "git_commit", "git_kirli", "islenen", "gpu_once_mib", "gpu_tepe_mib"}]` |

**B için "klip listeleri aynı mı":** karşılaştırılan koşuların `klip_listeleri` nesneleri eşit,
`bitis` dolu, `hatali_klip_sayisi` sıfır ve `cikti.jsonl` kimlik kümeleri aynı olmalı.

**Bellek sayısı** kartın toplam kullanımındandır (Windows süreç başına bildirmiyor); başka bir
program aynı anda kartı kullanırsa şişer.

## Devam kuralı

- Aynı komut kaldığı yerden sürer. Yarım son satır ve `hata` dolu klipler yeniden koşulur.
- `sistem`, `bolme`, `model`, `cozumleme`, `vad`, `paketler` veya daha önce görülen bir klip
  listesinin sha256'sı değiştiyse koşucu klasöre yazmayı reddeder.
- **Yeni** bir klip listesi eklenmesi (ör. B1'in `kuyruk`u, A5'in `kalip`ı) ret sebebi değildir;
  yalnız yeni klipler koşulur. Liste dosyaları `data/manifest/*.jsonl` içinden okunur.
- Başlarken GPU'da 2500 MiB'den fazlası doluysa koşucu 60 sn aralıklarla bekler
  (`--en-fazla-dolu`).

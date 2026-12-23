# Koşucu notları

Koşu adları, `kosu.json` anahtarları ve `configs/secim.toml` alanları **tasarım bölüm 6**'dadır;
`kosu.json` doğrulaması `src/suskun/sozlesme.py` içindedir (`kosu_oku`, `kosu_yaz`). Bu dosya
yalnız koşucunun tasarımda yazmayan seçimlerini ve davranışını anlatır.

```sh
uv run python -m suskun.kosucu --bolme dev --sistem ham ham_zd0 ham_serbest_zd1 ham_serbest_zd0
uv run python -m suskun.kosucu --bolme dev --sistem mubit_zd1 mubit_zd0
uv run python -m suskun.kosucu --bolme hiz --sistem ham
uv run python -m suskun.kosucu --bolme test --sistem silero_mubit --veri data/ek1 --cikti runs/ek1/yeni
```

| Alan | Koşucunun yazdığı |
|---|---|
| `model.ad` | Kaynak depo adı (`configs/sistemler.toml`); Mubit'te `model.yerel_yol` = `models/mubit-ct2` |
| `vad.surum` | `configs/sistemler.toml` `[vad_surumu]` |
| `vad.bitis_esigi` | `max(esik - 0.15, 0.01)` |
| `manifestler[].yol` | `--veri` (varsayılan `data/`) klasörüne göre (`manifest/konusma.jsonl`); bölmede klibi olmayan liste de `klip_sayisi: 0` ile yazılır |
| `bellek` | Devam eden koşuda `once_mib` ilk oturumdan, `tepe_mib` bütün oturumların en büyüğü |
| `gpu.once_yuk`, `bellek.once_mib` | Model yüklenmeden önceki 5 saniye (ortalama yük, en yüksek kullanım) |

- `hiz` koşusu her süreçte tek sistemle çalışır, kart meşgulse beklemeden reddeder.
- `dev` ve `test` koşuları, kartta `--en-fazla-dolu` (2500 MiB) üstü doluysa 60 sn arayla bekler.
- Yarım son satır ve `hata` dolu klipler `dev` ve `test` koşusunda devam ederken yeniden koşulur,
  `hiz` koşusu ise baştan başlar. `test` koşusu yalnızca başladığı git commit'iyle sürer.
- **Yeni bir klip listesi eklenince** (B1, A5) eski koşu klasörü sürdürülemez: tasarım
  `manifestler`in aynı kalmasını istiyor. Eski klasör taşınıp baştan koşulur.
- `kelime` ve `silero_kelime` koşucuda yoktur (Parça B son işlemi).
- `silero_mubit` (ek ölçüm): VAD `silero_ayarli`, model ve çözümleme `mubit` ile aynıdır; `secim.toml`'dan okunur.
- `--veri` varsayılan dışıysa veya sistem `silero_mubit` ise `--cikti` `runs/asama1` altında olamaz.

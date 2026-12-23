# Suskun

Whisper, kimse konuşmazken cümle uyduruyor. Tasarım: [docs/tasarim.md](docs/tasarim.md).

## Gereksinimler

- [uv](https://docs.astral.sh/uv/) önceden kurulu olmalı (Python'u uv indirir).
- GPU için NVIDIA ekran kartı sürücüsü kurulu olmalı.
- İndirme boyutu: iki NVIDIA paketi (cuBLAS ve cuDNN) yaklaşık 1,25 GB, Turbo modeli 1,62 GB.

## Kurulum (Git Bash)

Python, uv önbelleği ve modeller proje klasöründe kalsın diye:

```sh
export UV_CACHE_DIR="$PWD/.uv/cache" UV_PYTHON_INSTALL_DIR="$PWD/.uv/python" HF_HOME="$PWD/models/hf"
uv python install 3.12 --no-bin --no-registry
uv sync
uv run pytest
```

GPU denemesi (model ve FLEURS `validation` dosyasını ilk çalıştırmada indirir):

```sh
uv run python scripts/gpu_deneme.py
```

## Veri, koşu ve ek sistemler

```sh
uv run python -m suskun.veri                                  # gercek_ses ve konusma listeleri
uv run python -m suskun.kosucu --bolme dev --sistem ham       # ayrıntı: docs/kosu-sozlesmesi.md
```

TEN VAD (yalnız ölçüm için; lisansı ürün kullanımını kısıtlar):

```sh
git clone https://github.com/TEN-framework/ten-vad models/ten-vad
git -C models/ten-vad checkout d3bf5b1719f89e81c91d42c9bdc6b23fa5cf6a76
```

Mubit modelini CTranslate2 biçimine çevirme ve karşılaştırma:

```sh
uv sync --group donustur
uv run python scripts/mubit_cevir.py
```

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

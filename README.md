# Suskun

Whisper, kimse konuşmazken de cümle yazar: "Altyazı M.K.", "İzlediğiniz için teşekkür ederim". Suskun, Türkçe kayıtlarda bunu büyük ölçüde önleyen bir kurulumdur.

Yeni bir model değildir. Kayıtta konuşma olup olmadığına bakan Silero ile uydurmayı azaltmak için eğitilmiş Mubit modelini birlikte çalıştırır. Silero konuşma bulamazsa model hiç çalışmaz.

## Sonuç

| | Konuşma yokken metin yazdığı kayıt (600 müzik ve gürültü kaydı) | Kelime hatası (500 konuşma kaydı) |
|---|---:|---:|
| Düz Whisper | 583 (%97,2) | %14,3 |
| Silero + düz Whisper | 17 (%2,8) | %14,1 |
| Mubit (Silero olmadan) | 16 (%2,7) | %14,5 |
| **Suskun (Silero + Mubit)** | **1 (%0,2)** | **%14,3** |

Suskun için %95 aralık %0,0–%0,9. Yalnızca "MÜZİK" gibi ses adı yazılan kayıtlar sayılmadı; sayılırsa Suskun 2, düz Whisper 600. Kelime hatası olduğundan yüksek görünür, çünkü referans metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümle ortasında kesilir; yalnızca satırlar arasındaki farka bakılmalıdır.

Ölçümün ayrıntısı: [reports/ek1.md](reports/ek1.md).

## Kullanım

Gerekenler:

- Windows, Git Bash ve NVIDIA ekran kartı (sürücüsü kurulu).
- [uv](https://docs.astral.sh/uv/) önceden kurulu olmalı (Python'u uv indirir).
- Yaklaşık 3,3 GB indirme ve 6,5 GB disk. Bunun içinde Mubit modelinin indirilen ve çevrilen iki kopyası var (her biri yaklaşık 1,6 GB).

Yalnızca bir bilgisayarda denendi (Windows 11, RTX 5060 Ti).

Proje klasöründe, Git Bash ile. İlk satır Python'un, uv önbelleğinin ve modellerin proje klasöründe kalmasını sağlar:

```sh
export UV_CACHE_DIR="$PWD/.uv/cache" UV_PYTHON_INSTALL_DIR="$PWD/.uv/python" HF_HOME="$PWD/models/hf"
uv python install 3.12 --no-bin --no-registry
uv sync
```

Mubit modeli bir kez indirilip CTranslate2 biçimine çevrilir. Ölçüm verisi varsa betik çeviriyi karşılaştırır, yoksa bu adımı atlar:

```sh
uv sync --group donustur
uv run python scripts/mubit_cevir.py
```

Bir ses kaydını yazıya dökmek için:

```sh
uv run python -m suskun.yaz kayit.mp3
```

Çıktıyı dosyaya yazacaksanız Git Bash kullanın; Windows PowerShell'de Türkçe harfler bozulabilir.

Örnek çıktı (bir konuşma kaydından):

```text
Eğer bu videoyu beğendiyseniz beğen tuşuna basmayı ve yorum yapmayı unutmayın. Daha fazla video izlemek için kanalımıza abone olabilir. İlk izleyen olmak isterseniz bildirimleri açabilir.
```

Konuşma bulunamazsa metin yazılmaz, yalnızca "Konuşma bulunamadı, metin yazılmadı." uyarısı verilir.

## Sınırlar

- 30 saniyeden uzun kayıtlar ve fısıltı ölçülmedi.
- Öksürük, nefes, gülme gibi sesler içeren 150 kaydın 23'ünde Suskun yine bir şey yazdı (düz Whisper 149'unda). Çoğu "Ha ha ha" gibi ses yazımı, ama biri uydurma bir cümle: bir iç çekiş kaydına "Allah'a emanet olun." yazdı.
- Konuşmayı daha doğru yazmaz. Silero + düz Whisper'a göre kelime hatası farkı +0,24 puan, %95 aralık −0,29 ile +0,90 arasında; biraz daha kötü olması dışlanmış değil.
- Ortalama, tek tek kayıtlardaki kaybı gizler: 500 konuşma kaydının 4'ünde Suskun kelimelerin yarısından azını doğru yazdı (düz Whisper'da da 4).
- İnsanların gerçekten "abone olmayı unutmayın" dediği kayıtlarda ölçülmedi. Yalnızca yapay seslerle bir ön deneme var ([reports/ek1.md](reports/ek1.md)).
- Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Test sesleriyle örtüşüyorsa sonuç olduğundan iyi görünür.
- Müzik ve gürültü kayıtlarının ses düzeyi eşitlendi. Klipler dinlenmedi; konuşma içermedikleri etiketlerine dayanır. Komut kaydınızın ses düzeyini değiştirmez; eşitlenmemiş kayıtlarda oran farklı olabilir.

## Ölçümü yeniden üretmek

Aşağıdakiler birinci aşamanın veri ve koşu komutlarıdır; tasarımı [docs/tasarim.md](docs/tasarim.md), yukarıdaki tablonun tanımı [docs/ek1.md](docs/ek1.md) dosyasındadır. Turbo modeli (1,62 GB) yalnızca ölçüm için gerekir. Önce Kullanım bölümündeki kurulum yapılır.

Testler:

```sh
uv run pytest
```

GPU denemesi (model ve FLEURS `validation` dosyasını ilk çalıştırmada indirir):

```sh
uv run python scripts/gpu_deneme.py
```

Veri ve koşu:

```sh
uv run python -m suskun.veri                                  # gercek_ses ve konusma listeleri
uv run python -m suskun.kosucu --bolme dev --sistem ham       # ayrıntı: docs/kosu-sozlesmesi.md
```

TEN VAD (yalnız ölçüm için; lisansı ürün kullanımını kısıtlar):

```sh
git clone https://github.com/TEN-framework/ten-vad models/ten-vad
git -C models/ten-vad checkout d3bf5b1719f89e81c91d42c9bdc6b23fa5cf6a76
```

Demo sayfası `uv run python -m suskun.demo` ile üretilir. Sayfa ve sesler depoda değildir; üretmek için ölçüm verisi gerekir.

## Lisanslar ve kaynaklar

- Mubit modeli Apache 2.0. Whisper Large V3 Turbo, Silero VAD, faster-whisper ve CTranslate2 MIT. NVIDIA paketleri NVIDIA'nın kendi lisansıyla gelir.
- Ölçüm verisi: [MediaSpeech](https://www.openslr.org/108/) (Kolobov ve diğerleri, 2021) ve FLEURS (Alexis Conneau ve diğerleri, 2022), ikisi de [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Yukarıdaki örnek çıktı bir MediaSpeech kaydındandır. FSD50K'da her klibin kendi lisansı vardır.
- Yapay sesler OmniVoice ile üretildi. Ağırlıklarının lisansı (CC BY-NC) ticari kullanıma kapalı olduğu için sesler yalnızca ölçümde kullanıldı ve paylaşılmıyor. TEN VAD da yalnız ölçümde kullanıldı.
- Projenin lisansı henüz seçilmedi.

## In English

Whisper writes sentences even when nobody is speaking. Suskun is not a new model: it runs the off-the-shelf Silero voice activity detector together with Mubit, a Whisper model trained to hallucinate less. On 600 music and noise recordings, plain Whisper wrote text in 583, Suskun in 1, not counting outputs that only name a sound, such as "MÜZİK" (600 and 2 if counted). It has been measured only on short clips, and only for Turkish.

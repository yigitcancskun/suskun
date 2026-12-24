![Seksenler dizisinden bir kare: gözleri kapalı, ağzı açık sakallı bir adam ve "#SusmuşKonuştuÇünkü" etiketi](docs/kapak.png)

# Suskun

<p align="left">
  <a href="https://github.com/yigitcancskun/suskun"><img src="https://img.shields.io/badge/GitHub-yigitcancskun%2Fsuskun-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Whisper-412991?style=flat-square" alt="Whisper" />
  <img src="https://img.shields.io/badge/Silero%20VAD-4B5563?style=flat-square" alt="Silero VAD" />
  <a href="LICENSE"><img src="https://img.shields.io/github/license/yigitcancskun/suskun?style=flat-square" alt="License" /></a>
</p>

<p align="center"><img src="assets/readme/ana.gif" width="840" alt="Gece yarısı bir kayıt stüdyosunun kesiti. Soldaki odada mikrofon açık ama sandalye boş. Aynı gürültü dalgası iki yoldan gidiyor: üst katta düz Whisper &quot;İzlediğiniz için teşekkür ederim.&quot; yazıyor, alt katta Silero ve Mubit'ten oluşan Suskun'un kâğıdı boş kalıyor."></p>

Bu sayfada tek bir gürültü kaydını izliyoruz (`noise_180694`); etiketine göre içinde konuşma yok. Düz Whisper bu kayda "İzlediğiniz için teşekkür ederim." yazdı, Suskun hiçbir şey yazmadı; çizimler temsilîdir, iki çıktı ise ölçümde alınanlardır.

Whisper, kimse konuşmazken de cümle yazar. Örneğin bir gürültü kaydına "Altyazı M.K." ya da "İzlediğiniz için teşekkür ederim" yazabilir; bu cümleleri kimse söylememiştir.

## Bir kaydın yolu

### 1. Konuşma var mı?

<p align="center"><img src="assets/readme/silero.gif" width="840" alt="Kapıcı Silero, yürüyen banttan gelen müzik ve gürültü kasetlerini kulaklığıyla dinliyor. Konuşma bulamadığı dört kaset kenardaki kasaya düşüyor, kapı kapalı, arkadaki model karanlıkta kalıyor. Beşinci kasette kapı açılıyor ve odanın ışığı yanıyor."></p>

Kayıt önce Silero'ya uğrar; Silero konuşma bulamazsa yazıya dökme modeli hiç çalışmaz. Bizim gürültü kaydımız ise bu kapıdan geçen az sayıdaki kayıttan biridir: Silero onun bir bölümünü konuşma sandı.

### 2. Geçen sesi Mubit yazar

<p align="center"><img src="assets/readme/mubit.gif" width="840" alt="Silero'nun geçirdiği aynı gürültü kaydını iki daktilocu dinliyor. Soldaki düz Whisper &quot;İzlediğiniz için teşekkür ederim.&quot; yazıyor. Sağdaki Mubit hiçbir şey yazmıyor, çayını içiyor."></p>

Silero'nun geçirdiği parçayı, uydurmayı azaltmak için eğitilmiş hazır bir Whisper modeli olan Mubit dinler. Aynı parçaya düz Whisper bir teşekkür cümlesi yazdı; Mubit boş bıraktı.

### 3. Biri gerçekten konuşunca

<p align="center"><img src="assets/readme/konusma.gif" width="840" alt="Gün ağarırken biri mikrofona konuşuyor. Silero kapıyı açıyor ve Mubit yazıyor: &quot;Eğer bu videoyu beğendiyseniz beğen tuşuna basmayı ve yorum yapmayı unutmayın. Daha fazla video izlemek için kanalımıza abone olabilir. İlk izleyen olmak isterseniz bildirimleri açabilir.&quot;"></p>

Ölçtüğümüz 500 konuşma kaydının hepsinde metin yazıldı. Buradaki cümleler başka bir kayıttan, gerçek bir konuşmadan alınan çıktıdır.

### 4. Her zaman susmaz

<p align="center"><img src="assets/readme/ic-cekis.gif" width="840" alt="Sabah biri mikrofonun önünde iç çekiyor. Ses Silero'nun kapısından geçiyor ve Suskun &quot;Allah'a emanet olun.&quot; yazıyor. Altta &quot;Bunu kimse söylemedi.&quot; yazısı beliriyor."></p>

Öksürük, nefes, gülme gibi seslerde Suskun hâlâ yanılabiliyor. Bir iç çekiş kaydına, kimsenin söylemediği "Allah'a emanet olun." cümlesini yazdı.

## Ne yapmak istedik, ne bulduk

Whisper'a susmayı eğitimle öğretmek için başladık. Eğitmeden önce hazır çözümleri ölçtük.

Silero, kayıtta konuşma olup olmadığına bakar. Mubit, uydurmayı azaltmak için eğitilmiş bir Whisper modelidir. İkisi birlikte çalışınca, 600 müzik ve gürültü kaydında metin yazılan kayıt sayısı düz Whisper'daki (Large V3 Turbo) 583'ten 1'e indi; yalnızca "MÜZİK" gibi ses adı yazılanlar sayılmadı. Silero konuşma bulamazsa model hiç çalışmaz. Suskun bu birleşimin adıdır; Türkçe kayıtlar için bir kurulumdur, yeni bir model değildir.

Bu 600 kayıtta geriye, bu büyüklükte bir testle ölçülebilecek bir iyileşme kalmadı. Bu yüzden model eğitmedik ve projeyi burada bitirdik. Eğitim denenmedi; bu sonuç eğitimin ne kazandıracağını göstermez. Suskun, öksürük ve gülme gibi seslerde ise hâlâ metin yazıyor ([Sınırlar](#sınırlar)).

## Sonuç

<p align="center"><img src="assets/readme/pencereler.gif" width="840" alt="Gece şehrinde her birinde 600 pencere olan üç kule. Her pencere konuşma içermeyen bir kayıt, yanan ışık yazılan metin demek; yalnızca ses adı yazılan kayıtlar karanlık sayıldı. Düz Whisper kulesinde 583, Silero ve düz Whisper kulesinde 17, Suskun kulesinde 1 pencere yanıyor."></p>

| | Konuşma yokken metin yazdığı kayıt (600 müzik ve gürültü kaydı) | Kelime hatası (500 konuşma kaydı) |
|---|---:|---:|
| Düz Whisper | 583 (%97,2) | %14,3 |
| Silero + düz Whisper | 17 (%2,8) | %14,1 |
| Mubit (Silero olmadan) | 16 (%2,7) | %14,5 |
| **Suskun (Silero + Mubit)** | **1 (%0,2)** | **%14,3** |

Suskun için %95 aralık %0,0–%0,9. Yalnızca "MÜZİK" gibi ses adı yazılan kayıtlar sayılmadı; sayılırsa Suskun 2, düz Whisper 600. Kelime hatası olduğundan yüksek görünür, çünkü referans metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümle ortasında kesilir; yalnızca satırlar arasındaki farka bakılmalıdır.

Ölçümün ayrıntısı: [reports/ek1.md](reports/ek1.md).

## Yolda öğrenilenler

Aşağıdaki sayılar ilk ölçümdendir ([reports/asama1.md](reports/asama1.md)).

- Konuşma olmayan 948 kayıtta düz Whisper 911'inde (%96,1), ayarlanmış Silero ile düz Whisper 33'ünde (%3,5), Mubit 42'sinde (%4,4) metin yazdı. Ses adı yazılan kayıtlar burada da sayılmadı.
- Whisper'ın kendi sessizlik eşiklerini hazır değerleriyle açmak sonucu değiştirmedi: yine %96,1. Ölçtüğümüz model (Large V3 Turbo) konuşma olmama olasılığını hep sıfıra yakın verdiği için eşik hiç aşılmadı. Bu sonuç başka Whisper modellerine genellenemez.
- Silero'nun ayarı önemli: Silero ile düz Whisper, hazır ayarla kayıtların %13,7'sinde, ayarlanmış haliyle %3,5'inde metin yazdı.
- Bilinen kalıpları metinden silen kelime filtresi, düz Whisper'ın metin yazdığı kayıtları %2,6'ya indirdi, ama biri o cümleyi gerçekten söylediğinde de sildi: 150 kalıp kaydının 149'unda kalıp kayboldu. Bu kalıp kayıtları gerçek insan sesi değil, yapay sestir.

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
- Bu depodaki kod [MIT lisansıyla](LICENSE) sunulur. Modeller, ölçüm verisi ve diğer araçlar kendi lisanslarını taşır.

## In English

Whisper writes sentences even when nobody is speaking. Suskun is not a new model: it runs the off-the-shelf Silero voice activity detector together with Mubit, a Whisper model trained to hallucinate less. On 600 music and noise recordings, plain Whisper wrote text in 583, Suskun in 1, not counting outputs that only name a sound, such as "MÜZİK" (600 and 2 if counted). It has been measured only on short clips, and only for Turkish. We set out to train Whisper to stay silent but measured off-the-shelf solutions first; on these 600 recordings the remaining error was too small for this test to measure an improvement, so no model was trained and the project is finished.

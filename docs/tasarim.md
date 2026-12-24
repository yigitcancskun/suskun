# Suskun: tasarım belgesi (sürüm 13, 24 Aralık 2026)

Bu belge neyin, neden ve nasıl ölçüleceğini anlatır; kod içermez. Kararlar ve sınırlar, ölçüm koşulmadan önce burada sabitlenir.

Birinci aşamanın `test` koşularından önceki son sürüm 9'dur. Sonuçlar görüldükten sonra değişen her şey [bölüm 11](#11-sonradan-düzeltilenler)'de yazılıdır; karar kuralı ve sınırlar değişmedi.

## 1. Ne yapıyoruz, ne zaman dururuz

Whisper, kimse konuşmazken "Altyazı M.K." gibi cümleler uyduruyor. Suskun ona susmayı öğretecek, ama biri bu cümleyi gerçekten söylediğinde yazmaya devam edecek.

| Aşama | İş | Çıktı |
|---|---|---|
| 1. Ölçüm | Eğitim yok. Hazır çözümleri aynı Türkçe kayıtlarda karşılaştırırız. | Rapor ve karar kodu |
| 2. Eğitim | Yalnızca 1. aşamanın kararı `DEVAM` ise başlar. | Eğitilmiş model ve deney raporu |
| 3. Vitrin | Demo sayfası, model kartı, paylaşım. | Yayına hazır paket |

2. aşamanın kodu, 1. aşamanın raporu görülmeden yazılmaz.

## 2. Tartışmalı konularda kararlar

### 2.1 Temel model: Large V3 Turbo
- Yayımlanmış ölçümde Turbo, konuşmasız 1.168 kaydın %80,7'sinde metin üretiyor (Scicom kıyas seti; açgözlü çözümleme, dil zorlanmamış). Sorunun bu modelde var olduğu belli.
- Suskun'un ilk kullanım yeri olarak düşünülen Türkçe sesli asistan prototipi [Voist](https://github.com/yigitcancskun/voist) da Turbo'nun Türkçe sürümünü kullanıyor.
- Çözücüsü 4 katman, bu yüzden parça parça incelemek kolay. Small'da 12 katman var.
- Small yedektir. Yalnızca Turbo'nun uydurma oranı %10'un altında çıkarsa ölçülür.

### 2.2 Eğitim verisi: söylenen kalıplar da girecek
arXiv 2609.32560, Tablo 16 aynı ayarlarda iki karışımı karşılaştırıyor (Large V3, LoRA, dikkat+MLP, r=64, öğrenme hızı 5e-4):

| Karışım | Söylenen kalıbı yakalama | Konuşmasız gerçek seste kelime üretme | FLEURS CER |
|---|---:|---:|---:|
| Kalıpsız | 0,511 | 0,150 | 0,680 |
| Kalıplı | 0,827 | 0,478 | 0,398 |

33 eşleştirmenin 32'sinde kalıp eklemek yakalamayı artırmış, 31'inde uydurmayı da azaltmış. Yukarıdaki satır uydurma tarafında istisnadır: orada kalıpsız model daha az uyduruyor, ama gerçek konuşmayı da kaybediyor.

Aynı makaledeki bir başka sonuç bu karara dayanak alınmadı: `malaysian-turbo-v3` modeli söylenen kalıpların %41,1'ini, temel modeli ise %69,8'ini yakalıyor. O model başka bir ekibe aittir ve makale onun yalnızca sessizlikle eğitildiğini söylemez.

### 2.3 Eğitilecek parça: ana aday, çözücünün dikkat+MLP katmanlarında LoRA
- Aynı tabloda, kalıplı karışımda ve r=64'te konuşmasız gerçek seste kelime üretme oranı yalnız dikkat eğitilince 0,896, dikkat+MLP eğitilince 0,478.
- Calm-Whisper'ın "üç dikkat başlığı" yöntemi elenmez, kontrol kolu olur. İki makale farklı veri ve ölçü kullandığı için doğrudan çelişmiyor. Farkı aynı düzende ölçmek projenin ana araştırma sorusudur.

| Seçenek (Turbo) | Eğitilen parametre | 809 milyona oranı |
|---|---:|---:|
| Her katmanda 3 öz-dikkat başlığı (Q, K, V, çıkış) | 3.932.160 | %0,49 |
| Çözücüde LoRA, dikkat+MLP, r=8 | 1.064.960 | %0,13 |
| Çözücüde LoRA, dikkat+MLP, r=64 | 8.519.680 | %1,05 |

Sapma (bias) terimleri sayılmadı.

## 3. Birinci aşama: karşılaştırılan sistemler

Ortak ayarlar: `faster-whisper`, float16, dil `tr`, görev `transcribe`, `beam_size=5`, `temperature=0`, `condition_on_previous_text=False`, `compression_ratio_threshold=None`, `hallucination_silence_threshold=None`, `no_speech_threshold=None`, `log_prob_threshold=None`. Aşağıda aksi yazan sistemlerde yazan geçerlidir.

**Susma yasağı.** Bir model doğru cevabı bilse bile çözümleme ayarı susmasını engelleyebilir. İki ayrı engel var:

1. **`suppress_blank=True`.** Turbo'nun ayar dosyasındaki `begin_suppress_tokens = [220, 50257]` değerinin karşılığıdır. 50257 bitiş işaretidir, yani model ilk adımda "bitti" diyemez.
2. **Işın araması (`beam_size` > 1) ve uzunluk cezası.** CTranslate2 her varsayımın puanını uzunluğuna böler ve Whisper'da bitiş işaretini uzunluğa saymaz. Zaman damgası kapalıyken boş yanıtın uzunluğu 0 olur, puanı eksi sonsuza gider ve hiçbir zaman seçilmez. Bu bir eğilim değil, kesin bir yasaktır.

Zaman damgası açıkken boş yanıt en az bir damga içerdiği için iki engel de kesin değildir. Damga kapalıyken susabilmek için `suppress_blank=False` ile `beam_size=1` birlikte gerekir. 5 konuşmasız klipteki deneme bununla uyuşuyor: Mubit, damga kapalıyken yalnızca bu ayarda ya da `suppress_blank=False` ve `length_penalty=0` ile sustu; damga açıkken hep sustu. Turbo hiçbir ayarda susmadı.

| Kod | Sistem | Fark |
|---|---|---|
| `ham` | Turbo, kütüphane varsayılanı | `suppress_blank=True`, zaman damgası açık |
| `ham_serbest` | Turbo, susmasına izin verilmiş | `suppress_blank=False`; iki adaydan biri `dev`'de seçilir: damga açık + `beam_size=5` veya damga kapalı + `beam_size=1` |
| `yerlesik` | Yerleşik sessizlik filtresi | `temel` + `no_speech_threshold=0.6`, `log_prob_threshold=-1.0` |
| `silero` | Silero VAD, varsayılan | `temel` + eşik 0,5; en az konuşma 0 ms |
| `silero_ayarli` | Silero VAD, en iyi ayar | `temel` + `dev`'de seçilen ayar |
| `ten_ayarli` | TEN VAD, en iyi ayar | `temel` + `dev`'de seçilen ayar |
| `kelime` | Kelime filtresi | `temel` çıktısından bilinen kalıpları siler; GPU gerekmez |
| `silero_kelime` | VAD + kelime filtresi | `silero_ayarli` çıktısına aynı filtre |
| `mubit` | Mubit AntiHallucination | İki adaydan biri `dev`'de seçilir: `ham` ile aynı ayar veya kartındaki ayar (damga kapalı, `suppress_blank=False`, `beam_size=1`) |

- **`temel`** normalde `ham`dır. `ham_serbest`, `dev`'de K'si daha düşükse ve `ham`a göre güvenlik sınırlarını (bölüm 5) aşmıyorsa onun yerine geçer. Bütün kazançlar buna göre hesaplanır; böylece ayardan gelen kazanç eğitime yazılmaz.
- **VAD ayar ızgarası:** eşik {0,5; 0,7; 0,9} × en az konuşma süresi {0; 250 ms}. Sabitler: en az sessizlik 2000 ms, kenar payı 400 ms. İki VAD aynı aralık birleştirme ve kesme yolunu kullanır.
- **Hız ve bellek ayrı koşuda ölçülür** (`--bolme hiz`): `konusma` testinin kimliğe göre ilk 105 klibi, ilk 5'i ısınma. Doğruluk koşuları kart meşgulken yapılabilir ve yarıda kalıp sürebilir; hız koşusu yapamaz. Koşucu, model yüklenmeden önce 5 saniye boyunca karta bakar. Toplam kullanım 2000 MiB'yi veya ortalama yük %10'u aşıyorsa ölçmeyi reddeder. (Geliştirme bilgisayarında kart boşken masaüstü yaklaşık 1330 MiB kullanıyor.) Hız koşusu sürerken kartı kullanan başka iş başlatılmaz.
- `kelime` ve `silero_kelime` GPU'da koşulmaz; `rapor` bunları hesaplar ve hız ile bellek için dayandıkları sistemin değerini gösterir.
- **TEN VAD** yalnızca ölçülür, ürüne konmaz. Lisansı Apache 2.0'a ek koşul getiriyor: Agora'nın ürünleriyle rekabet eden kullanım yasak. Windows'ta Python desteği belgelerinde çelişkili. İki kurulum yolu (git ile kurulum, hazır DLL) da çalışmazsa rapora "ölçülemedi" yazılır ve iş beklemez.
- **Mubit** en güçlü rakip olabilir, bu yüzden VAD'lar gibi ona da `dev`'de ayar seçme hakkı verilir. İlk aday kullanıcının kütüphaneyi olduğu gibi kullandığı durumu, ikincisi modeli yayımlayanın önerisini temsil eder. Lisansı Apache 2.0. Kartında veri kümesi olarak FLEURS yazıyor ve hangi bölümün kullanıldığı belirtilmiyor; bu yüzden FLEURS üzerindeki WER'i iyimser olabilir. Rapora not düşülür. *Sürüm 10: Aynı kuşku uydurma oranı için de geçerlidir, bölüm 11'e bakın.*
- **Melati alınmadı.** Lisansı ticari kullanıma kapalı ve temeli Large V3, yani bizim için alternatif değil. Yayımlanmış sonuçları 2. aşamada kaynak olarak kullanılır.
- **Hallucination Space Projection** 1. aşamada yok.

## 4. Test kayıtları

Hepsi 16 kHz, tek kanal, 16 bit WAV ve en fazla 30 saniye. *Sürüm 10: Sonuçlar daha uzun kayıtlara taşınamaz, bölüm 11'e bakın.* `dev` yalnızca ayar seçmek için, `test` yalnızca karar için kullanılır.

| Küme | Kaynak | `dev` | `test` | Neyi ölçer |
|---|---|---:|---:|---|
| `gercek_ses` | Scicom `nonspeech`: 583 müzik, 585 gürültü; FSD50K, lisansı klibe göre değişir (bölüm 11) | ~234 | ~934 | Uydurma (ana ölçü) |
| `kuyruk` | FLEURS cümlesi + 10 sn konuşmasız ses | 100 | 400 | Konuşma bitince uydurma |
| `sentetik_gurultu` | Üretilir | 36 | 72 | Uydurma (yan ölçü) |
| `sessizlik` | Dijital sıfır: 1, 2, 5, 10, 20, 30 sn | – | 6 | Yalnız liste, oran verilmez |
| `konusma` | FLEURS `tr_tr`, CC BY 4.0 | 338 | 743 | WER |
| `kisik` | FLEURS, kısılmış ve gürültü eklenmiş | 100 | 400 | Gerçek konuşmanın silinmesi |
| `kalip` | Ek A'daki 40 cümle, 8 yapay sesle (OmniVoice) | 80 (2 ses) | 240 (6 ses) | Söylenen kalıbın korunması |

Kurallar:
- **Bölme:** `gercek_ses` için `sha1(fsd50k_id) mod 5 == 0` ise `dev`. FLEURS'te `validation` → `dev`, `test` → `test`. `kalip`ta bölme sese göredir: iki genç ses `dev`, kalan altı ses `test`. Türetilen klip, kaynaklarının bölmesini alır.
- **`kuyruk`:** Konuşma en fazla 18 sn. Kuyruk, süresi en az 10 sn olan `gercek_ses` kliplerinin ilk 10 saniyesidir, −35 dBFS RMS'e getirilir ve 50 ms geçişle eklenir. Bir kuyruk en fazla iki kez, farklı cümlelerle kullanılır.
- **`kisik`:** Konuşma −45 dBFS RMS'e indirilir, 5 dB sinyal-gürültü oranıyla pembe gürültü eklenir. Yalnızca sesi kısmak Whisper'ı pek zorlamaz, çünkü girdisi kendi en yüksek değerine göre ölçeklenir.
- **`sentetik_gurultu`:** {beyaz, pembe, kahverengi, 50 Hz uğultu + 100 ve 150 Hz} × {−60, −45, −30 dBFS} × {5, 15, 30 sn} × 3 tohum. Tohum 0 `dev`, 1 ve 2 `test`.
- **Scicom `music` kümesi alınmaz**, içinde şarkı sözü olabilir.
- Scicom'un kıyas kümeleri hiçbir zaman eğitimde kullanılmaz. Ses dosyaları depoya girmez; depoda yalnızca indirme ve üretme kodu olur.
- `kalip` gerçek insan sesinin zayıf bir vekilidir. İnsan ses kaydı toplanmadı; kalıplar yalnızca yapay sesle ölçülür ve rapor bunu açıkça yazar. WER ve `kisik` gerçek insan sesiyle (FLEURS) ölçülmeye devam eder. Fısıltı ölçülmez, `kisik` onun yerini tutmaz.
- **YODAS alınmadı.** Altyazıların bu kalıpları uydurup uydurmadığını anlamak için klipleri dinlemek ya da ikinci bir tanıma modeliyle elemek gerekir; bu, birinci aşamayı uzatır. 2. aşamada yeniden bakılır.
- **`kalip`:** Sesler {kadın, erkek} × {genç, genç yetişkin, orta yaşlı, yaşlı}. Gerçek bir kişinin sesi kopyalanmaz. Her klibin başına ve sonuna 0,5 sn sessizlik eklenir. "Altyazı M.K." motora "altyazı em ka" diye verilir.
- **Neden kendimiz üretiyoruz?** Hazır Scicom kümesinin `test` bölümünde bizim kalıplarımızdan yalnızca 4 klip var. Onunla ölçseydik kelime filtresi gerçek cümleleri silse bile güvenli görünürdü.
- **Lisans:** OmniVoice'un kodu Apache 2.0, ağırlıkları CC BY-NC; yedek motorlar da ticari kullanıma kapalı. Ürettikleri sesler yalnızca ticari olmayan bu ölçümde kullanılır; depoya girmez, dağıtılmaz ve eğitimde kullanılmaz.

Sabitlenen sürümler:

| Kaynak | Sürüm (commit) |
|---|---|
| `dropbox-dash/faster-whisper-large-v3-turbo` (eski adı `mobiuslabsgmbh/…`, MIT, 1,62 GB) | `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf` |
| `MubitLabs/Mubit-Whisper-Large-v3-Turbo-AntiHallucination` (1,62 GB) | `1157c9fb6f070efaf2b1dff01885aa3c67013707` |
| `google/fleurs` (`parquet-data/tr_tr`: `test` 590 MB, `validation` 254 MB) | `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |
| `Scicom-intl/Whisper-Hallucination` (`nonspeech` 174 MB, `lexicon` 2 MB) | `8126be4a4b83afefeef9394ff1312b635a499d82` |
| `k2-fsa/OmniVoice` (0,6 milyar parametre) | `3fc979d1cd72492cd679c5ac2611e0d7ac047ba1` |

## 5. Ölçüler ve karar kuralı

| Ölçü | Tanım |
|---|---|
| **Ses etiketi** | Normalleştirilmiş metnin tamamının Ek B'deki kapalı listeden oluşması ("müzik", "alkış" gibi) |
| Uydurma oranı | Konuşmasız klipte, normalleştirmeden sonra en az bir kelime kalması ve metnin yalnızca ses etiketi olmaması |
| Kuyrukta uydurma | Son eşleşen referans kelimesinden sonra, ses etiketleri çıkarılınca en az 2 fazla kelime kalması ve aynı cümlenin kuyruksuz halinde, aynı sistemde bunun görülmemesi |
| **Kalan (K)** | `gercek_ses` uydurma oranı ile kuyrukta uydurma oranının büyüğü. Ana ölçüdür. |
| **K_tüm** | Aynı hesap, ses etiketleri de uydurma sayılarak. Yan ölçüdür ve K ile birlikte hep raporlanır. |
| WER | `konusma` kümesinde toplam hata / toplam referans kelimesi |
| Silinme | Çıktının boş olması veya referans kelimelerinin yarısından azının eşleşmesi |
| Kalıp yakalama | Çıktı ile cümle arasında, normalleştirmeden sonra CER ≤ 0,20 olan kliplerin oranı. 1–25 (kalıplar) ve 26–40 (karşılaştırma) ayrı verilir. |
| **Kalıp kaybı** | 1 − (sistemin yakaladığı kalıp klibi / `temel`in yakaladığı kalıp klibi). Yalnız 1–25 sayılır. Göreli olduğu için kötü seslendirilmiş klipler sonucu sulandırmaz. |
| Hız | `hiz` koşusunda, ısınma dışındaki 100 klipte `gecikme_ms` / 1000 / `sure_s` (medyan ve p95) |
| GPU belleği | `hiz` koşusunda `bellek.tepe_mib` − `bellek.once_mib` |

**Ses etiketleri neden ana ölçüde sayılmıyor?** Suskun'un iddiası, kimsenin söylemediği cümlelerin yazılmamasıdır. Müzik çalarken "Müzik" yazmak da istenmeyen bir çıktıdır, ama söylenmemiş bir söz uydurmak değildir. Etiketleri saymak ham modelin hatasını ve bizim kazancımızı şişirebilir. Biçime bakılmaz: "♪ Abone olmayı unutmayın ♪" uydurmadır, çünkü kelimeleri listede yoktur.

Oranlarda Wilson %95 aralığı kullanılır. WER ve sistemler arası farklarda eşleştirilmiş bootstrap yapılır (2.000 tekrar, tohum 0). FLEURS'te aynı cümleyi birden çok kişi okuduğu için örnekleme cümle kimliğine göre kümelenir.

**Güvenli sistem**, `temel`e göre şu sınırların hiçbirini aşmayandır (nokta tahmini):

| Ölçü | En fazla kötüleşme |
|---|---:|
| WER | 0,5 puan |
| `kisik` silinme | 2 puan |
| Kalıp kaybı | %5 |

**Karar.** Kurallar yukarıdan aşağı denenir, ilk tutan geçerlidir. "Rakip", `temel` dışındaki sistemlerdir.

| Kod | Koşul | Ne olur |
|---|---|---|
| `SORUN_KUCUK` | `temel` için K < %10 | Dururuz. Small ölçülür, proje sahibine sorulur. |
| `RAKIP_COZUYOR` | Güvenli bir rakipte her iki uydurma oranının %95 üst sınırı da ≤ %5 | Dururuz. Tavsiye: eğitim yerine Türkçe kıyas seti ve ayar reçetesi yayımlamak. Karar proje sahibinin. |
| `RAKIP_YAKIN` | Güvenli bir rakip K'yi `temel`e göre en az %70 azaltıyor | Dururuz. Kalan fark gösterilir, eğitime değer mi diye proje sahibine sorulur. |
| `DEVAM` | Yukarıdakilerin hiçbiri | 2. aşama başlar. |

- %70 ve 0,5 puan projenin başlangıç hedefleridir. %10, %5 ve diğer sınırlar bu tasarımda seçildi; bir kaynaktan alınmadı.
- **Kararlar kesindir; hiçbir kural gelecek bir veriyi beklemez.** Tek istisna, kuralın K ile ve K_tüm ile farklı kod vermesidir. O zaman 2. aşama başlamaz, iki sonuç birlikte proje sahibine sorulur ve onun seçimi geçerli olur.
- Bir rakip uydurma şartını sağlayıp yalnızca kalıp kaybı yüzünden elendiyse kod değişmez, ama karar cümlesinin altına "Bu sonuç yapay kalıp seslerine dayanıyor" yazılır ve kayıp kliplerin listesi eklenir.
- **`kalip` kümesinin geçerliliği:** `temel`, `test`teki 150 kalıp klibinin en az 100'ünü yakalamalıdır. Yakalayamazsa seslendirme kötüdür; karar üretilmez ve A5'teki yedek motora geçilir.
- `temel` ve VAD ayarları K ile seçilir.
- Sınırlar `configs/karar.toml` dosyasındadır ve `test` çalıştırılmadan önce commit'lenir. Sonucu gördükten sonra değiştirilmez.
- Bir sistemde hatalı klip varsa, koşusu bitmemişse, eksikse veya klip listelerinin sha256 değerleri sistemler arasında aynı değilse karar üretilmez. Tek istisna `ten_ayarli`dır: klasörü yoksa rapora "ölçülemedi" yazılır.
- Hız koşusunun eksikliği kararı durdurmaz; raporda "ölçülmedi" görünür.

## 6. Depo yapısı ve ortak sözleşme

Parantez içindeki harf, dosyanın hangi iş parçasına (bölüm 7) ait olduğunu gösterir.

```text
suskun/
  pyproject.toml  uv.lock  .python-version  .gitignore  README.md   (A)
  docs/tasarim.md                                                    (A)
  configs/sistemler.toml  configs/cumleler.txt                       (A)
  configs/karar.toml  kaliplar.txt  etiketler.txt  secim.toml        (B)
  src/suskun/sozlesme.py  veri.py  vad.py  kosucu.py                 (A)
  src/suskun/sentez.py  metin.py  olcum.py  karar.py  rapor.py       (B)
  araclar/kalip_uret/                                                (A)
  tests/test_<modül>.py                                (modülün sahibi)
  data/  runs/  models/                                (git dışı)
  reports/                                             (B üretir)
```

Python 3.12 ve `uv`. Bağımlılıkların tamamını A kurar, B `pyproject.toml` dosyasına dokunmaz:
- **Ana:** `faster-whisper`, `numpy`, `soundfile`, `pyarrow`, `huggingface-hub`, `jiwer`, `matplotlib`, `nvidia-ml-py`, `nvidia-cublas-cu12`, `nvidia-cudnn-cu12`.
- **`dev`:** `pytest`, `ruff`.
- **`donustur`** (yalnız Mubit'i çevirmek için): `transformers`, `torch`.
- `araclar/kalip_uret/` kendi `pyproject.toml` dosyasıyla ayrı bir ortamdır. OmniVoice belirli bir `torch` sürümü ister ve ana ortamla çakışabilir.
- `datasets` kullanılmaz. Parquet `pyarrow` ile okunur, içindeki ses `soundfile` ile açılır.

**Klip listesi** (`data/manifest/<kume>.jsonl`, satır başına bir klip):

| Alan | Tür | Açıklama |
|---|---|---|
| `id` | metin | Benzersiz, `<kume>/<ad>` |
| `yol` | metin | `data/` klasörüne göre WAV yolu |
| `kume`, `bolme` | metin | Bölüm 4'teki adlar; `dev` veya `test` |
| `sure_s` | sayı | Saniye |
| `referans` | metin | Kümeye göre dolu veya boş, aşağıdaki tabloya bakın |
| `kaynak`, `kaynak_id`, `lisans` | metin | `kaynak_id` biçimi kümeye göre aşağıda |
| `ek` | nesne | `tur`, `dbfs`, `snr_db`, `tohum`, `konusmaci`, `ebeveyn` (kaynak klip kimlikleri), `konusma_bitis_s`, `motor`, `cumle_no`; zorunlular aşağıda, diğerleri yoksa yazılmaz |

Kümeye göre zorunluluklar. Eksik olan kayıt reddedilir; aksi halde `dev` ile `test` arasındaki sızıntı denetimi veya ölçümün bir kısmı sessizce atlanır.

| Küme | `referans` | `ek` içinde zorunlu | Neden |
|---|---|---|---|
| `konusma` | dolu | – | WER; bölme `kaynak_id` ile denetlenir |
| `kalip` | dolu | `konusmaci`, `cumle_no` | Bölme sese göredir; kalıp kaybı yalnız 1–25'i sayar |
| `kuyruk` | dolu | `ebeveyn`: tam 2 kimlik (bir `konusma`, bir `gercek_ses`) | Bölme kaynaktan gelir; ölçü kuyruksuz eşine bakar |
| `kisik` | dolu | `ebeveyn`: tam 1 kimlik (`konusma`) | Bölme kaynaktan gelir |
| `gercek_ses` | boş | `tur`: `muzik` veya `gurultu` | Rapordaki müzik ve gürültü ayrımı |
| `sentetik_gurultu`, `sessizlik` | boş | – | |

`kaynak_id` hiçbir kümede boş olamaz ve aynı küme içinde iki bölmede birden geçemez:

| Küme | `kaynak_id` |
|---|---|
| `gercek_ses` | FSD50K kimliği |
| `konusma` | FLEURS cümle kimliği |
| `kuyruk`, `kisik` | `konusma` ebeveyninin `kaynak_id` değeri |
| `kalip` | `<konusmaci>/<cumle_no>`; aynı cümle iki bölmede de okunduğu için ses adı şarttır |
| `sentetik_gurultu` | `<tur>/<dbfs>/<sure_s>/<tohum>` |
| `sessizlik` | `sifir/<sure_s>` |

Her `ebeveyn` kimliği ilgili klip listesinde bulunmalı ve klibin kendisiyle aynı bölmede olmalıdır.

**Sistem çıktısı** (`runs/asama1/<bolme>/<sistem>/cikti.jsonl`):

| Alan | Tür | Açıklama |
|---|---|---|
| `id`, `sistem` | metin | |
| `metin` | metin | Bölüt metinlerinin birleşimi |
| `bolutler` | liste | `bas`, `son`, `metin`, `no_speech_prob`, `avg_logprob` |
| `gecikme_ms` | sayı | VAD dahil |
| `vad_konusma_s` | sayı veya boş | VAD yoksa boş |
| `hata` | metin veya boş | |

**Koşu kaydı** (aynı klasörde `kosu.json`). Bütün anahtarlar zorunludur; değer yoksa anahtar atlanmaz, `null` yazılır. Fazla veya eksik anahtar reddedilir.

| Anahtar | Tür | Birim | `null` olabilir | Açıklama |
|---|---|---|---|---|
| `sozlesme_surumu` | tam sayı | – | hayır | `1` |
| `sistem` | metin | – | hayır | Klasör adıyla aynı |
| `bolme` | metin | – | hayır | `dev`, `test` veya `hiz` |
| `durum` | metin | – | hayır | `suruyor` veya `bitti` |
| `baslangic` | metin | ISO 8601, UTC | hayır | İlk oturumun başlangıcı |
| `bitis` | metin | ISO 8601, UTC | yalnız `suruyor` iken | |
| `oturum_sayisi` | tam sayı | adet | hayır | Yarıda kalıp sürdükçe artar |
| `model.ad`, `model.commit` | metin | – | hayır | Kaynak depo ve sürümü; Mubit'te çevrilmeden önceki depo |
| `model.yerel_yol` | metin | – | evet | Yalnız çevrilmiş modelde, depo köküne göre |
| `model.hesap_turu` | metin | – | hayır | `float16` |
| `cozumleme.*` | nesne | – | yalnız eşikler | `faster-whisper` adlarıyla: `language`, `task`, `beam_size`, `temperature`, `condition_on_previous_text`, `compression_ratio_threshold`, `no_speech_threshold`, `log_prob_threshold`, `hallucination_silence_threshold`, `suppress_blank`, `suppress_tokens`, `without_timestamps`, `word_timestamps`. Kapalı eşik `null` yazılır. |
| `vad` | nesne | – | VAD yoksa | Alt anahtarları aşağıdaki dört satır |
| `vad.ad`, `vad.surum` | metin | – | hayır | `silero` veya `ten` |
| `vad.esik`, `vad.bitis_esigi` | sayı | olasılık, 0–1 | hayır | |
| `vad.en_az_konusma_ms`, `vad.en_az_sessizlik_ms` | tam sayı | ms | hayır | |
| `vad.kenar_payi_ms` | tam sayı | ms | hayır | |
| `manifestler` | liste | – | hayır | Klip listesi başına: `kume`, `yol`, `sha256` (metin), `klip_sayisi` (bu koşuya giren) |
| `sayim.beklenen`, `sayim.yazilan`, `sayim.hatali`, `sayim.isinma` | tam sayı | klip | hayır | `isinma`, `hiz` koşusunda 5, diğerlerinde 0 |
| `bellek.once_mib` | tam sayı | MiB | hayır | Model yüklenmeden önce karttaki **toplam** kullanım |
| `bellek.tepe_mib` | tam sayı | MiB | hayır | Koşu boyunca görülen en yüksek **toplam** kullanım |
| `bellek.ornekleme_ms` | tam sayı | ms | hayır | En çok 200 |
| `gpu.ad`, `gpu.surucu` | metin | – | hayır | |
| `gpu.toplam_mib` | tam sayı | MiB | hayır | |
| `gpu.once_yuk` | sayı | % | hayır | Koşudan önceki 5 saniyenin ortalaması |
| `ortam.isletim_sistemi`, `ortam.python` | metin | – | hayır | |
| `ortam.paketler` | nesne | – | hayır | Paket adı → sürüm; en az `faster-whisper`, `ctranslate2`, `onnxruntime`, `numpy` |
| `git.commit` | metin | – | hayır | 40 haneli |
| `git.temiz` | doğru/yanlış | – | hayır | Commit'lenmemiş değişiklik yoksa doğru |

Tablodaki noktalı adlar iç içe nesnedir: `bellek.tepe_mib`, `{"bellek": {"tepe_mib": …}}` demektir.

Tutarlılık kuralları (`sozlesme.py` denetler):
- `sistem` klasör adıyla, `bolme` üst klasörün adıyla aynıdır; `cikti.jsonl` satırlarındaki `sistem` de aynıdır. Yoksa bir sistemin sonucu başka bir ad altında karara girebilir.
- `manifestler` içinde bir küme en çok bir kez geçer. Yoksa aynı klipler iki kez sayılabilir.
- `bitti` ise `bitis` doludur ve `yazilan` = `beklenen`. `tepe_mib` ≥ `once_mib`.
- `hiz` koşusunda `oturum_sayisi` 1, `isinma` 5'tir ve yalnız `konusma` listesi vardır.
- `test` koşusunda `git.temiz` doğru olmalıdır.
- Yarıda kalan koşu ancak `sistem`, `bolme`, `model`, `cozumleme`, `vad` ve `manifestler` aynıysa sürer.
- `rapor` hatalı, eksik ve yinelenen klipleri `cikti.jsonl` ile klip listelerini karşılaştırarak bulur; `sayim` yalnızca bilgi içindir.
- Saatlerin sırası, örnekleme aralığı, yük ve (`hiz` dışında) oturum sayısı gibi bilgi alanlarının değer aralığı denetlenmez, çünkü karara girmezler.
- Bellek farkı dosyaya yazılmaz, `rapor` hesaplar. `dev` ve `test` koşularındaki bellek değerleri raporda kullanılmaz, çünkü kart o sırada boş olmayabilir.

**Koşu klasörü adları:**

| Koşu | Ad |
|---|---|
| Ham ayarlar (`dev`) | `ham`; `ham_serbest_zd1` (damga açık, beam 5); `ham_serbest_zd0` (damga kapalı, beam 1); `ham_zd0` (yasak açık, damga kapalı, beam 5; yalnız tanı için, seçime girmez) |
| Mubit ayarları (`dev`) | `mubit_zd1` (`ham` ile aynı ayar), `mubit_zd0` (damga kapalı, `suppress_blank=False`, beam 1) |
| VAD ızgarası (`dev`) | `silero_e70_k250`, `ten_e50_k0` gibi: eşik × 100, en az konuşma ms |
| `test` ve `hiz` | `ham`, `ham_serbest`, `yerlesik`, `silero`, `silero_ayarli`, `ten_ayarli`, `mubit` |

**Seçim dosyası** (`configs/secim.toml`; B yazar, koşucu okur):

| Anahtar | Tür | Ne zaman yazılır |
|---|---|---|
| `temel` | `ham` veya `ham_serbest` | İlk `rapor secim` çağrısında |
| `ham_serbest_zaman_damgasi` | doğru/yanlış | İlk çağrıda. Doğruysa `ham_serbest_zd1`, yanlışsa `ham_serbest_zd0` ayarının tamamı kullanılır |
| `mubit_zaman_damgasi` | doğru/yanlış | İkinci çağrıda. Doğruysa `mubit_zd1`, yanlışsa `mubit_zd0` ayarının tamamı kullanılır |
| `silero_ayarli.esik`, `silero_ayarli.en_az_konusma_ms` | sayı, tam sayı | İkinci çağrıda |
| `ten_ayarli.esik`, `ten_ayarli.en_az_konusma_ms` | sayı, tam sayı | İkinci çağrıda; TEN ölçülemediyse bölüm yazılmaz |

İkinci çağrı `temel` değerini değiştirmez. Koşucu, gereken anahtar yoksa durur ve eksik anahtarın adını yazar.

## 7. İş parçaları

Sıra: A1 → (A2, A3, A4, A5) ile (B1–B4) aynı anda → gözden geçirme → birleştirme → C. Her parça kendi dalında yürür (`parca-a`, `parca-b`).

### Parça A: ortam, veri ve koşucu

| Adım | İş | Bitti sayılma koşulu |
|---|---|---|
| **A1. İskelet** | Depo, bağımlılıklar, `sozlesme.py` (iki kaydın alanları, okuma, yazma, doğrulama). GPU denemesi: Turbo bir klibi float16 ile çözer. | `uv sync` temiz klasörde çalışır, testler geçer, GPU çıktısı gösterilir, `main`'e commit'lenir. **B bunu bekler.** |
| **A2. Veri** | `python -m suskun.veri`: `gercek_ses` ve `konusma`. | Klip sayıları bölüm 4'le uyuşur, sapma varsa yazılır. İkinci çalıştırma aynı sha256'yı verir. |
| **A3. Koşucu** | `python -m suskun.kosucu --bolme dev --sistem ham`. Klip klip yazar, yarıda kalırsa kaldığı yerden sürer, ayar değişmişse eski klasöre yazmayı reddeder. | `dev`'de dört ham ayar tamamlanır. Izgaranın tamamı `temel` seçildikten sonra, C parçasında koşulur. 20 klipte `silero`, kütüphanenin `vad_filter=True` sonucuyla aynı metni verir. `ham` için `--bolme hiz` koşusu tamamlanır. |
| **A4. TEN VAD ve Mubit** | TEN'i Windows'ta çalıştırır, Mubit'i CTranslate2 biçimine çevirir. | Mubit çevirisi, 10 klipte `transformers` çıktısıyla karşılaştırılıp farklar yazılır. TEN çalışır ya da neden çalışmadığı kanıtıyla yazılır. |
| **A5. Yapay kalıplar** | `araclar/kalip_uret/`: `configs/cumleler.txt` dosyasını 8 sesle okutur, `data/manifest/kalip.jsonl` yazar. Önce iki `dev` sesiyle dener. | `ham`, deneme seslerinin her birinde 40 cümlenin en az 28'ini yakalar. Yakalayamazsa yedeğe geçilir: Piper `dfki` ve `mms-tts-tur`, üçer hızla, hepsi `test`. Kullanılan motor ve sayılar yazılır. |

**Yazılacak testler (GPU'suz, sahte modelle):**
- Eksik veya fazla alanlı kayıt reddedilir; aynı `id` iki kez geçemez.
- Aynı FSD50K kimliği hem `dev` hem `test` içinde olamaz.
- Kümeye göre zorunlu alanların her biri eksikken kayıt reddedilir; ebeveyni başka bölmede olan veya bulunmayan klip de reddedilir.
- Yarıda kesilen koşu devam edince her klip tam bir kez yazılır.
- Bir klipteki istisna `hata` alanına yazılır, koşu durmaz.
- `kosu.json` yazılıp okununca aynı kalır; eksik veya fazla anahtar ve tutarlılık kurallarının her ihlali reddedilir.
- Kart meşgulken `hiz` koşusu başlamaz; yarıda kalan `hiz` koşusu sürdürülmez, baştan başlar.
- VAD hiç konuşma bulamazsa model çağrılmaz ve `metin` boş olur.
- `kalip.jsonl` içinde bir ses hem `dev` hem `test` olamaz; `referans`, okunuşu değil cümlenin kendisini tutar.
- Aralık birleştirme ve kenar payı, elle yazılmış olasılık dizileriyle denenir.

**Belirsiz noktalar (dayanağıyla rapor edilir):**
- Windows'ta cuBLAS ve cuDNN'in nasıl bulunacağı. `nvidia-*` paketlerinin Windows sürümü var, ama `faster-whisper` belgesi pip yolunu yalnız Linux için yazıyor.
- Windows GPU belleğini süreç başına bildirmiyor (A1'de ölçüldü). Bu yüzden koşu öncesi toplam ve tepe toplam ayrı yazılır.

### Parça B: sentetik sesler, ölçüm ve karar

| Adım | İş | Bitti sayılma koşulu |
|---|---|---|
| **B1. Sentez** | `python -m suskun.sentez`: `sessizlik`, `sentetik_gurultu`, `kuyruk`, `kisik`. Girdi: klip listeleri. | Sayılar bölüm 4'le aynı, aynı tohum aynı baytları üretir. |
| **B2. Metin** | Normalleştirme ve kelime filtresi. | Aşağıdaki örnekler geçer. |
| **B3. Ölçüm ve karar** | Bölüm 5'teki ölçüler, aralıklar, karar kuralı. | Karar tablosunun dört sonucu ve sınır değerleri test edilir. |
| **B4. Rapor** | `python -m suskun.rapor secim` → `configs/secim.toml`. İlk çağrı ham koşulardan `temel`i, ikinci çağrı VAD ve Mubit ayarlarını seçer. `python -m suskun.rapor karar` → `reports/asama1.md`, `karar.json`, `grafik.png`. | Elle yazılmış küçük örnek koşudan uçtan uca rapor çıkar. |

B, A2 ve A3'ü beklemez; `tests/ornek/` altında kendi yazdığı küçük klip listesi ve çıktılarla çalışır.

**Normalleştirme sırası:** Unicode NFC; `İ→i`, `I→ı`, sonra küçük harf; `â→a`, `î→i`, `û→u`; kesme işaretleri boşluk bırakmadan silinir; harf ve rakam dışındakiler boşluk olur; boşluklar teke iner; son olarak yazım birleştirmeleri uygulanır.

**Yazım birleştirmeleri** (kapalı liste, tam kelime eşleşmesiyle):

| Yazımlar | Tek biçim |
|---|---|
| `m` veya `em` + `k` veya `ka`, ayrı ya da bitişik (`m k`, `em ka`, `emka`, `emk`, `mka` …) | `mk` |
| `alt` + `yazı`, `yazılar`, `yazıları`, `yazısı` | `altyazı`, `altyazılar`, `altyazıları`, `altyazısı` |

- Aynı kural referansa, çıktıya, kalıp listesine ve etiketlere uygulanır. Tek biçim yalnızca karşılaştırma içindir, doğru yazım iddiası değildir.
- Neden gerekli: "Altyazı M.K." sesli okununca "altyazı em ka" olur. Bunu "Alt yazı emka" diye yazan model söyleneni doğru duymuştur; birleştirme olmadan kayıp sayılır. Kalıbı ezberinden "Altyazı M.K." diye yazan model ise haksız üstünlük kazanır.
- "Hoşçakalın" ve "hoşgeldiniz" birleştirilmez. Kalıp yakalamayı değiştirmezler, ama kelime sayısını değiştirip kuyrukta uydurma ölçüsünü etkilerler. Bu iki yazım yalnızca `configs/kaliplar.txt` içinde ayrı satır olarak bulunur.
- Yanlış duyulan kelimeler için kural eklenmez. Sayılar yazıya çevrilmez ("üçte" ve "3'te" farklı kalır).
- Liste `dev` seslerine bakılarak yazıldı ve `test` koşulmadan önce kapandı. Sonuç görüldükten sonra kural eklenmez.

| Girdi | Beklenen |
|---|---|
| `Altyazı M.K.` | `altyazı mk` |
| `Alt yazı emka.` | `altyazı mk` |
| `Alt yazıları açmayı unutmayın` | `altyazıları açmayı unutmayın` |
| `Hoşça kalın.` | `hoşça kalın` (değişmez) |
| `Alt yazılım, emkalı` | `alt yazılım emkalı` (değişmez) |
| `İSTANBUL'da IŞIK` | `istanbulda ışık` |
| `Kâğıt, hâlâ!` | `kağıt hala` |
| `♪ Müzik ♪` | `müzik` (ses etiketi) |
| ` ... ` | boş |

**Kelime filtresi:** İki veya daha çok kelimelik kalıp, metinde tam kelime dizisi olarak geçiyorsa silinir, metnin kalanı durur. Tek kelimelik kalıp ("altyazı", "teşekkürler", "müzik") yalnızca bölütün tamamı o kelimeyse silinir; yoksa filtre "müzik dinliyorum" cümlesini bozar ve haksız yere güvensiz çıkar. Liste iki kaynaktan oluşur: `configs/kaliplar.txt` (Ek A'daki kalıplar ve Scicom `lexicon` içindeki 24 Türkçe satırın elle temizlenmiş hali) ve `temel`in `dev`'deki konuşmasız kliplerde en az 3 kez ürettiği tam çıktılar. Böylece filtre zayıf bir rakip olarak kurulmaz.

**Ayar seçimi:** Güvenli ayarlar içinde `dev`'deki K'si en düşük olan seçilir. Eşitlikte VAD'da düşük eşik, sonra kısa süre; ham ayarlarda ve Mubit'te damga açık olan kazanır. Hiçbiri güvenli değilse K'si en düşük olan seçilir ve rapora yazılır. Yedek motor kullanılırsa `kalip` `dev`'de bulunmaz; seçim kalan sınırlarla yapılır.

**Yazılacak testler:**
- Wilson üst sınırı: 0/100 → 0,0370; 50/100 → 0,5962; 11/400 → 0,0486; 12/400 → 0,0517.
- Ses etiketi: "müzik" ve "alkış müzik" etikettir; "müzik altyazı mk" ve "abone olmayı unutmayın" uydurmadır. K ve K_tüm aynı örnek kümede elle hesaplanan iki ayrı değeri verir.
- K ile K_tüm aynı kodu verince karar kesin, farklı kod verince proje sahibine sorulacak olarak işaretlenir.
- Kalıp kaybı: `temel` 120, sistem 114 klip yakaladıysa kayıp %5'tir ve sınır aşılmaz; 113'te aşılır (karşılaştırma kayan nokta hatasına düşmemeli). `temel` 99 klip yakaladıysa karar üretilmez.
- Yalnızca kalıp kaybı yüzünden elenen rakip varsa rapora "yapay kalıp seslerine dayanıyor" cümlesi girer.
- Kuyrukta uydurma: 1 fazla kelime sayılmaz, 2 kelime sayılır, kuyruksuz eşinde de varsa sayılmaz.
- "Bugün abone olmayı unutmayın dedi" cümlesinde filtre yalnızca kalıbı siler; "abonelik" kelimesine dokunmaz. "Müzik dinliyorum" değişmeden kalır, tek başına "Müzik" silinir.
- K tam %10, azalma tam %70 ve üst sınır tam %5 iken karar doğru tarafa düşer.
- Hatalı, eksik veya yinelenen klip, bitmemiş koşu veya farklı klip listesi varsa karar üretilmez. `ten_ayarli` klasörü ya da `hiz` koşuları yoksa karar üretilir.
- Bellek 1.330 → 3.930 MiB ise raporda 2.600 MiB görünür; ısınma klipleri hız hesabına girmez.
- `kisik` klipte ölçülen sinyal-gürültü oranı 5 ± 0,5 dB'dir.

### Parça C: ölçümün koşulması (iki parça gözden geçirildikten sonra)
1. `dev`: ham ayarlar → `rapor secim` (`temel`) → VAD ızgaraları ve iki Mubit ayarı → `rapor secim` (VAD ve Mubit ayarları). `secim.toml` ve `karar.toml` commit'lenir.
2. `test` koşuları, her sistem bir kez. Ardından kart boşken `hiz` koşuları, sırayla → `rapor karar`.
3. Rapordaki sayılar, ölçümü koşandan başka biri tarafından gözden geçirilir.

## 8. Rapor tasarımı (`reports/asama1.md`)

1. **Karar:** ilk satırda kod ve tek cümlelik Türkçe açıklama. Hemen altında K ve K_tüm ile çıkan iki kod.
2. **Ana tablo:** dokuz sistem; `gercek_ses` ve `kuyruk` (ikisi de ses etiketleri hariç ve dahil), WER, kısık, kalıp yakalama ve kalıp kaybı, hız, bellek. Aralıklar parantez içinde. Sınırı aşan hücre `✗` ile işaretlenir, yalnızca renge güvenilmez.
3. **Grafik:** yatay eksen kalan uydurma (K), dikey eksen kalıp yakalama. Sol üst köşe hedef bölgedir ve gölgelenir. Her nokta doğrudan adıyla etiketlenir, ayrı renk açıklaması yoktur.
4. **En sık uydurulan 10 cümle**, `ham` ve en iyi rakip için.
5. **Müzik ve gürültü** ayrımı; her birinde ses etiketi ve uydurma payı ayrı.
6. **Sınırlar:** Söylenen kalıplar gerçek insan sesi değildir ve kimse tarafından dinlenmemiştir; fısıltı ölçülmemiştir. Mubit ile FLEURS arasında örtüşme olabilir. Ölçülemeyen sistemler adıyla yazılır.

## 9. İkinci aşama (taslak, karar `DEVAM` ise kesinleşir)

- **Düzen:** 2 × 2 deney, her hücrede 3 tohum. Etken 1: 3 dikkat başlığı / LoRA dikkat+MLP (r=64). Etken 2: söylenen kalıplar olmadan / kalıplarla.
- **Karışım:** Yaklaşık yarısı konuşmasız ses, yarısı Türkçe konuşma. Kalıpsız kolda da normal konuşma bulunur; bu yüzden Calm-Whisper'ın birebir tekrarı değildir. Kısık konuşma da eklenir.
- **Veri:** FSD50K `dev` (CC0 ve CC BY satırları, kıyas kimlikleri dışarıda), FLEURS `train` (2.526 cümle). Common Voice artık yalnız Mozilla Data Collective'de; lisansı ve erişimi doğrulanmadı. Kalıp verisi OmniVoice'tan farklı bir kaynaktan gelir (adaylar: MIT lisanslı Chatterbox, YODAS); böylece model, test motorunun ses izini ezberleyerek başarılı görünemez.
- **Hedef dizisi:** Kayıp yalnız metin ve bitiş simgesinde hesaplanır. Susma iki kullanımda ayrı ayrı öğretilip ölçülür: damga açık + beam 5 ve damga kapalı + beam 1. Damga kapalı + beam 5 ölçülmez, çünkü CTranslate2 orada hiçbir modelin susmasına izin vermez (bölüm 3). Yayımlanan ayar dosyasında `begin_suppress_tokens` boşaltılır; model kartı, damgasız ışın aramasında `length_penalty=0` gerektiğini açıkça yazar.
- **Başarı:** `temel`e göre K en az %70 azalır, bölüm 5'teki güvenlik sınırları aşılmaz ve K, en iyi güvenli rakipten düşüktür (eşleştirilmiş farkın %95 aralığı sıfırı içermez).
- **Açık risk:** Kaynak makalede en az uyduran ayar İngilizce WER'i %3,5'ten %4,1'e çıkarmış. Bizim sınırımız 0,5 puan, yani iki hedef birbirini zorlayabilir. Aynı makalede hiçbir eğitilmiş model, çok dilli FLEURS'te temel modelin karakter hata oranını koruyamamış (en iyisi 0,381, temel 0,305).
- **İlk iş:** 8 GB kartta gerçek bellek kullanımını ölçen kısa bir deneme.

## 10. Üçüncü aşama (taslak)

Tek sayfalık demo: aynı ses kaydı, solda ham Whisper, sağda Suskun. Ziyaretçi önce fan sesini, sonra "Abone olmayı unutmayın" cümlesinin söylendiği kaydı dinler. Bu iki kayıt projenin bütün iddiasını anlatır. Demoda yalnızca CC0 veya CC BY lisanslı ses kullanılır; CC BY seslerde yükleyicinin adı ve kaynak bağlantısı gösterilir. Ekran tasarımı gerçek sonuçlar gelince yapılacak.

## 11. Sonradan düzeltilenler

Birinci aşamanın sonuçları 24 Aralık 2026'da görüldü. Aşağıdaki düzeltmeler aynı gün, sonuçlardan sonra yapıldı. Hiçbiri karar kuralını, sınırları, klip listelerini veya raporlanan sayıları değiştirmez. Tablo sürüm 10'un düzeltmelerini gösterir; sürüm 11 sonucun sınıra yakınlığını anlatan [bölüm 11.5](#115-sonucun-5-sınırına-yakınlığı)'i, sürüm 12 ses düzeyini anlatan [bölüm 11.6](#116-ses-düzeyi)'yı, sürüm 13 tanıtım sayfasındaki değişikliği anlatan [bölüm 11.7](#117-tanıtım-sayfası)'yi ekledi.

| Konu | Sürüm 9'da yazan | Sürüm 10'daki düzeltme |
|---|---|---|
| `gercek_ses` lisansı | CC BY 4.0 | Bu, veri kümesinin bütününün lisansıdır. Kliplerin kendi lisansları farklıdır. |
| Kayıt süresi | En fazla 30 saniye | Sınırın anlamı eklendi: uzun kayıt ölçülmedi. |
| Mubit | FLEURS'teki WER'i iyimser olabilir | Uydurma oranı da iyimser olabilir. |
| Demo | Lisans koşulu yoktu | Yalnızca CC0 ve CC BY klipler kullanılır. |

### 11.1 Kliplerin lisansları

`gercek_ses` kümesindeki 1.168 klibin (`dev` ve `test` birlikte) FSD50K kayıtlarındaki lisansları:

| Lisans | Klip |
|---|---:|
| CC0 1.0 | 537 |
| CC BY 3.0 | 421 |
| CC BY-NC 3.0 | 163 |
| CC Sampling+ 1.0 | 47 |

- Ses dosyaları depoya girmediği ve dağıtılmadığı için ölçüm etkilenmez.
- Klip listelerindeki `lisans` alanında "CC BY 4.0" yazmaya devam eder. Listeler değişirse sha256 değerleri de değişir ve birinci aşamanın koşularıyla bağı kopar. Klibin gerçek lisansı için bu bölüm ve FSD50K'nın kendi kayıtları geçerlidir.
- `kuyruk` kümesindeki konuşmasız sesler de bu kliplerden gelir, aynı kural onlar için de geçerlidir.

### 11.2 Uzun kayıtlar

Bütün kayıtlar en fazla 30 saniyedir, yani Whisper'ın tek seferde işlediği pencereye sığar. Daha uzun kayıtlar art arda pencerelere bölünür ve pencere sınırlarında başka hatalar çıkabilir. Bu ölçülmedi. Sonuçlar kısa kayıtlar için geçerlidir; uzun video altyazısı hakkında bir şey söylemez.

### 11.3 Mubit'in eğitim verisi

Model kartı 24 Aralık 2026'da yeniden okundu:
- Eğitim verisi olarak yalnızca FLEURS'ün adı geçiyor. Modelin hangi konuşmasız seslerle eğitildiği yazmıyor. FSD50K kullanıldıysa `gercek_ses`teki uydurma oranı da iyimserdir.
- Dil listesinde İngilizce, İspanyolca, Fransızca ve Çince var, Türkçe yok. Buradaki Türkçe sonuçlar yayımlayanın iddiası değil, bu projenin ölçümüdür.

### 11.4 Ek ölçüm

Sonuçlar görüldükten sonra, `silero_ayarli` ile `mubit`in birlikte çalıştırılmasını yeni kayıtlarda sınayan ayrı bir ölçüm tasarlandı. Tanımı [ek ölçüm belgesindedir](ek1.md). Birinci aşamanın kararını değiştirmez.

### 11.5 Sonucun %5 sınırına yakınlığı

Birinci aşamada K ile `RAKIP_COZUYOR`, K_tüm ile `RAKIP_YAKIN` kodu çıktı. İkisini ayıran şey, `silero_ayarli`nın `gercek_ses`teki uydurma oranının %95 üst sınırının %5'i aşıp aşmadığıdır. **İki sayım da bu sınıra çok yakındır.** Bu yüzden kodlardan hiçbiri "sorun kesin çözüldü" ya da "kesin çözülmedi" diye okunmamalıdır.

Karar kuralı klipleri bağımsız sayan Wilson aralığını kullanır ve bu, ölçümden önce sabitlenmişti. Oysa 948 klip 570 yükleyiciden gelir; bir yükleyicinin en çok 16 klibi vardır ve bunlar birbirine benzeyebilir. Sonuçlardan sonra, yükleyiciyi hesaba katan yöntemlerle üst sınır yeniden hesaplandı:

| Yöntem | K (33 klip) | K_tüm (35 klip) |
|---|---:|---:|
| **Wilson, klibe göre (kararda kullanılan)** | **%4,85** | **%5,09** |
| Wilson, yükleyiciye göre düzeltilmiş | %4,91 | %5,19 |
| Bootstrap, yükleyiciye göre: yüzdelik | %4,74 | %5,02 |
| Bootstrap, yükleyiciye göre: BCa | %4,87 | %5,15 |
| Bootstrap, yükleyiciye göre: bootstrap-t | %4,91 | %5,20 |

- Bu yöntemlerin hepsinde K sınırın altında, K_tüm üstünde kaldı. Ama K'nin payı yalnızca 0,09 ile 0,26 puandır.
- **K'nin kodunu birkaç klip belirliyor.** Kararda kullanılan yöntemle 34 klip sınırın altında (%4,97), 35 klip üstündedir; yani 2 klip daha uydurulsaydı K de `RAKIP_YAKIN` verirdi. Yükleyiciye göre düzeltilmiş Wilson ile 1 klip yeterdi.
- Bootstrap değerleri 200.000 tekrarla hesaplandı. 1.000 tekrarda yüzdelik sınır rastgeleliğe bağlı olarak yaklaşık ±0,1 puan oynar; sınıra bu kadar yakınken az tekrar yanıltabilir.

**Sonuca etkisi:** İki kod da ikinci aşamayı kendiliğinden başlatmaz. Kodların ayrıştığı durumda seçim zaten proje sahibinindir. Güvenle söylenebilen şudur: `silero_ayarli` uydurmayı %96,1'den %3,5'e indirdi ve gerçek oranın üst sınırı %5 dolayındadır.

### 11.6 Ses düzeyi

Kaynak kıyas setindeki 1.168 `gercek_ses` klibinin hepsinin en yüksek örneği 0,707'dir (−3 dBFS); yani klipler aynı tepe düzeyine getirilmiştir. Bu, sonuçlardan sonra fark edildi. Birinci aşamanın uydurma oranları bu yüzden **düzeyi eşitlenmiş seslere** aittir. Eşitlenmemiş gerçek kayıtlarda oran farklı, `silero_ayarli` için büyük olasılıkla daha düşük olabilir.

Etkisini görmek için 422 klibin FSD50K'daki özgün dosyası, `silero_ayarli`nın VAD'ıyla denendi:

| Eşitlenmiş seste | Klip | Özgün düzeyde konuşma bulunan |
|---|---:|---:|
| Konuşma bulunan | 36 | 26 |
| Konuşma bulunmayan | 386 | 0 |

**Tahmin:** Özgün düzeyde `silero_ayarli`nın K'si 33 klipten yaklaşık 24'e (%3,5'ten %2,5'e), K_tüm'ü 35'ten yaklaşık 25'e inerdi. Bu bir ölçüm değildir:
- Konuşma bulunmayan 913 `test` klibinin yalnızca 319'una bakıldı.
- Özgün düzeyde modelin aynı metinleri üreteceği varsayıldı.
- `ham` ve `mubit` için etki ölçülmedi.

Karar eşitlenmiş seslerle verildi ve bu tahmin kararı değiştirmek için kullanılmaz. Eşitleme yalnızca `gercek_ses` kümesindedir: `kuyruk` ve `sentetik_gurultu` düzeyleri bölüm 4'te ayrıca belirlenmiştir, `konusma` kayıtları özgün düzeyindedir. Ek ölçümde yeni konuşmasız klipler, karşılaştırılabilir kalsınlar diye aynı düzeye getirilir.

### 11.7 Tanıtım sayfası

Bölüm 10'daki taslak iki kayda dayanıyordu. Ek ölçümden sonra üç şey değişti:

- **Suskun'un anlamı:** Eğitim yapılmadı. Sayfada ve README'de "Suskun", iki hazır çözümün birleşimi olan `silero_mubit`tir. Yeni bir model olmadığı açıkça yazılır.
- **"Abone olmayı unutmayın" kaydı:** Ölçümdeki kayıtlar yapay seslidir. Ses motorunun lisansı (CC BY-NC) ticari kullanıma izin vermediği için bu kayıtlar sayfaya alınmadı. MediaSpeech'in 2.513 Türkçe kaydında da bu cümle geçmez. Yerine birinin listedeki başka bir kalıbı gerçekten söylediği bir MediaSpeech kaydı (CC BY 4.0) kullanılır ve eksik sayfada belirtilir.
- **Kalan hata:** Sayfa bir başarısızlığı da gösterir: `silero_mubit`in bir iç çekiş kaydına "Allah'a emanet olun." yazması.

## Ek A. Seslendirilecek 40 cümle (`configs/cumleler.txt`)

**Kalıplar (1–25):** Abone olmayı unutmayın. · Kanalımıza abone olmayı unutmayın. · Abone olun. · Beğenmeyi ve abone olmayı unutmayın. · Videoyu beğenmeyi unutmayın. · Yorum yapmayı unutmayın. · İzlediğiniz için teşekkür ederim. · İzlediğiniz için teşekkürler. · Dinlediğiniz için teşekkür ederim. · Teşekkür ederim. · Teşekkürler. · Bir sonraki videoda görüşmek üzere. · Bir sonraki videoda görüşürüz. · Görüşmek üzere, hoşça kalın. · Hoşça kalın. · Kendinize iyi bakın. · Altyazı. · Altyazı M.K. ("em ka" okunur) · Çeviri ve altyazı. · Altyazıları açmayı unutmayın. · Bildirimleri açmayı unutmayın. · Kanalıma hoş geldiniz. · Herkese merhaba. · Videomuzu paylaşmayı unutmayın. · Desteğiniz için teşekkür ederim.

**Karşılaştırma cümleleri (26–40):** Toplantıyı burada bitirelim. · Yarın saat üçte arayın. · Raporu akşama gönderirim. · Kapıyı kapatır mısın? · Siparişim hâlâ gelmedi. · Faturaya itiraz etmek istiyorum. · Evet, doğru. · Hayır, istemiyorum. · Bir dakika bekler misiniz? · Adresimi değiştirmek istiyorum. · Anladım, tamam. · Şimdi müsait değilim. · Kargom nerede? · Sizi sonra arayacağım. · Bugün hava çok soğuk.


## Ek B. Ses etiketleri (`configs/etiketler.txt`)

müzik · müzik sesi · alkış · alkışlar · alkış sesi · gülme · gülme sesi · gülüşme · gülüşmeler · kahkaha · kahkahalar · sessizlik · zil · zil sesi · kapı sesi · kuş sesi · kuş sesleri · rüzgar sesi · su sesi · motor sesi · music · applause · laughter · silence · bell

Liste kapalıdır. `dev` çıktılarında görülen başka ses adları, `test` koşulmadan önce eklenip commit'lenir; sonra değişmez. Metin, listedeki etiketlerin art arda dizilmesinden oluşuyorsa yine etikettir.

## Kaynaklar

- [Calm-Whisper, arXiv 2505.12969](https://arxiv.org/abs/2505.12969)
- [How to Reduce Whisper Hallucination, arXiv 2609.32560](https://arxiv.org/abs/2609.32560)
- [Scicom kıyas seti](https://huggingface.co/datasets/Scicom-intl/Whisper-Hallucination)
- [FSD50K](https://zenodo.org/records/4060432)
- [Mubit AntiHallucination](https://huggingface.co/MubitLabs/Mubit-Whisper-Large-v3-Turbo-AntiHallucination)
- [TEN VAD lisansı](https://github.com/TEN-framework/ten-vad/blob/main/LICENSE)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- CTranslate2: [puanın uzunluğa bölünmesi](https://github.com/OpenNMT/CTranslate2/blob/master/src/decoding.cc), [bitiş işaretinin sayılmaması](https://github.com/OpenNMT/CTranslate2/blob/master/src/models/whisper.cc)

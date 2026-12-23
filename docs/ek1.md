# Ek ölçüm 1: iki hazır çözüm birlikte (sürüm 3, 24 Aralık 2026)

> **Bu ölçüm, birinci aşamanın sonuçları görüldükten sonra tasarlandı.** Birinci aşamanın kararını değiştirmez. Aşağıdaki seçim kuralları ve karar koşulları, bu ölçümün koşularından önce sabitlenir. Sürüm 2 ve 3 de yeni kayıtlarda hiçbir model çalıştırılmadan önce yazıldı; ne değiştiği [bölüm 10](#10-değişiklikler)'dadır.

Terimler, ölçüler ve ortak ayarlar için [tasarım belgesine](tasarim.md) bakın. Bu belge yalnızca farkları anlatır.

## 1. Soru

Birinci aşamada iki hazır çözüm, konuşma içermeyen 948 `test` klibinde uydurmayı çok azalttı:

| Sistem | Cümle uydurulan klip (`gercek_ses`, `test`) |
|---|---:|
| `ham` | 911 |
| `silero_ayarli` | 33 |
| `mubit` | 42 |
| İkisinin birden uydurduğu | 3 (üçü de öksürük) |

İkisi farklı kliplerde yanılıyor. Soru şu: **Birlikte çalıştırıldıklarında, `silero_ayarli`nın tek başına yaptığından belirgin biçimde az mı uyduruyorlar, üstelik konuşmayı bozmadan?**

Tablodaki 3 klip birlikte çalışmanın sonucu değildir, yalnızca bir tahmindir. Birlikte çalıştıklarında Mubit sesin tamamını değil, VAD'ın bıraktığı parçayı duyar.

"Belirgin biçimde az" ve "bozmadan" ifadelerinin ölçüsü [bölüm 6](#6-karar)'dadır.

Üst sınır ise bellidir. VAD konuşma bulamazsa model hiç çalışmaz. `silero_ayarli` 948 klibin 35'inde konuşma buldu; demek ki arkasına hangi model konursa konsun o kümede en fazla 35 klipte metin çıkabilir.

## 2. Neden yeni kayıtlar

Bu soru eski `test` kayıtlarına bakılarak soruldu. Cevap da aynı kayıtlardan alınırsa iyimser çıkabilir. Bu yüzden sonuçlar iki ayrı adla verilir:

| Ad | Kayıtlar | Kullanımı |
|---|---|---|
| **Doğrulama** | Daha önce hiç kullanılmamış kayıtlar | Başlıkta, özette ve paylaşımda yalnızca bunlar |
| **Keşif** | Birinci aşamanın `test` kayıtları | Yalnızca güvenlik denetimi ve ek bilgi |

## 3. Sistemler

| Kod | Tanım |
|---|---|
| `ham`, `silero_ayarli`, `mubit` | Birinci aşamadakiyle aynı |
| `silero_mubit` | VAD'ı `silero_ayarli` ile, modeli ve çözümlemesi `mubit` ile aynı |

Ayarlar birinci aşamada seçilen `configs/secim.toml` dosyasından okunur: Silero eşiği 0,7, en az konuşma 250 ms; Mubit'te zaman damgası açık. Bu ölçümde hiçbir ayar yeniden seçilmez, bu yüzden `dev` koşusu yoktur.

## 4. Kayıtlar

Hepsi `test` bölmesindedir, 16 kHz, tek kanal, 16 bit ve en fazla 30 saniyedir. Ses dosyaları depoya girmez.

| Veri klasörü | Liste | Kaynak | Klip | Ad |
|---|---|---|---:|---|
| `data/ek1` | `gercek_ses` | FSD50K `eval` | 300 müzik, 300 gürültü | Doğrulama |
| `data/ek1` | `konusma` | MediaSpeech, Türkçe | 500 | Doğrulama |
| `data/ek1_beden` | `gercek_ses` (`tur`: `gurultu`) | FSD50K `eval` | 150 öksürük, nefes, gülme gibi ses | Yan ölçü |
| `data` | Birinci aşamanın bütün listeleri | – | 2.808 | Keşif |

### 4.1 Konuşmasız klipler

Birinci aşamanın klipleri de FSD50K'nın `eval` bölümündendir. Aynı bölümün kullanılmamış klipleri seçilir, böylece iki küme karşılaştırılabilir kalır.

**Kaynaklar**
- Etiketler ve klip bilgileri [FSD50K](https://zenodo.org/records/4060432) kaydındandır: `FSD50K.ground_truth.zip` (md5 `ca27382c195e37d2269c4c866dd73485`) içindeki `eval.csv` ve `FSD50K.metadata.zip` (md5 `b9ea0c829a411c1d42adb9da539ed237`) içindeki `eval_clips_info_FSD50K.json`.
- Sesler `Fhrozen/FSD50k` deposundan tek tek indirilir: commit `ccf1acaff12f3f4a4c10052dddafbb6d22152c9b`, yol `clips/eval/<fname>.wav`. Kayıtlar 44,1 kHz'dir ve `faster_whisper.audio.decode_audio` ile 16 kHz'e çevrilir.

**Ses düzeyi:** 16 kHz'e çevrilen her müzik, gürültü ve beden klibi, en yüksek örneği 0,707 (−3 dBFS) olacak şekilde ölçeklenir. En yüksek örneği 0 olan klibe dokunulmaz. Bunun nedeni, birinci aşamanın 1.168 klibinin kaynağında zaten bu düzeye getirilmiş olması ve ses düzeyinin VAD'ın kararını değiştirmesidir; eşitlenmezse yeni oran yalnızca ses kısık olduğu için düşük çıkabilir. MediaSpeech kayıtlarına uygulanmaz.

**Atılan klipler**
1. Birinci aşamanın `gercek_ses` listesindeki klipler (`dev` ve `test`) ve o klipleri yükleyen kişilerin bütün klipleri. Aynı kişinin kayıtları birbirine benzeyebilir.
2. Lisansı CC0 veya CC BY olmayanlar. Lisans adresinde `/zero/` ya da `/licenses/by/` geçmelidir.
3. Başlığında, açıklamasında veya etiketlerinde (`tags`) şu kelimelerden biri tam kelime olarak geçenler (büyük-küçük harf ayrımı yapılmaz): voice, voices, vocal, vocals, speech, speaking, speak, talk, talking, sing, singing, singer, choir, spoken, word, words, radio, tv, announcer, dialogue, conversation.

**Etiket listeleri**
- **S (insan sesi, 27 etiket):** Applause, Burping_and_eructation, Chatter, Cheering, Child_speech_and_kid_speaking, Chuckle_and_chortle, Clapping, Conversation, Crowd, Crying_and_sobbing, Female_singing, Female_speech_and_woman_speaking, Gasp, Giggle, Human_group_actions, Human_voice, Laughter, Male_singing, Male_speech_and_man_speaking, Screaming, Shout, Sigh, Singing, Speech, Speech_synthesizer, Whispering, Yell. Birinci aşamanın konuşmasız kliplerinde bu etiketlerin hiçbiri yoktur.
- **B (beden sesi, 10 etiket):** Breathing, Burping_and_eructation, Chuckle_and_chortle, Cough, Crying_and_sobbing, Gasp, Giggle, Laughter, Sigh, Sneeze.

**Gruplar**

| Grup | Koşul |
|---|---|
| Müzik | S'den etiketi yok, `Music` etiketi var |
| Gürültü | S'den etiketi yok, `Music` etiketi yok |
| Beden | B'den en az bir etiketi var; S'nin B dışında kalan etiketlerinden yalnız `Human_voice` olabilir; `Music` etiketi yok; gürültü grubuna seçilmemiş |

**Sıra:** Her grupta klipler `sha1(fname)` değerine göre artan sırayla alınır. Bir yükleyiciden grup başına en çok 3 klip alınır; aynı kişinin hem müzik hem gürültü grubunda klibi olabilir. 30 saniyeyi aşan klip atlanır ve kaydedilir.

**Sağlama:** Seçilen kimlikler seçim sırasıyla, aralarına `\n` konarak (sona konmadan) UTF-8 olarak birleştirilir.

| Grup | Aday havuzu | İlk üç kimlik | sha256 başı |
|---|---:|---|---|
| Müzik | 316 | 257413, 171486, 131203 | `23fbc22af64d0a31` |
| Gürültü | 2.120 | 388470, 161268, 345066 | `771d48a15b78e9fe` |
| Beden | 196 (gürültüye seçilenler çıkarıldıktan sonra) | 132903, 360371, 325459 | `d7699de2f231f9e1` |

Müzik havuzu 316 klip olduğu için grup başına 300 klip alındı.

### 4.2 Türkçe konuşma

[MediaSpeech](https://www.openslr.org/108/), YouTube'daki yayınlardan alınmış ve insanların yazıya döktüğü kısa konuşmalardan oluşur (CC BY 4.0). İki nedenle seçildi: gerçek insan konuşmasıdır ve Mubit'in kartında adı geçen FLEURS'ten bağımsızdır.

- Dosya: `https://www.openslr.org/resources/108/TR.tgz`, 618.578.461 bayt, sha256 `c3f8aeebe085553d9fa0baf2fed25613b3d80f07b4d6665e88e0610250fc5b3c`. İçinde 2.513 FLAC ve metin çifti vardır.
- Uzantısız dosya adının `sha1` değeri en küçük olan 500 çift alınır. `kaynak` alanı `mediaspeech`, `kaynak_id` dosya adıdır.
- Metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümlenin ortasında kesilir. WER bu yüzden olduğundan yüksek görünür; yalnızca sistemler arasındaki fark yorumlanır.

### 4.3 Klip listeleri

Yeni listelerde `lisans` alanı klibin kendi lisansını taşır. FSD50K kliplerinde `ek.yukleyici` alanı klibi yükleyen kişiyi tutar; 600 klip 430 yükleyiciden gelir. Bu alan boşsa karar üretilmez. Birinci aşamanın listeleri değiştirilmez.

## 5. Koşular

| Veri (`--veri`) | Çıktı (`--cikti`) | Sistemler |
|---|---|---|
| `data/ek1` | `runs/ek1/yeni` | dördü de |
| `data/ek1_beden` | `runs/ek1/beden` | dördü de |
| `data` | `runs/ek1/eski` | yalnız `silero_mubit` |

- Klasör düzeni birinci aşamayla aynıdır: `<çıktı>/test/<sistem>/`. `runs/asama1` altına yazılmaz.
- Kod, `configs/ek1.toml` ve klip listelerinin sha256 değerleri koşulardan önce commit'lenir. Her koşu bir kez yapılır.
- Keşif karşılaştırması `runs/asama1/test` altındaki koşularla yapılır.

## 6. Karar

Aşağıdaki koşulların hepsi tutarsa kod `BIRLIKTE_DAHA_IYI` olur:

| | Kayıtlar | Koşul |
|---|---|---|
| 1a | Doğrulama, `gercek_ses` | `silero_mubit`in uydurma oranı `silero_ayarli`nınkinden en az 1 puan düşüktür (600 klipte en az 6 klip). |
| 1b | Doğrulama, `gercek_ses` | Eşleştirilmiş farkın %95 aralığının üst ucu sıfırın altındadır. Aralık yükleyiciye göre kümelenir. |
| 2 | Doğrulama, `konusma` | WER, `ham`a göre de `silero_ayarli`ya göre de en çok 0,5 puan kötüdür. |
| 3a | Keşif, `kisik` | Silinme, `ham`a göre de `silero_ayarli`ya göre de en çok 2 puan kötüdür. |
| 3b | Keşif, `kalip` | Kalıp kaybı, `ham`a göre de `silero_ayarli`ya göre de en çok %5'tir. |

**Hesap**
- 1a ve 1b, ses etiketleri hariç ve dahil sayımın ikisinde de tutmalıdır. Oran yalnızca `gercek_ses`ten hesaplanır, `kuyruk` girmez.
- 1a, 2, 3a ve 3b'de nokta tahmini kullanılır. Sınır değerin kendisi koşulu sağlar: tam 1 puan düşüş yeterlidir, tam 0,5 puan kötüleşme kabul edilir. Karşılaştırma yuvarlanmamış kesirlerle yapılır.
- 1b'de tasarım belgesindeki bootstrap kullanılır (2.000 tekrar, tohum 0), ama klip yerine yükleyici seçilir. Bir yükleyicinin müzik ve gürültü klipleri tek küme sayılır.
- Kalıp kaybı görelidir: 1 − (`silero_mubit`in yakaladığı / karşılaştırılan sistemin yakaladığı).
- `kisik` ve `kalip` için yeni kayıt olmadığından eski kayıtlar kullanılır.

**Neden bu koşullar?**
- **En az 1 puan:** `silero_mubit` ile `silero_ayarli`nın VAD'ı aynıdır. Ham model, VAD'ın geçirdiği konuşmasız kliplerin neredeyse hepsinde metin ürettiği için birleşimin daha az uydurması baştan beklenir. Yalnızca aralığa bakılsaydı farklı yükleyicilerden 4 klip bile yeterdi. Asıl soru farkın olup olmadığı değil, model değiştirmeye değecek kadar büyük olup olmadığıdır. 1 puan, konuşma içermeyen 100 kayıtta 1 uydurma demektir; bir kaynaktan alınmadı, bu tasarımda seçildi.
- **Yükleyiciye göre kümeleme:** Aynı kişinin kayıtları birbirine benzeyebilir. Klipler bağımsız sayılırsa aralık olduğundan dar çıkar ve "daha iyi" demek kolaylaşır.
- **İki karşılaştırma:** Birleşim, `silero_ayarli`nın yerine önerilecektir. Yalnızca `ham`a bakılsaydı, `silero_ayarli`dan belirgin biçimde kötü yazan bir birleşim de güvenli görünebilirdi.

**Diğer durumlar**
- Koşullardan biri tutmazsa kod `BIRLIKTE_GEREKMEZ` olur. Tavsiye `silero_ayarli` olarak kalır ve tutmayan koşullar yazılır.
- Şu durumlarda karar üretilmez: bir koşu eksik, bitmemiş veya hatalıysa; klip listelerinin sha256 değerleri sistemler arasında veya `configs/ek1.toml` ile aynı değilse; `silero_mubit` ile `silero_ayarli`nın `vad_konusma_s` değerleri herhangi bir klipte farklıysa.

### Eğitim sorusu

`silero_mubit`in doğrulama kayıtlarındaki uydurma oranının %95 alt sınırı (Wilson) %5'i aşarsa eğitim sorusu yeniden açılır. 600 klipte bu, 41 ve üstü demektir. Hazır çözümlerin yeni kayıtlarda tutmadığını gösterir.

- Hesap ses etiketleri hariç ve dahil ayrı ayrı yapılır. İkisi farklı sonuç verirse kararı proje sahibi verir.
- Wilson aralığı klipleri bağımsız sayar, yani biraz dar olabilir. Burada bu, soruyu daha kolay açar.
- **Sorunun açılmaması, eğitimin gereksiz olduğunu göstermez.** Ölçüt yalnızca büyük bir başarısızlığı yakalar: gerçek oran %6 ise soru yaklaşık %22, %7 ise %59, %8 ise %87 olasılıkla açılır. Rapor bu yüzden oranın üst sınırını da yazar.

**%5 sınırı yeniden sınanmaz.** `silero_ayarli`nın yeni oranı eskisinin yanına yazılır, ama birinci aşamadaki "üst sınır ≤ %5" koşulu burada uygulanmaz. Gerçek oran yine %3,5 olsa bile 600 klipte üst sınır yaklaşık %60 olasılıkla %5'i aşar; bu, örneklemin küçüklüğünden gelir.

## 7. Rapor (`reports/ek1.md`)

1. **İlk cümle:** "Bu ölçüm birinci aşamanın sonuçları görüldükten sonra tasarlandı ve birinci aşamanın kararını değiştirmez." Ardından kod ve tek cümlelik açıklama.
2. **Doğrulama tablosu:** Dört sistem; uydurma oranı (müzik, gürültü ve toplam; etiketler hariç ve dahil) ve WER. Aralıklar parantez içindedir.
3. **Koşullar:** Her koşul ve her karşılaştırma için ölçülen değer ve tutup tutmadığı. Eğitim sorusunun sonucu, oranın alt ve üst sınırıyla birlikte; açılmadıysa bunun "eğitim gereksiz" demek olmadığı da yazılır.
4. **Beden sesleri:** Ayrı tablo ve üretilen metinler. Karara girmez, çünkü öksürüğü "öhö öhö" diye yazmak uydurma cümle değildir.
5. **Keşif:** Dört sistemin eski kayıtlardaki sonuçları, `kuyruk` dahil.
6. **Kalan hatalar:** `silero_mubit`in boş bırakmadığı bütün yeni konuşmasız klipler ve metinleri.
7. **Koşu kaydı:** Her koşunun git commit'i, birinci aşamadan alınan koşular dahil.
8. **Sınırlar:** Bölüm 9.

## 8. Denetim

- Seçim iki kez çalıştırılınca aynı listeler çıkar; klip sayıları ve sağlamalar tutar.
- Yeni ve eski `gercek_ses` listeleri arasında ortak kimlik ve ortak yükleyici olmadığı testle gösterilir.
- Hatalı klip sayısı 0'dır.
- Yeni kayıtlarda, beden seslerinde ve eski kayıtlarda `silero_mubit`in `vad_konusma_s` değerleri `silero_ayarli`nınkilerle klip klip aynıdır. Değilse iki sistemin VAD'ı aynı değildir ve karar üretilmez.
- Sayılar, ölçümü koşandan başka biri tarafından denetlenir.

## 9. Sınırlar

- Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Yeni klipler de FSD50K'dan geldiği için, eğitimde bu kaynağın kullanılmış olma kuşkusu tam kalkmaz.
- Klipler dinlenmedi; konuşma içermedikleri etiketlere ve açıklamalara dayanır.
- Söylenen kalıplar yine yapay sesle ölçülür. Tasarım belgesinin Ek A'sındaki 25 kalıp tam kelime dizisi olarak arandığında MediaSpeech'in 2.513 kaydından yalnızca 8'inde, seçilen 500 kayıttan 2'sinde bulundu; bu, oran vermeye yetmez.
- 30 saniyeden uzun kayıt ve fısıltı ölçülmez.
- `silero_mubit`in hızı ve bellek kullanımı ölçülmez.
- Uydurma oranlarının yanındaki aralıklar klipleri bağımsız sayar. MediaSpeech kayıtlarının hangi videodan geldiği de bilinmiyor; bu yüzden WER farkının aralığı olduğundan dar olabilir.
- Yeni kliplerin ikisi, yükleyicileri farklı olsa da eski kliplere çok benziyor ve büyük olasılıkla aynı kaydın yeniden yüklenmiş halleridir: `music_328666` (eski `music_15752`) ve `music_255115` (eski `music_256587` ve `music_329110`). Seçim kuralı değiştirilmedi, ikisi de listede kaldı.
- `gercek_ses` ve beden kliplerinin ses düzeyi eşitlendi. Eşitlenmemiş gerçek kayıtlarda uydurma oranı farklı olabilir; ayrıntısı tasarım belgesinin 11.6 bölümündedir.

## 10. Değişiklikler

**Sürüm 3 (24 Aralık 2026).** Koşulardan önceki son denetimden sonra yazıldı; yeni kayıtlarda yine hiçbir model çalıştırılmamıştı. Karar kuralı, klipler ve sistemler değişmedi.

| Konu | Sürüm 2 | Sürüm 3 |
|---|---|---|
| Ses düzeyi | Klipler özgün düzeyinde kalıyordu; eski kliplerin eşitlenmiş olduğu fark edilmemişti | Müzik, gürültü ve beden kliplerinin tepesi 0,707'ye eşitlenir |
| MediaSpeech'te kalıp sayısı | 18 (kelime kökleri aranmıştı, "teşekkürlerimizi" gibi biçimler de sayılıyordu) | 8 (25 kalıp tam kelime dizisi olarak arandı) |
| WER'in yorumu | Yalnızca `ham`a göre fark | Sistemler arasındaki fark; 2. koşul `silero_ayarli`yı da kullanıyor |
| Sınırlar | – | İki benzer klip ve ses düzeyi eklendi |

**Sürüm 2 (24 Aralık 2026).** Kod ve tanım, koşulardan önce ölçümü yazmayan biri tarafından denetlendi. Bu sürüm yazılırken yeni kayıtlarda hiçbir model çalıştırılmamıştı; `silero_mubit` yalnızca birinci aşamanın 8 `dev` klibinde, çalışıp çalışmadığı görülsün diye denenmişti.

| Konu | Sürüm 1 | Sürüm 2 |
|---|---|---|
| En küçük fark | Yoktu, sıfırdan küçük olması yetiyordu | En az 1 puan |
| Fark aralığı | Klibe göre | Yükleyiciye göre kümeli |
| WER, `kisik` ve kalıp sınırları | Yalnızca `ham`a göre | `ham`a ve `silero_ayarli`ya göre |
| Eğitim sorusunda iki sayım ayrışırsa | Yazmıyordu | Proje sahibi karar verir |
| Eğitim sorusu açılmazsa | Anlamı yazmıyordu | "Eğitim gereksiz" demek değildir |
| `vad_konusma_s` eşitliği | Yalnızca eski kayıtlarda | Bütün kayıtlarda |
| Keşif tablosu | Hangi sistemlerin yer aldığı yazmıyordu | Dört sistem |
| Koşuların commit'i | Rapora yazılmıyordu | Yazılır |

Seçim kuralları, klipler ve sistemler değişmedi. İlk üç değişikliğin üçü de `BIRLIKTE_DAHA_IYI` sonucunu zorlaştırır.

## Kaynaklar

- [FSD50K, Zenodo](https://zenodo.org/records/4060432) ve [arXiv 2010.00475](https://arxiv.org/abs/2010.00475)
- [MediaSpeech, OpenSLR 108](https://www.openslr.org/108/) ve [arXiv 2103.16193](https://arxiv.org/abs/2103.16193)
- [Mubit AntiHallucination](https://huggingface.co/MubitLabs/Mubit-Whisper-Large-v3-Turbo-AntiHallucination)

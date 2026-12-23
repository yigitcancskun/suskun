# Ek ölçüm 1: iki hazır çözüm birlikte (sürüm 1, 24 Aralık 2026)

> **Bu ölçüm, birinci aşamanın sonuçları görüldükten sonra tasarlandı.** Birinci aşamanın kararını değiştirmez. Aşağıdaki seçim kuralları ve karar koşulları, bu ölçümün koşularından önce sabitlenir.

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

**Sıra:** Her grupta klipler `sha1(fname)` değerine göre artan sırayla alınır. Bir yükleyiciden en çok 3 klip alınır. 30 saniyeyi aşan klip atlanır ve kaydedilir.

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
- Metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümlenin ortasında kesilir. WER bu yüzden olduğundan yüksek görünür; yalnızca `ham`a göre farkı yorumlanır.

### 4.3 Klip listeleri

Yeni listelerde `lisans` alanı klibin kendi lisansını taşır. Birinci aşamanın listeleri değiştirilmez.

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
| 1 | Doğrulama, `gercek_ses` | `silero_mubit`in uydurma oranı `silero_ayarli`nınkinden düşüktür: eşleştirilmiş farkın %95 aralığının üst ucu sıfırın altındadır. Ses etiketleri hariç ve dahil, ikisinde de tutmalıdır. |
| 2 | Doğrulama, `konusma` | WER, `ham`a göre en çok 0,5 puan kötüdür. |
| 3 | Keşif | `ham`a göre `kisik` silinme en çok 2 puan, kalıp kaybı en çok %5 kötüdür. |

- 1. koşulda oran yalnızca `gercek_ses`ten hesaplanır, `kuyruk` girmez. Aralık, tasarım belgesindeki bootstrap yöntemiyle bulunur.
- 2. ve 3. koşulda birinci aşamadaki gibi nokta tahmini kullanılır. `kisik` ve `kalip` için yeni kayıt olmadığından eski kayıtlar kullanılır.
- Koşullardan biri tutmazsa kod `BIRLIKTE_GEREKMEZ` olur. Tavsiye `silero_ayarli` olarak kalır ve tutmayan koşul yazılır.
- Bir koşu eksik, bitmemiş veya hatalıysa ya da klip listelerinin sha256 değerleri sistemler arasında aynı değilse karar üretilmez.

**Eğitim sorusu ne zaman yeniden açılır?** `silero_mubit`in doğrulama kayıtlarındaki uydurma oranının %95 alt sınırı %5'i aşarsa (600 klipte 41 ve üstü). Bu, hazır çözümlerin yeni kayıtlarda tutmadığını gösterir.

**%5 sınırı yeniden sınanmaz.** `silero_ayarli`nın yeni oranı eskisinin yanına yazılır, ama birinci aşamadaki "üst sınır ≤ %5" koşulu burada uygulanmaz. Gerçek oran yine %3,5 olsa bile 600 klipte üst sınır yaklaşık %60 olasılıkla %5'i aşar; bu, örneklemin küçüklüğünden gelir.

## 7. Rapor (`reports/ek1.md`)

1. **İlk cümle:** "Bu ölçüm birinci aşamanın sonuçları görüldükten sonra tasarlandı ve birinci aşamanın kararını değiştirmez." Ardından kod ve tek cümlelik açıklama.
2. **Doğrulama tablosu:** Dört sistem; uydurma oranı (müzik, gürültü ve toplam; etiketler hariç ve dahil) ve WER. Aralıklar parantez içindedir.
3. **Koşullar:** Üç koşulun her biri için ölçülen değer ve tutup tutmadığı.
4. **Beden sesleri:** Ayrı tablo ve üretilen metinler. Karara girmez, çünkü öksürüğü "öhö öhö" diye yazmak uydurma cümle değildir.
5. **Keşif:** Eski kayıtlardaki sonuçlar, `kuyruk` dahil.
6. **Kalan hatalar:** `silero_mubit`in boş bırakmadığı bütün yeni konuşmasız klipler ve metinleri.
7. **Sınırlar:** Bölüm 9.

## 8. Denetim

- Seçim iki kez çalıştırılınca aynı listeler çıkar; klip sayıları ve sağlamalar tutar.
- Yeni ve eski `gercek_ses` listeleri arasında ortak kimlik ve ortak yükleyici olmadığı testle gösterilir.
- Hatalı klip sayısı 0'dır.
- Eski kayıtlarda `silero_mubit`in `vad_konusma_s` değerleri `silero_ayarli`nınkilerle klip klip aynıdır. Değilse iki sistemin VAD'ı aynı değildir.
- Sayılar, ölçümü koşandan başka biri tarafından denetlenir.

## 9. Sınırlar

- Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Yeni klipler de FSD50K'dan geldiği için, eğitimde bu kaynağın kullanılmış olma kuşkusu tam kalkmaz.
- Klipler dinlenmedi; konuşma içermedikleri etiketlere ve açıklamalara dayanır.
- Söylenen kalıplar yine yapay sesle ölçülür. MediaSpeech'in 2.513 kaydından yalnızca 18'inde böyle bir kalıp geçiyor, bu da oran vermeye yetmez.
- 30 saniyeden uzun kayıt ve fısıltı ölçülmez.
- `silero_mubit`in hızı ve bellek kullanımı ölçülmez.

## Kaynaklar

- [FSD50K, Zenodo](https://zenodo.org/records/4060432) ve [arXiv 2010.00475](https://arxiv.org/abs/2010.00475)
- [MediaSpeech, OpenSLR 108](https://www.openslr.org/108/) ve [arXiv 2103.16193](https://arxiv.org/abs/2103.16193)
- [Mubit AntiHallucination](https://huggingface.co/MubitLabs/Mubit-Whisper-Large-v3-Turbo-AntiHallucination)

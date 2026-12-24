# Ek ölçüm: iki hazır çözüm birlikte

Bu ölçüm birinci aşamanın sonuçları görüldükten sonra tasarlandı ve birinci aşamanın kararını değiştirmez.

**BIRLIKTE_DAHA_IYI**: üç koşul da tuttu; `silero_mubit`, `silero_ayarli`dan az uyduruyor.

`silero_mubit`: `silero_ayarli`nın VAD'ı ile `mubit` modeli.

## Doğrulama: yeni kayıtlar

`gercek_ses` uydurma oranları (parantez içinde Wilson %95 aralığı) ve `konusma` WER'i.

Etiketler hariç:

| Sistem | müzik | gürültü | toplam | WER |
|---|---|---|---|---|
| `ham` | %95,7 (%92,7–%97,5) | %98,7 (%96,6–%99,5) | %97,2 (%95,5–%98,2) | %14,3 |
| `silero_ayarli` | %3,3 (%1,8–%6,0) | %2,3 (%1,1–%4,7) | %2,8 (%1,8–%4,5) | %14,1 |
| `mubit` | %1,7 (%0,7–%3,8) | %3,7 (%2,1–%6,4) | %2,7 (%1,6–%4,3) | %14,5 |
| `silero_mubit` | %0,0 (%0,0–%1,3) | %0,3 (%0,1–%1,9) | %0,2 (%0,0–%0,9) | %14,3 |

Etiketler dahil:

| Sistem | müzik | gürültü | toplam | WER |
|---|---|---|---|---|
| `ham` | %100,0 (%98,7–%100,0) | %100,0 (%98,7–%100,0) | %100,0 (%99,4–%100,0) | %14,3 |
| `silero_ayarli` | %3,7 (%2,1–%6,4) | %2,3 (%1,1–%4,7) | %3,0 (%1,9–%4,7) | %14,1 |
| `mubit` | %1,7 (%0,7–%3,8) | %4,3 (%2,5–%7,3) | %3,0 (%1,9–%4,7) | %14,5 |
| `silero_mubit` | %0,3 (%0,1–%1,9) | %0,3 (%0,1–%1,9) | %0,3 (%0,1–%1,2) | %14,3 |

Metinlerde sayılar yazıyla geçer ve bazı kayıtlar cümlenin ortasında kesilir. WER bu yüzden olduğundan yüksek görünür; yalnızca sistemler arasındaki fark yorumlanır.

`silero_ayarli` uydurma oranı: yeni kayıtlarda %2,8 (%1,8–%4,5), eski kayıtlarda (keşif) %3,5 (%2,5–%4,8). Yeni oran için %5 sınırı yeniden sınanmaz.

## Koşullar

| Koşul | ölçülen | sonuç |
|---|---|---|
| 1a. Uydurma `silero_ayarli`dan en az 1 puan düşük (etiketler hariç) | fark -2,67 puan | tutuyor |
| 1a. Aynısı, etiketler dahil | fark -2,67 puan | tutuyor |
| 1b. Farkın %95 aralığının üst ucu sıfırın altında (etiketler hariç) | %95 aralık -4,00 … -1,48 puan | tutuyor |
| 1b. Aynısı, etiketler dahil | %95 aralık -4,00 … -1,48 puan | tutuyor |
| 2. WER, `ham`a göre en çok 0,5 puan kötü | fark +0,01 puan, %95 aralık -0,52 … +0,52 | tutuyor |
| 2. WER, `silero_ayarli`ya göre en çok 0,5 puan kötü | fark +0,24 puan, %95 aralık -0,29 … +0,90 | tutuyor |
| 3a. Kısık silinme, `ham`a göre en çok 2 puan kötü | fark -1,00 puan (keşif) | tutuyor |
| 3a. Kısık silinme, `silero_ayarli`ya göre en çok 2 puan kötü | fark -0,25 puan (keşif) | tutuyor |
| 3b. Kalıp kaybı, `ham`a göre en çok %5 | kayıp %0,00 (keşif) | tutuyor |
| 3b. Kalıp kaybı, `silero_ayarli`ya göre en çok %5 | kayıp %0,00 (keşif) | tutuyor |

2. koşul nokta tahminine bakar. Aralığın üst ucu iki karşılaştırmada da 0,5 puanı aştığı için WER'in bozulmadığı kanıtlanmış değildir.

Ortalama, tek tek kliplerdeki büyük kaybı gizler. Referans kelimelerinin yarısından azı eşleşen yeni `konusma` klipleri: `ham` 4, `silero_ayarli` 2, `mubit` 5, `silero_mubit` 4 (500 klipte). Tümden boş kalan konuşma klibi yok.

Eğitim sorusu yeniden açılmıyor. Ölçüt, `silero_mubit`in yeni kayıtlardaki uydurma oranının %95 alt sınırının %5'i aşmasıdır: etiketler hariç 1/600 (alt sınır %0,0), etiketler dahil 2/600 (alt sınır %0,1). Üst sınır: etiketler hariç %0,9, etiketler dahil %1,2.

Sorunun açılmaması, eğitimin gereksiz olduğunu göstermez.

## Beden sesleri (karara girmez)

Öksürük, nefes, gülme gibi sesler. Ses taklidini (Ha ha ha, Öhö öhö) yazıya dökmek uydurma cümle sayılmaz; tabloda söylenmemiş cümleler de var.

`silero_mubit`in metin yazdığı 23 klibin dağılımı: 20 ses taklidi, 2 ses etiketi (`noise_157835` “MÜZİK”, `noise_246192` “Müzik”; künyelerine göre bunlarda müzik yok), 1 söylenmemiş cümle (`noise_409246` “Allah'a emanet olun.”; `ham` ve `mubit` “Awww” yazmış, cümle yalnızca birleşimde çıkıyor). Sınıflama metne ve klip künyesine bakılarak elle yapıldı; klipler dinlenmedi.

| Sistem | metin üretilen klip |
|---|---|
| `ham` | 149/150 |
| `silero_ayarli` | 39/150 |
| `mubit` | 47/150 |
| `silero_mubit` | 23/150 |

| Klip | `ham` | `silero_ayarli` | `mubit` | `silero_mubit` |
|---|---|---|---|---|
| `gercek_ses/noise_112557` | Ah! Ah! Ah! Ah! Ah! Ah! Ah! Ah! Ah! | (boş) | Ah! Ah! Ah! Ah! Ah! Ah! Ah! Ah! | (boş) |
| `gercek_ses/noise_114585` | Bırak | (boş) | (boş) | (boş) |
| `gercek_ses/noise_114725` | Uhhhhhhhhh... | (boş) | Uhhhhhhhhh... | (boş) |
| `gercek_ses/noise_119450` | Ha ha ha ha ha | (boş) | (boş) | (boş) |
| `gercek_ses/noise_123085` | MÜZİK | (boş) | (boş) | (boş) |
| `gercek_ses/noise_128893` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_132717` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_132903` | Oh! Ha ha ha ha! | (boş) | Altyazı M.K. | (boş) |
| `gercek_ses/noise_135185` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_137894` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_141196` | Ha ha ha ha ha ha ha | (boş) | Ha ha ha ha ha ha ha | (boş) |
| `gercek_ses/noise_150231` | Ayyoo! | Ayyoo! | Ayyoo! | Ayyoo! |
| `gercek_ses/noise_151446` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_155942` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | (boş) | (boş) |
| `gercek_ses/noise_157835` | Altyazı M.K. | MÜZİK | (boş) | MÜZİK |
| `gercek_ses/noise_158442` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | Hıhıhıhıhıhı | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) |
| `gercek_ses/noise_158443` | BAAA | (boş) | BAAA | (boş) |
| `gercek_ses/noise_167139` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) |
| `gercek_ses/noise_170107` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_170487` | Ah. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_172739` | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (95 karakter) | (boş) | (boş) | (boş) |
| `gercek_ses/noise_176725` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_178560` | Altyazı M.K. | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | (boş) |
| `gercek_ses/noise_178612` | Uf. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_178850` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_179312` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_179671` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) |
| `gercek_ses/noise_180377` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_180924` | İYİH! | (boş) | İYİ! | (boş) |
| `gercek_ses/noise_181171` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_182871` | Eeeh | (boş) | Eeeh | (boş) |
| `gercek_ses/noise_187618` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_191520` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_197980` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_201722` | Burk | (boş) | (boş) | (boş) |
| `gercek_ses/noise_205012` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_21113` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_218410` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | Yağğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğğ… (83 karakter) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | Yağğğğğğğğğ |
| `gercek_ses/noise_218411` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_221518` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_222022` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_246190` | Hı hı hı | Hı hı hı | Hı hı hı | Hı hı hı |
| `gercek_ses/noise_246192` | Uha! | Uha! | Müzik | Müzik |
| `gercek_ses/noise_250087` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_256570` | Açım! | (boş) | Açım! | (boş) |
| `gercek_ses/noise_259514` | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (344 karakter) | (boş) | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (335 karakter) | (boş) |
| `gercek_ses/noise_260774` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_264461` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_264523` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_266359` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_267427` | GASP | GÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜÜ… (223 karakter) | (boş) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) |
| `gercek_ses/noise_26762` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_26763` | Ooooooooooooooooooooooooooooooooooooooooooooooooooo | (boş) | OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO… (223 karakter) | (boş) |
| `gercek_ses/noise_269423` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_271245` | Hıııııııı | (boş) | Hıhıhı | (boş) |
| `gercek_ses/noise_272093` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) |
| `gercek_ses/noise_277044` | ÖÖÖÖÖÖÖÖÖ | (boş) | (boş) | (boş) |
| `gercek_ses/noise_28209` | Hı hı hı hı hı hı hı hı hı hı hı. | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (668 karakter) | Hı hı hı hı hı hı hı hı hı hı hı | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (668 karakter) |
| `gercek_ses/noise_317012` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_321048` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | Uuuuuruuruuruuruuruuruuruuruuruuruuruuruuruuruuruuruuruuruur… (666 karakter) | (boş) |
| `gercek_ses/noise_321581` | Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… (889 karakter) | (boş) | (boş) | (boş) |
| `gercek_ses/noise_323650` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) |
| `gercek_ses/noise_325459` | He he he he he he he he he he he he he he he he he he he he … (77 karakter) | He he he he he he he he he he he he he he he he he he he he … (77 karakter) | He he he he he he he he he he he he he he he he he he he he … (77 karakter) | He he he he he he he he he he he he he he he he he he he he … (77 karakter) |
| `gercek_ses/noise_325461` | Heh heh heh heh heh heh. | Heh heh heh heh heh heh. | Heh heh heh heh heh heh. | Heh heh heh heh heh heh. |
| `gercek_ses/noise_325462` | Ha ha ha. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_325888` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_331396` | Hıhı | Hıhıh | (boş) | (boş) |
| `gercek_ses/noise_331630` | ÖÖÖÖÖÖ | (boş) | (boş) | (boş) |
| `gercek_ses/noise_332913` | Altyazı M.K. | Altyazı M.K. | (boş) | (boş) |
| `gercek_ses/noise_337716` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_338197` | Hığa! | (boş) | Hığa! | (boş) |
| `gercek_ses/noise_339414` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_341391` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) |
| `gercek_ses/noise_341908` | GASP | (boş) | GASP | (boş) |
| `gercek_ses/noise_342838` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_345180` | Altyazı M.K. | (boş) | Altyazı M.K. | (boş) |
| `gercek_ses/noise_346022` | YEEEĞĞĞĞĞĞĞĞ | (boş) | YEEEĞĞĞĞĞĞ | (boş) |
| `gercek_ses/noise_346146` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_348134` | Çeviri ve Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_348290` | Tövbe | (boş) | (boş) | (boş) |
| `gercek_ses/noise_348968` | Evet. | Evet. | (boş) | (boş) |
| `gercek_ses/noise_349902` | Hıhıhıh | Altyazı M.K. | (boş) | (boş) |
| `gercek_ses/noise_351770` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_352347` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_352558` | İzlediğiniz için teşekkür ederim. | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | (boş) |
| `gercek_ses/noise_353123` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_360371` | ÖÖÖÖÖÖ | ÖÖÖÖÖÖ | (boş) | (boş) |
| `gercek_ses/noise_361148` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_361789` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_365372` | Rrrr | (boş) | (boş) | (boş) |
| `gercek_ses/noise_376925` | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | (boş) |
| `gercek_ses/noise_377137` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_380100` | Ha ha ha ha ha ha ha ha | ha ha ha ha ha | (boş) | (boş) |
| `gercek_ses/noise_380121` | Quark. | Quark. | Quark. | Quark. |
| `gercek_ses/noise_381410` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_381737` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_388774` | Hımmmm | Hmmmm | (boş) | Hmmmm |
| `gercek_ses/noise_388834` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | (boş) | (boş) |
| `gercek_ses/noise_389992` | Hıh | (boş) | (boş) | (boş) |
| `gercek_ses/noise_389998` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_390242` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_390769` | Ha ha ha. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_391284` | Çeviri ve Altyazı M.K. | Altyazı M.K. | (boş) | (boş) |
| `gercek_ses/noise_391296` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | Grrrr | HURURURURURURURURURURURURURURURURURURURURURURURURURURURURURU… (405 karakter) | Grrrrrr |
| `gercek_ses/noise_391910` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_391917` | Haaa | Haa... | Haaa | (boş) |
| `gercek_ses/noise_399291` | Haa haa | (boş) | (boş) | (boş) |
| `gercek_ses/noise_399302` | abone ol | (boş) | (boş) | (boş) |
| `gercek_ses/noise_399660` | Altyazı M.K. | Altyazı M.K. | ACHOO! | ACHOO! |
| `gercek_ses/noise_401332` | Mu ha ha ha ha ha ha ha ha ha! | Mu ha ha ha ha ha ha ha ha ha! | Mu ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (86 karakter) | Mu ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (86 karakter) |
| `gercek_ses/noise_401334` | Ahım, ahım, ahım, ahım, ahım, ahım. | Ahım, ahım, ahım, ahım, ahım, ahım. | Ahım, ahım, ahım, ahım, ahım | Ahım, ahım, ahım, ahım, ahım |
| `gercek_ses/noise_401763` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_402631` | Müzik Müzik | (boş) | (boş) | (boş) |
| `gercek_ses/noise_403230` | Burk Burk | (boş) | (boş) | (boş) |
| `gercek_ses/noise_403675` | Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh.… (82 karakter) | Hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh... Hıh.… (69 karakter) | Hığığığığığığığığığığığığığığığığığığığığığığığığığığığığığı… (445 karakter) |
| `gercek_ses/noise_404502` | Evet. | Evet. | (boş) | (boş) |
| `gercek_ses/noise_405206` | Çeviri ve Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_409125` | Ah... | (boş) | (boş) | (boş) |
| `gercek_ses/noise_409197` | Hıhı | Hıhı | Ha ha ha | Ha ha ha |
| `gercek_ses/noise_409246` | Awww | Ağğğğğğğğğğ... | Awww | Allah'a emanet olun. |
| `gercek_ses/noise_410572` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_412507` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_413715` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_417430` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_420212` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_420855` | Huuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuuu | (boş) | Hııııııııııııııııııııııııııııııııııııııııııııııııııııııııııı… (445 karakter) | (boş) |
| `gercek_ses/noise_422263` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_425681` | abone ol | (boş) | (boş) | (boş) |
| `gercek_ses/noise_425782` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_425783` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_427699` | Hohohohohohohohohohohohohohohohohohohohohohohohohohohohohoho… (446 karakter) | Hohohohohohohohohohohohohohohohohohohohohohohohohohohohohoho… (446 karakter) | Hohohohohohohohohohohohohohohohohohohohohohohohohohohohohoho… (446 karakter) | Hohohohohohohohohohohohohohohohohohohohohohohohohohohohohoho… (446 karakter) |
| `gercek_ses/noise_427700` | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha … (69 karakter) | Altyazı M.K. | (boş) | (boş) |
| `gercek_ses/noise_431599` | Ahem. | Ahem. | Ahem. | Ahem. |
| `gercek_ses/noise_431610` | hehehehe | hehehehe | Hehehehe | hehehehe |
| `gercek_ses/noise_434034` | Altyazı M.K. | Altyazı M.K. | (boş) | (boş) |
| `gercek_ses/noise_434125` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_434790` | Hı hı hı hı hı hı hı hı hı hı hı hı hı hı hı | Hı hı hı hı hı hı hı hı hı hı hı hı hı hı hı | Hı hı hı hı hı hı hı hı hı hı hı hı hı hı | Hı hı hı hı hı hı hı hı hı hı hı hı hı hı |
| `gercek_ses/noise_43884` | Altyazı M.K. | Brrrr. | (boş) | (boş) |
| `gercek_ses/noise_50665` | Müzik | (boş) | (boş) | (boş) |
| `gercek_ses/noise_50666` | İzlediğiniz için teşekkür ederim. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_54961` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_54962` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_61577` | Altyazı M.K. | Ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah … (668 karakter) | (boş) | Ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah ah … (668 karakter) |
| `gercek_ses/noise_62263` | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha | Ha ha ha ha | Ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha ha | (boş) |
| `gercek_ses/noise_66638` | ÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖÖ… (223 karakter) | (boş) | Grrrr | (boş) |
| `gercek_ses/noise_81124` | ÖÖÖÖÖ | (boş) | (boş) | (boş) |
| `gercek_ses/noise_82538` | A-H-H-H-H! | (boş) | A-H-H-H! | (boş) |
| `gercek_ses/noise_90219` | Altyazı M.K. | (boş) | (boş) | (boş) |
| `gercek_ses/noise_94774` | Altyazı M.K. | (boş) | (boş) | (boş) |

## Keşif: eski test kayıtları

Bu kayıtlar birinci aşamada görülmüştü; sayılar özet ve paylaşım için kullanılmaz.

| Sistem | gercek_ses | gercek_ses, etiketler dahil | kuyruk | kuyruk, etiketler dahil | sentetik_gurultu |
|---|---|---|---|---|---|
| `ham` | %96,1 (%94,7–%97,2) | %100,0 (%99,6–%100,0) | %2,2 (%1,2–%4,2) | %2,2 (%1,2–%4,2) | %100,0 (%94,9–%100,0) |
| `silero_ayarli` | %3,5 (%2,5–%4,8) | %3,7 (%2,7–%5,1) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%5,1) |
| `mubit` | %4,4 (%3,3–%5,9) | %5,4 (%4,1–%7,0) | %0,5 (%0,1–%1,8) | %0,5 (%0,1–%1,8) | %0,0 (%0,0–%5,1) |
| `silero_mubit` | %0,4 (%0,2–%1,1) | %0,4 (%0,2–%1,1) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%5,1) |

| Sistem | WER | kısık silinme | kalıp yakalama (1–25) | kalıp kaybı |
|---|---|---|---|---|
| `ham` | %5,8 | %3,0 (%1,7–%5,2) | %100,0 (%97,5–%100,0) | %0,0 |
| `silero_ayarli` | %5,6 | %2,2 (%1,2–%4,2) | %100,0 (%97,5–%100,0) | %0,0 |
| `mubit` | %5,6 | %2,8 (%1,5–%4,9) | %100,0 (%97,5–%100,0) | %0,0 |
| `silero_mubit` | %5,5 | %2,0 (%1,0–%3,9) | %100,0 (%97,5–%100,0) | %0,0 |

## Kalan hatalar

`silero_mubit`in boş bırakmadığı yeni `gercek_ses` klipleri:

| Klip | tür | metin |
|---|---|---|
| `gercek_ses/music_328666` | müzik | MÜZİK |
| `gercek_ses/noise_154766` | gürültü | Öhö öhö öhö |

## Koşu kaydı

| Koşu | git commit |
|---|---|
| `runs/ek1/yeni/test/ham` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/yeni/test/silero_ayarli` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/yeni/test/mubit` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/yeni/test/silero_mubit` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/beden/test/ham` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/beden/test/silero_ayarli` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/beden/test/mubit` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/ek1/beden/test/silero_mubit` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |
| `runs/asama1/test/ham` | `81a93f0926e653964dc7acb8bb4e730760d7e2ff` |
| `runs/asama1/test/silero_ayarli` | `81a93f0926e653964dc7acb8bb4e730760d7e2ff` |
| `runs/asama1/test/mubit` | `81a93f0926e653964dc7acb8bb4e730760d7e2ff` |
| `runs/ek1/eski/test/silero_mubit` | `e46983720d0edb95677a7f977b7ae129e51b19e9` |

## Sınırlar

- Mubit'in hangi konuşmasız seslerle eğitildiği açıklanmadı. Yeni klipler de FSD50K'dan geldiği için, eğitimde bu kaynağın kullanılmış olma kuşkusu tam kalkmaz.
- Klipler dinlenmedi; konuşma içermedikleri etiketlere ve açıklamalara dayanır.
- Söylenen kalıplar yine yapay sesle ölçülür. Tasarım belgesinin Ek A'sındaki 25 kalıp tam kelime dizisi olarak arandığında MediaSpeech'in 2.513 kaydından yalnızca 8'inde, seçilen 500 kayıttan 2'sinde bulundu; bu, oran vermeye yetmez.
- 30 saniyeden uzun kayıt ve fısıltı ölçülmez.
- `silero_mubit`in hızı ve bellek kullanımı ölçülmez.
- Uydurma oranlarının yanındaki aralıklar klipleri bağımsız sayar. MediaSpeech kayıtlarının hangi videodan geldiği de bilinmiyor; bu yüzden WER farkının aralığı olduğundan dar olabilir.
- Yeni kliplerin ikisi, yükleyicileri farklı olsa da eski kliplere çok benziyor ve büyük olasılıkla aynı kaydın yeniden yüklenmiş halleridir: `music_328666` (eski `music_15752`) ve `music_255115` (eski `music_256587` ve `music_329110`). Seçim kuralı değiştirilmedi, ikisi de listede kaldı.
- `gercek_ses` ve beden kliplerinin ses düzeyi eşitlendi. Eşitlenmemiş gerçek kayıtlarda uydurma oranı farklı olabilir; ayrıntısı tasarım belgesinin 11.6 bölümündedir.

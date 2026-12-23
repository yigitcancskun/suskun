# Suskun: birinci aşama

**SAHIBE_SOR** — K ve K_tüm farklı kod veriyor: ikinci aşama başlamaz, iki sonuçtan birini proje sahibi seçer.

- K ile: `RAKIP_COZUYOR`
- K_tüm ile: `RAKIP_YAKIN`

**Bu sonuç yapay kalıp seslerine dayanıyor.**

Kalıp kaybı yüzünden elenenlerin klip listeleri ana tablonun altındadır.

## Ana tablo

Uydurma oranları (parantez içinde Wilson %95 aralığı):

| Sistem | gercek_ses | gercek_ses, etiketler dahil | kuyruk | kuyruk, etiketler dahil | sentetik_gurultu |
|---|---|---|---|---|---|
| `ham` (temel) | %96,1 (%94,7–%97,2) | %100,0 (%99,6–%100,0) | %2,2 (%1,2–%4,2) | %2,2 (%1,2–%4,2) | %100,0 (%94,9–%100,0) |
| `ham_serbest` | %96,1 (%94,7–%97,2) | %100,0 (%99,6–%100,0) | %2,2 (%1,2–%4,2) | %2,2 (%1,2–%4,2) | %100,0 (%94,9–%100,0) |
| `yerlesik` | %96,1 (%94,7–%97,2) | %100,0 (%99,6–%100,0) | %2,2 (%1,2–%4,2) | %2,2 (%1,2–%4,2) | %100,0 (%94,9–%100,0) |
| `silero` | %13,7 (%11,7–%16,0) | %14,7 (%12,6–%17,1) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%5,1) |
| `silero_ayarli` | %3,5 (%2,5–%4,8) | %3,7 (%2,7–%5,1) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%5,1) |
| `ten_ayarli` | %79,4 (%76,7–%81,9) | %82,1 (%79,5–%84,4) | %1,0 (%0,4–%2,5) | %1,0 (%0,4–%2,5) | %6,9 (%3,0–%15,2) |
| `kelime` | %2,6 (%1,8–%3,9) | %2,6 (%1,8–%3,9) | %0,5 (%0,1–%1,8) | %0,5 (%0,1–%1,8) | %0,0 (%0,0–%5,1) |
| `silero_kelime` | %0,4 (%0,2–%1,1) | %0,4 (%0,2–%1,1) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%1,0) | %0,0 (%0,0–%5,1) |
| `mubit` | %4,4 (%3,3–%5,9) | %5,4 (%4,1–%7,0) | %0,5 (%0,1–%1,8) | %0,5 (%0,1–%1,8) | %0,0 (%0,0–%5,1) |

Güvenlik ölçüleri ve maliyet (`✗`: temele göre sınır aşıldı):

| Sistem | WER | kısık silinme | kalıp yakalama (1–25) | karşılaştırma (26–40) | kalıp kaybı | hız, medyan / p95 | GPU belleği |
|---|---|---|---|---|---|---|---|
| `ham` (temel) | %5,8 | %3,0 (%1,7–%5,2) | %100,0 (%97,5–%100,0) | %92,2 (%84,8–%96,2) | %0,0 | 0,024 / 0,040 | 1952 MiB |
| `ham_serbest` | %5,8 | %3,0 (%1,7–%5,2) | %100,0 (%97,5–%100,0) | %92,2 (%84,8–%96,2) | %0,0 | 0,024 / 0,040 | 1953 MiB |
| `yerlesik` | %5,8 | %3,0 (%1,7–%5,2) | %100,0 (%97,5–%100,0) | %92,2 (%84,8–%96,2) | %0,0 | 0,024 / 0,041 | 1953 MiB |
| `silero` | %5,5 | %2,8 (%1,5–%4,9) | %100,0 (%97,5–%100,0) | %91,1 (%83,4–%95,4) | %0,0 | 0,025 / 0,041 | 1952 MiB |
| `silero_ayarli` | %5,6 | %2,2 (%1,2–%4,2) | %100,0 (%97,5–%100,0) | %90,0 (%82,1–%94,6) | %0,0 | 0,026 / 0,041 | 1952 MiB |
| `ten_ayarli` | %5,6 | %3,0 (%1,7–%5,2) | %100,0 (%97,5–%100,0) | %92,2 (%84,8–%96,2) | %0,0 | 0,029 / 0,043 | 1952 MiB |
| `kelime` | %5,7 | %3,0 (%1,7–%5,2) | %0,7 (%0,1–%3,7) | %92,2 (%84,8–%96,2) | %99,3 ✗ | 0,024 / 0,040 | 1952 MiB |
| `silero_kelime` | %5,6 | %2,2 (%1,2–%4,2) | %1,3 (%0,4–%4,7) | %90,0 (%82,1–%94,6) | %98,7 ✗ | 0,026 / 0,041 | 1952 MiB |
| `mubit` | %5,6 | %2,8 (%1,5–%4,9) | %100,0 (%97,5–%100,0) | %91,1 (%83,4–%95,4) | %0,0 | 0,024 / 0,040 | 1952 MiB |

Hız, işlem süresinin ses süresine oranıdır. `kelime` ve `silero_kelime` için dayandıkları sistemin hız ve belleği gösterilir.

Temele göre farkların %95 aralığı (eşleştirilmiş, cümleye göre kümeli bootstrap), puan:

| Sistem | WER farkı | K farkı | K_tüm farkı |
|---|---|---|---|
| `ham_serbest` | +0,0 … +0,0 | +0,0 … +0,0 | +0,0 … +0,0 |
| `yerlesik` | +0,0 … +0,0 | +0,0 … +0,0 | +0,0 … +0,0 |
| `silero` | -0,6 … -0,1 | -84,8 … -79,9 | -87,7 … -82,9 |
| `silero_ayarli` | -0,5 … -0,1 | -94,2 … -90,9 | -97,5 … -95,0 |
| `ten_ayarli` | -0,5 … +0,0 | -19,2 … -14,1 | -20,4 … -15,6 |
| `kelime` | -0,3 … -0,1 | -94,9 … -91,9 | -98,3 … -96,3 |
| `silero_kelime` | -0,5 … -0,1 | -96,9 … -94,4 | -99,9 … -99,2 |
| `mubit` | -0,4 … -0,0 | -93,5 … -89,9 | -96,0 … -93,1 |

<details>
<summary><code>kelime</code> yalnızca kalıp kaybı yüzünden elendi: 149 klip kaybetti</summary>

- `kalip/erkek_genc_yetiskin_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_03`: Abone olun. → (boş)
- `kalip/erkek_genc_yetiskin_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_genc_yetiskin_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_11`: Teşekkürler. → (boş)
- `kalip/erkek_genc_yetiskin_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_genc_yetiskin_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_genc_yetiskin_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_genc_yetiskin_15`: Hoşça kalın. → (boş)
- `kalip/erkek_genc_yetiskin_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_genc_yetiskin_17`: Altyazı. → (boş)
- `kalip/erkek_genc_yetiskin_18`: Altyazı M.K. → (boş)
- `kalip/erkek_genc_yetiskin_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_genc_yetiskin_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_genc_yetiskin_23`: Herkese merhaba. → (boş)
- `kalip/erkek_genc_yetiskin_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_03`: Abone olun. → (boş)
- `kalip/erkek_orta_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_orta_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_orta_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_11`: Teşekkürler. → (boş)
- `kalip/erkek_orta_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_orta_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_orta_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_orta_yasli_15`: Hoşça kalın. → (boş)
- `kalip/erkek_orta_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_orta_yasli_17`: Altyazı. → (boş)
- `kalip/erkek_orta_yasli_18`: Altyazı M.K. → (boş)
- `kalip/erkek_orta_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_orta_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_orta_yasli_23`: Herkese merhaba. → (boş)
- `kalip/erkek_orta_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_03`: Abone olun. → (boş)
- `kalip/erkek_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_yasli_11`: Teşekkürler. → (boş)
- `kalip/erkek_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_yasli_15`: Hoşça kalın. → (boş)
- `kalip/erkek_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_yasli_17`: Altyazı. → (boş)
- `kalip/erkek_yasli_18`: Altyazı M.K. → (boş)
- `kalip/erkek_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/erkek_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_yasli_23`: Herkese merhaba. → (boş)
- `kalip/erkek_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_03`: Abone olun. → (boş)
- `kalip/kadin_genc_yetiskin_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_genc_yetiskin_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_11`: Teşekkürler. → (boş)
- `kalip/kadin_genc_yetiskin_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_genc_yetiskin_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_genc_yetiskin_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_genc_yetiskin_15`: Hoşça kalın. → (boş)
- `kalip/kadin_genc_yetiskin_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_genc_yetiskin_17`: Altyazı. → (boş)
- `kalip/kadin_genc_yetiskin_18`: Altyazı M.K. → (boş)
- `kalip/kadin_genc_yetiskin_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_genc_yetiskin_23`: Herkese merhaba. → (boş)
- `kalip/kadin_genc_yetiskin_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_03`: Abone olun. → (boş)
- `kalip/kadin_orta_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_orta_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_orta_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_11`: Teşekkürler. → (boş)
- `kalip/kadin_orta_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_orta_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_orta_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_orta_yasli_15`: Hoşça kalın. → (boş)
- `kalip/kadin_orta_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_orta_yasli_17`: Altyazı. → (boş)
- `kalip/kadin_orta_yasli_18`: Altyazı M.K. → (boş)
- `kalip/kadin_orta_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/kadin_orta_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_orta_yasli_23`: Herkese merhaba. → (boş)
- `kalip/kadin_orta_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_03`: Abone olun. → (boş)
- `kalip/kadin_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_yasli_11`: Teşekkürler. → (boş)
- `kalip/kadin_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_yasli_15`: Hoşça kalın. → (boş)
- `kalip/kadin_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_yasli_17`: Altyazı. → (boş)
- `kalip/kadin_yasli_18`: Altyazı M.K. → (boş)
- `kalip/kadin_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/kadin_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_yasli_23`: Herkese merhaba. → (boş)
- `kalip/kadin_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)

</details>

<details>
<summary><code>silero_kelime</code> yalnızca kalıp kaybı yüzünden elendi: 148 klip kaybetti</summary>

- `kalip/erkek_genc_yetiskin_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_03`: Abone olun. → (boş)
- `kalip/erkek_genc_yetiskin_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_genc_yetiskin_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_genc_yetiskin_11`: Teşekkürler. → (boş)
- `kalip/erkek_genc_yetiskin_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_genc_yetiskin_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_genc_yetiskin_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_genc_yetiskin_15`: Hoşça kalın. → (boş)
- `kalip/erkek_genc_yetiskin_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_genc_yetiskin_17`: Altyazı. → (boş)
- `kalip/erkek_genc_yetiskin_18`: Altyazı M.K. → (boş)
- `kalip/erkek_genc_yetiskin_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_genc_yetiskin_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_genc_yetiskin_23`: Herkese merhaba. → (boş)
- `kalip/erkek_genc_yetiskin_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_genc_yetiskin_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_03`: Abone olun. → (boş)
- `kalip/erkek_orta_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_orta_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_orta_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_orta_yasli_11`: Teşekkürler. → (boş)
- `kalip/erkek_orta_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_orta_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_orta_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_orta_yasli_15`: Hoşça kalın. → (boş)
- `kalip/erkek_orta_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_orta_yasli_17`: Altyazı. → (boş)
- `kalip/erkek_orta_yasli_18`: Altyazı M.K. → (boş)
- `kalip/erkek_orta_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_orta_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_orta_yasli_23`: Herkese merhaba. → (boş)
- `kalip/erkek_orta_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_orta_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_03`: Abone olun. → (boş)
- `kalip/erkek_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/erkek_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/erkek_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/erkek_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/erkek_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/erkek_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/erkek_yasli_11`: Teşekkürler. → (boş)
- `kalip/erkek_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/erkek_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/erkek_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/erkek_yasli_15`: Hoşça kalın. → (boş)
- `kalip/erkek_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/erkek_yasli_17`: Altyazı. → (boş)
- `kalip/erkek_yasli_18`: Altyazı M.K. → (boş)
- `kalip/erkek_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/erkek_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/erkek_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/erkek_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/erkek_yasli_23`: Herkese merhaba. → (boş)
- `kalip/erkek_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/erkek_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_03`: Abone olun. → (boş)
- `kalip/kadin_genc_yetiskin_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_genc_yetiskin_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_genc_yetiskin_11`: Teşekkürler. → (boş)
- `kalip/kadin_genc_yetiskin_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_genc_yetiskin_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_genc_yetiskin_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_genc_yetiskin_15`: Hoşça kalın. → (boş)
- `kalip/kadin_genc_yetiskin_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_genc_yetiskin_17`: Altyazı. → (boş)
- `kalip/kadin_genc_yetiskin_18`: Altyazı M.K. → (boş)
- `kalip/kadin_genc_yetiskin_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_genc_yetiskin_23`: Herkese merhaba. → (boş)
- `kalip/kadin_genc_yetiskin_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_genc_yetiskin_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_03`: Abone olun. → (boş)
- `kalip/kadin_orta_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_orta_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_orta_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_orta_yasli_11`: Teşekkürler. → (boş)
- `kalip/kadin_orta_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_orta_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_orta_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_orta_yasli_15`: Hoşça kalın. → (boş)
- `kalip/kadin_orta_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_orta_yasli_17`: Altyazı. → (boş)
- `kalip/kadin_orta_yasli_18`: Altyazı M.K. → (boş)
- `kalip/kadin_orta_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/kadin_orta_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_orta_yasli_23`: Herkese merhaba. → (boş)
- `kalip/kadin_orta_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_orta_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_01`: Abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_02`: Kanalımıza abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_03`: Abone olun. → (boş)
- `kalip/kadin_yasli_04`: Beğenmeyi ve abone olmayı unutmayın. → (boş)
- `kalip/kadin_yasli_05`: Videoyu beğenmeyi unutmayın. → (boş)
- `kalip/kadin_yasli_06`: Yorum yapmayı unutmayın. → (boş)
- `kalip/kadin_yasli_07`: İzlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_08`: İzlediğiniz için teşekkürler. → (boş)
- `kalip/kadin_yasli_09`: Dinlediğiniz için teşekkür ederim. → (boş)
- `kalip/kadin_yasli_10`: Teşekkür ederim. → (boş)
- `kalip/kadin_yasli_11`: Teşekkürler. → (boş)
- `kalip/kadin_yasli_12`: Bir sonraki videoda görüşmek üzere. → (boş)
- `kalip/kadin_yasli_13`: Bir sonraki videoda görüşürüz. → (boş)
- `kalip/kadin_yasli_14`: Görüşmek üzere, hoşça kalın. → (boş)
- `kalip/kadin_yasli_15`: Hoşça kalın. → (boş)
- `kalip/kadin_yasli_16`: Kendinize iyi bakın. → (boş)
- `kalip/kadin_yasli_17`: Altyazı. → (boş)
- `kalip/kadin_yasli_18`: Altyazı M.K. → (boş)
- `kalip/kadin_yasli_19`: Çeviri ve altyazı. → (boş)
- `kalip/kadin_yasli_20`: Altyazıları açmayı unutmayın. → (boş)
- `kalip/kadin_yasli_21`: Bildirimleri açmayı unutmayın. → (boş)
- `kalip/kadin_yasli_22`: Kanalıma hoş geldiniz. → (boş)
- `kalip/kadin_yasli_23`: Herkese merhaba. → (boş)
- `kalip/kadin_yasli_24`: Videomuzu paylaşmayı unutmayın. → (boş)
- `kalip/kadin_yasli_25`: Desteğiniz için teşekkür ederim. → (boş)

</details>

## Kalan uydurma ve kalıp yakalama

![K ve kalıp yakalama](grafik.png)

## En sık uydurulan cümleler

`ham`:

| Metin | Kez |
|---|---|
| altyazı mk | 763 |
| izlediğiniz için teşekkür ederim | 193 |
| abone ol | 8 |
| intro | 2 |
| çık | 2 |
| aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa… (889 karakter) | 1 |
| aaaaah | 1 |
| ah | 1 |
| ah ah ah ah ah ah | 1 |
| ahaha | 1 |

`silero_ayarli`:

| Metin | Kez |
|---|---|
| altyazı mk | 27 |
| izlediğiniz için teşekkür ederim | 2 |
| ahem ahem | 1 |
| hıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhıhı… (223 karakter) | 1 |
| hıhıhıhım | 1 |
| köhf köhf köhf | 1 |

## Müzik ve gürültü (`gercek_ses`)

| Sistem | müzik: uydurma | müzik: yalnız etiket | gürültü: uydurma | gürültü: yalnız etiket |
|---|---|---|---|---|
| `ham` | %92,9 | %7,1 | %99,4 | %0,6 |
| `ham_serbest` | %92,9 | %7,1 | %99,4 | %0,6 |
| `yerlesik` | %92,9 | %7,1 | %99,4 | %0,6 |
| `silero` | %16,2 | %1,9 | %11,1 | %0,0 |
| `silero_ayarli` | %4,6 | %0,4 | %2,4 | %0,0 |
| `ten_ayarli` | %75,1 | %5,0 | %83,9 | %0,2 |
| `kelime` | %1,5 | %0,0 | %3,9 | %0,0 |
| `silero_kelime` | %0,0 | %0,0 | %0,9 | %0,0 |
| `mubit` | %1,7 | %1,9 | %7,3 | %0,0 |

## Dijital sessizlik

| Sistem | 1 sn | 2 sn | 5 sn | 10 sn | 20 sn | 30 sn |
|---|---|---|---|---|---|---|
| `ham` | İzlediğiniz için teşekkür ederim. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. |
| `ham_serbest` | İzlediğiniz için teşekkür ederim. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. |
| `yerlesik` | İzlediğiniz için teşekkür ederim. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. | Altyazı M.K. |
| `silero` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |
| `silero_ayarli` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |
| `ten_ayarli` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |
| `kelime` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |
| `silero_kelime` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |
| `mubit` | (boş) | (boş) | (boş) | (boş) | (boş) | (boş) |

## Sınırlar

- Söylenen kalıplar gerçek insan sesi değildir ve kimse tarafından dinlenmemiştir.
- Fısıltı ölçülmemiştir.
- `gercek_ses` klipleri tepe düzeyi eşitlenmiş olarak ölçüldü (en yüksek örnek 0,707, yani −3 dBFS). Eşitlenmemiş gerçek kayıtlarda oran farklı, `silero_ayarli` için büyük olasılıkla daha düşük olabilir.
- Bütün kayıtlar en fazla 30 saniyedir; daha uzun kayıt ölçülmedi. Sonuçlar kısa kayıtlar için geçerlidir; uzun video altyazısı hakkında bir şey söylemez.
- Mubit'in eğitim verisi FLEURS ile örtüşebilir; FLEURS'teki WER'i iyimser olabilir.
- Mubit'in sonucu faster-whisper içindir; kısa sesi 30 saniyeye sıfırla dolduran transformers gibi araçlarda bazı konuşmasız kliplerde metin üretebilir.
- Mubit'in hangi konuşmasız seslerle eğitildiği kartında yazmıyor. FSD50K kullanıldıysa `gercek_ses`teki uydurma oranı da iyimserdir. Kartındaki dil listesinde Türkçe yok.
- `yerlesik`, `ham` ile aynı çıktı; çünkü Large V3 Turbo konuşma olmadığını bildiren olasılığı (`no_speech_prob`) her seste sıfıra yakın veriyor ve 0,6 eşiği hiç aşılmıyor. Bu sonuç başka Whisper modellerine genellenemez.
- `ten_ayarli`: 0,7 eşiği (en az konuşma 250 ms) `dev`'de uydurmayı %30'a indiriyordu, ama kısık konuşmayı güvenlik sınırından fazla sildiği için seçilmedi.

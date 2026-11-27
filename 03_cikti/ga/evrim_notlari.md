# Evrim koşuları: izlem notları

Her evrim (GA koşusu) 5 nesilde bir izlenir: en iyi 10 tasarım (genel PI), baskın özellikler, kısıt ihlali, gen yayılımı.
Yanlış ilerleme görülürse koşu kaydedilip durdurulur, neden ve düzeltme yazılır, düzeltilmiş modelle yeni evrim başlatılır.
Ortak kurulum (aksi yazılmadıkça): 100 üye, göç yok, 0. nesil tamamen rastgele (LHS, tohum 21) ve Chupito'suz, kalibre
model (Ncrit 5, ΔC_D0 0.008, η 0.4, P_av 6 W), uyarlamalı kesitler, A–B dihedral geçişleri, C_lβ ∈ [−0.15, 0).

## temel_tarama_1 — DURDURULDU (16. nesil), yanlış ilerleme

- Kurulum: 100 × 100 planlandı; ε-kısıt seçimi, ε0 = 0. nesil ihlallerinin %20'liği (sınırsız), koşunun %50'sinde sıfır.
- Gözlem: 0. nesilde ihlal medyanı 3.38 olduğundan ε0 ≈ 1 çıktı. 1. nesilde 1 geçerli tasarım bulundu; sonra nüfus ihlal
  medyanı 0.6–0.8'de takıldı, 16. nesilde nüfusta 0 geçerli (1700 değerlendirmede toplam 2 geçerli).
- Neden: ε çok gevşek. İhlali ε altındaki tasarımlar seçimde uygun sayıldığından GA performans için kısıtları kalıcı olarak
  gevşetti: 12–16. nesillerde elenmeler C_nβ < 0.03 (429), iç hacim (329), üst kuyruk AR > 2 (241), C_lβ < −0.15 (118).
  Yani küçük/ince kuyruk ve ince gövdeyle sürükleme kazanıp yön kararlılığından ve hacimden ödün verdi.
- Düzeltme (temel_tarama_2): ε0 en çok 0.1 (EPS_MAX), ε koşunun %20'sinde sıfır (EPS_ORAN 0.2); ε0 kontrol noktasına
  yazılır, ε ve nüfusun ihlal medyanı her nesil günlüğe basılır.

## temel_tarama_2 — DURDURULDU (5. nesil), erken yakınsama (tek ata)

- Kurulum: ε0 ≤ 0.1, koşunun %20'sinde sıfır; aynı rastgele başlangıç (tohum 21).
- Olumlu: ε doğru çalıştı. 5. nesilde nüfusun 38'i geçerli, ihlal medyanı 0.009 (temel_tarama_1'de 16. nesilde 0 geçerli).
- Sorun: nüfus tek aileye çöktü; gen yayılımı 0.026 (düzgün dağılım 0.29). En iyi 10'un hepsi 1. nesilde bulunan ilk
  uygun atanın soyundan: ileri ok (Λo −5…−14°), martı (+14/−2/+9°), 43° kıvrım, 140–150 mm üst kuyruk. Aile sınırlara
  dayandı (üst kuyruk 150 mm, ilk panel dihedralı 15°, kırılma burulması 3°): ileri okta C_nβ için kuyruğu en büyüğe
  zorluyor. Performans Chupito'nun çok gerisinde (en iyi genel PI 0.41, Chupito 0.55).
- Neden: göçsüz ve rastgele başlangıçta kısıtlı baskınlık (ε ile bile) ilk uygun soyun geri kalan her şeyin üstüne
  çıkmasına yol açıyor; kalabalık mesafesi yalnız aynı cephe içinde çalıştığından çeşitliliği korumaya yetmiyor.
- Düzeltme (temel_tarama_3): çeşitlilik rezervi. Her nesilde nüfusun %30'u, seçilenlerden gen uzayında en uzak
  tasarımlara ayrılır (uygun olmasalar da); çocukların %30'u rezerv ebeveynlerden üretilir (yoksa turnuvada hep kaybeder).

## temel_tarama_3 — çeşitlilik rezervi %30

- 5. nesil: 15 geçerli, ihlal medyanı 0.27 (rezerv uygunsuz kaşifler taşıdığı için yüksek; beklenen). Nüfusun gen yayılımı
  0.273 (rezerv çalışıyor; temel_tarama_2'de 0.026), ama geçerlilerin yayılımı 0.019: geçerliler hâlâ ilk uygun atanın
  ailesi (Λo −11…−15°, Γ1 +14°, kıvrım ~43°, üst kuyruk ~144 mm; en iyi genel PI 0.40). Karar: henüz erken; rezervdeki
  kaşiflerin kendi uygun bölgelerini bulması birkaç nesil ister ve ε 20. nesle kadar etkin. 10–15. nesilde geçerliler
  hâlâ tek aileyse ikinci düzeltme: uygunluğa nişleme (geçerliler arasında gen uzayı kümelerine kontenjan).
- 10. nesil — DURDURULDU: 45 geçerli, nüfus yayılımı 0.243 ama geçerlilerin yayılımı 0.031; hepsi hâlâ ilk atanın ailesi
  (Λo −6…−14°, Γ1 13–15° sınırda, kıvrım 40–48°, üst kuyruk 129–148 mm). En iyi genel PI 0.40 → 0.445, yavaş.
  Neden: rezervdeki kaşifler uygun bölgeye ulaşamadan uygun aile seçimin %70'ini dolduruyor.
- Düzeltme (temel_tarama_4): temizleme ile nişleme (Pétrowski): sıralı adaylarda gen uzayında σ = 0.6 yarıçaplı her nişte
  en çok 15 tasarım; fazlası yalnız yer kalırsa alınır. Rezerv (%30) sürüyor.

## temel_tarama_4 — rezerv %30 + temizleme (σ 0.6, nişte ≤ 15)

- 5. nesil: 8 geçerli (birikimli 11), hepsi tek nişte (ilk atanın ailesi, Λo −11…−13°); nişleme bu aileyi sınırladı
  (temel_tarama_2'de 5. nesilde 38'di), nüfus yayılımı 0.282. Başka niş henüz uygun değil; 10–15. nesle kadar bekle.
- 9. nesilde ~4.5 saat TAKILDI (altyapı hatası, algoritma değil): bazı tasarımlarda AVL hata istemine düşüp girdi bekliyor,
  zaman aşımı 120–240 s olduğundan bir nesil en yavaş tasarımı saatlerce bekledi (8. nesle kadar ~110 s/nesil).
  Düzeltme: AVL zaman aşımı 30 s (AVL_ZAMAN); takılan tasarım hata olarak geçersiz sayılır. Koşu 8. neslin kontrol
  noktasından --devam ile sürdürüldü (aynı evrim).
- 10. nesil — DURDURULDU (kullanıcı gözlemi: "hep yassı gövde, yeterince karma yok; dihedral dağılımı da aynı"):
  birikimli 54 geçerli, 3 niş; nişleme iki yeni aile çıkardı (geri oklu büyük alan, genel PI 0.52; yüksek AR, menzil
  145 km) ama geçerlilerin çoğu ilk atanın kopyası: y_k 111–114, x_k 275–278, p 3.73–3.75, c0 493–499 (çeyrekler arası),
  Γ1 çoğunda +14°. Kök neden: rastgele başlangıçta GA ilk bulduğu uygun noktayı iyileştiriyor, başka uygun bölge aramıyor.
- Düzeltme (temel_tarama_5): iki fazlı evrim. Faz A (ilk 15 nesil) keşif: performansa bakılmaz, uygun/uygunluğa yakın
  tasarımlar arasında seçimi yalnız gen uzaklığı belirler → farklı uygun aileler. Faz B performans; nişte ≤ 10 (15'ten).

## temel_tarama_5 — İPTAL (0. nesilden sonra)

- İki fazlı evrim (ilk 15 nesil keşif) ile başlatıldı; kullanıcı keşif fazını istemedi, 1. nesil bitmeden durduruldu.

## temel_tarama_6 — modül çaprazlaması + blok mutasyonu (keşif fazı yok)

- Gerekçe (kullanıcı: "nesiller arası genlerin yeniden dağılımı ile ilgili ayarları değiştir"): eski SBX genleri ebeveynlerin
  arasına koyuyor, ebeveynler arasında gen alışverişi yapmıyordu (η 15 çocukları ebeveynlere çok yakın tutar); aynı
  aileden ebeveynler aynı gövdeyi/dihedralı üretti. Yeni: genler 6 yapı bloğunda (gövde, dış kanat, burulma, dihedral
  dağılımı, üst kuyruk, alt kuyruk); çocuk her bloğu bütün olarak bir ebeveynden alır, blok içinde SBX η 10; polinom
  mutasyon η 10; çocukların %10'unda rastgele bir blok tümden yeniden örneklenir. Rezerv (%30), temizleme (nişte ≤ 10),
  ε-kısıt sürüyor; aynı rastgele başlangıç (tohum 21).
- 5. nesil: 3 geçerli ama 3 ayrı nişte ve hiçbiri eski ilk ata ailesi değil (o aile y_k ~112, x_k ~277): ikisi dar gövdeli
  (y_k 54, x_k ~180, c0 570–590, Λo +27°, Γ1 +13°, kıvrım yok; 115 dk, V_s 11.2), biri y_k 86, x_k 258, Λo +34°, Γ1 −6°,
  kıvrım 60°. İhlal medyanı 0.50 (temel_tarama_4'te 0.46): blok aktarımı daha çok uygunsuz çocuk üretiyor ama arama
  farklı gövdelere açıldı. Karar: devam; 10. nesilde geçerli sayısı ve niş sayısına bak.
- 10. nesil — İYİ GİDİYOR: 52 geçerli (birikimli 54), 44 ayrı niş, geçerlilerin gen yayılımı 0.227 (temel_tarama_3–4'te
  0.03). Gövdeler çeşitli: y_k 50–118 (dar ve geniş), x_k 172–280, c0 479–593; dihedral dağılımı da: Γ1 −14…+15°
  (anhedral ve martı birlikte), kıvrım −5…60°. En iyi genel PI 0.514 (Chupito 0.55), en iyi süre 144 dk, menzil 138 km
  (Chupito'yu geçiyor), V_s 10.8, R_min 12.6. Dikkat: Λo çoğunlukla +28…35°, üst sınır 35°'e dayanıyor; geri ok hem CG'yi
  hem C_nβ'yi kolaylaştırıyor. Sınıra dayanma sürerse aralığın açılması tartışılabilir. Karar: devam.
- 11. nesil ~15.5 saat sürdü (diğerleri ~100 s): takılma değil (AVL zaman aşımı 30 s), büyük olasılıkla bilgisayar uykuya
  geçti; koşu uyanınca kaldığı yerden sürdü, kayıp yok.
- 15. nesil: 69 geçerli, nüfusta geçerlilerin yayılımı 0.203 (çeşitlilik korunuyor). En iyi genel PI 0.553 — ilk kez
  Chupito'yu (0.550) geçti: Λo +34°, Γ −6/+2/−12° (anhedral) + 60° kıvrım, küçük üst kuyruk (108 mm), GOE683 kök;
  137.9 dk, 122.8 km, V_s 11.66, R_min 14.69. En iyi 10: 7 martı, 2 ters martı, 1 anhedral; hepsinde üst kuyruk, 8'inde
  ≥ 25° kıvrım. Sınıra dayanan: Λo üst sınırda (35°). Mühendislik: geri ok nötr noktayı geri atıp bataryayla dengelemeyi ve
  kuyruk/kıvrım moment kolunu kolaylaştırıyor; uçan kanatlarda 25–35° olağan. Aralığın (−15…+35°) açılması bir sonraki
  evrimde değerlendirilebilir (ekip kararı); bu evrim sürdürülüyor.
- 20. nesil: 70 geçerli, ε = 0 (artık kesin Deb kuralı). Süre/menzil sıçraması (147 → 164 dk, 143 → 165 km) incelendi —
  model açığı DEĞİL, fiziksel olarak tutarlı bir ödünleşim: 16. nesilde küçük alanlı (0.098–0.112 m²), yüksek AR'li
  (5.6–6.4), hafif (987–1032 g; yapı kütlesi alanla orantılı), dar gövdeli (y_k 40, alt sınır) ve uzun köklü (c0 570)
  tasarımlar; (L/D)max 14.1–14.6 (Chupito 12.7), seyir 36–38 W. Bedeli stall hızı: V_s 13.9–15.8 m/s, kanat yükü
  ~90–100 g/dm² → genel PI'da öne geçmiyorlar (dönüş ve irtifa terimleri). C_nβ 0.07–0.11, C_lβ −0.04/−0.10, SM %5–8:
  kısıtlar içinde. Sınıra dayanan: y_k alt sınırda (40), Λo üst sınırda (35). Karar: devam.
- 24. nesilde DURDURULDU (kullanıcı: "hâlâ yeterince karma geometri yok, 15. turdan beri çok benzer"): ölçüm doğruladı —
  geçerlilerin yayılımı 0.22 (15. nesil) → 0.17 (23.), niş 30–38 → 25–27, en iyi 10'un yayılımı 0.17 → 0.12. Neden:
  ε 20. nesilde sıfırlandı, seçim performansa döndü; nişte 10 üye en iyi birkaç ailenin nüfusu doldurmasına yetiyor.
  En iyi genel PI 0.592 (Chupito 0.550).

## temel_tarama_7 — temel_tarama_6'nın 24. nesil nüfusundan sürdürme; daha sıkı nişleme

- Aynı evrimin kendi nüfusundan devam (dışarıdan havuz değil), kayıtlar ayrı. Değişen ayarlar: nişte en çok 5 üye
  (10'dan), niş yarıçapı σ 0.8 (0.6'dan), blok mutasyonu %20 (%10'dan). Diğerleri aynı (modül çaprazlaması, η 10,
  rezerv %30, ε = 0).
- 30. nesil: 70 geçerli (nüfus), nesilde değerlendirilen geçerlilerin yayılımı 0.136 (25.) → 0.161 (28.–30.), niş 26 → 28–31,
  en iyi 10'un yayılımı 0.10 → 0.136: daha sıkı nişleme çeşitliliği geri getirmeye başladı. En iyi genel PI 0.617–0.618
  (Chupito 0.550); en iyi süre 170 dk, menzil 165 km, V_s 9.61 m/s, R_min 9.98 m. Karar: devam.
- 35. nesil (ayrıntılı): en iyi genel PI 0.645 (Chupito 0.550, +%17). Senaryo en iyileri Chupito'yu geçiyor ve fiziksel
  olarak farklı tasarımlar: süre/menzil → küçük, yüksek AR'li, hafif kanat (S 0.099 m², AR 6.3, 985 g; 173 dk, 165 km,
  V_s 13.9); dönüş → büyük, düşük AR'li (S 0.219, AR 2.9, 1404 g; V_s 9.4, R_min 9.6); irtifa ve genel → arada (S 0.125,
  AR 5.0, ~1075 g; ~156 dk, ~145 km, V_s 11.5–11.7). En iyi 10 (genel) tek konsepte toplandı: GOE683 kök, martı (Γ1
  +12…15°, A'da −8°), Λo 35°, y_k 40, AR 5.0, elevon ≈ 0°, seyir ~40 W — bu, optimumun etrafındaki sömürü; nüfusta 26 niş
  sürüyor. DİKKAT: dört gen sınırda — y_k alt (40), Λo üst (35°), y_t üst (0.9), A'daki dihedral değişimi alt (−20°):
  optimum muhtemelen aralık dışında. Öneri: aralıkları gözden geçirip son ayarlarla temiz evrim (temel_tarama_8).
- 40. nesilde DURDURULDU (kullanıcı: 0'dan temiz koşu). Son durum: en iyi genel PI ~0.645, süre 173 dk, menzil 172 km,
  V_s 9.19, R_min 9.14; dört gen sınırda.

## temel_tarama_8 — 0'dan temiz koşu (yeni tohum 37), son ayarlar

- Kurulum: 100 × 100, göç yok, Chupito'suz tamamen rastgele 0. nesil (yeni tohum: önceki evrimlerle aynı başlangıç yok),
  modül çaprazlaması, SBX/mutasyon η 10, blok mutasyonu %20, temizleme (nişte ≤ 5, σ 0.8), rezerv %30, ε-kısıt
  (ε0 ≤ 0.1, 20. nesilde sıfır), C_lβ ∈ [−0.15, 0), AVL zaman aşımı 30 s. Gen aralıkları değiştirilmedi.
- Ayrıca izlenecek (kullanıcı): öne oklu tasarımlar (Λo < 0) ne zaman çıkıyor, geçerli oluyor mu, ne zaman tükeniyor.
- 5. nesil: 17 geçerli (birikimli 17), 13 ayrı niş (σ 0.8), geçerlilerin yayılımı 0.211; ilk geçerli (3. nesil) soyunun
  payı %12 → tek ataya yığılma yok. Öne ok: 0. nesilde 30, 1–5. nesillerde 15–25 değerlendirildi, hiçbiri geçerli değil;
  en küçük ihlal 2.0 → 0.35 (3. nesil) → 0.71; nüfusta 13 öne oklu (rezerv ve kalabalık mesafesi tutuyor). En iyiler:
  142 dk, 137 km, V_s 11.6, R_min 14.5.
- 10. nesil: 62 geçerli (birikimli 132), 72 niş, yayılım 0.211 (yığılma yok). En iyi genel PI 0.542 (Chupito 0.550).
  Öne ok: nesil başına 20 → 11 değerlendirme, hiçbiri geçerli değil, en küçük ihlal 0.52 (6.) → 2.0–2.2 (8.–10.):
  uygunluktan uzaklaşıyorlar; nüfusta 12 (rezerv tutuyor) ama gelişmiyorlar. Bu tohumda geçerliler farklı bir yöne gitti:
  Λo 9–35° (medyan 18°, temel_tarama_6/7'de ~35°), ilk dış panel dihedralı çoğunlukla anhedral (medyan −11°;
  temel_tarama_6/7'de martı +12…15°), y_k 40–103. Tohuma bağlılık: farklı başlangıç farklı aileye götürüyor — son sonuç
  için birkaç tohum gerekli.
- 14. nesilde DURDURULDU (kullanıcı: şartları gevşet + tırmanma ekle, 0'dan başla). Son: 67 geçerli, en iyi 150 dk,
  140 km, V_s 10.8, R_min 12.5; öne oklu hiç geçerli olmadı (öne oklu tasarımların %72'si yalnız/çoğunlukla CG şartına
  takıldı: öne ok nötr noktayı öne çekiyor, 145 mm'lik batarya ince burna giremiyor, balast yok).

## temel_tarama_9 — gevşetilmiş yerleşim + tırmanma çıktıları, 0'dan (tohum 53)

- Gevşetme (kullanıcı onayı): batarya paketine enine yerleşim seçeneği (75 × 130 mm; aynı 6 hücre, burna daha çok
  girer; her tasarımda CG aralığını en çok genişleten kullanılır), yuva boşluk payı 5 → 3 mm, statik marj alt sınırı
  %5 → %4. Balast yasağı ve diğer kısıtlar aynı.
- Tırmanma (kullanıcı: "sürekli yukarı bakar halde uçtuğu senaryo değerlendirildi mi?" — hayır, yalnız düz seyir ve 3g
  dönüş vardı): sürdürülebilir tırmanma gücünde (150 W elektrik, η 0.45) en büyük tırmanma hızı ve açısı, 1000 m
  tırmanma süresi ve enerjisi. Tam gaz (450 W) denendi: Chupito 18 m/s, 90° (dikine) ve tavan 15 km çıktı — küçük açı
  formülü ve pervane/irtifa modeli olmadığından anlamsız; tavan çıkarıldı. Chupito (150 W): 4.46 m/s, 19°, 1000 m'ye
  224 s, 9.3 Wh. Şimdilik çıktı (PI'ya ve GA amaçlarına girmedi).
- 5. nesil: 17 geçerli, 15 niş, yayılım 0.221. ÖNE OK: 156 öne oklu değerlendirmeden 2'si GEÇERLİ (gevşetme işe yaradı);
  öne oklularda CG elenmesi %72 → %59, ikinci neden C_nβ (30). Tırmanma (150 W) geçerlilerde 3.9 m/s medyan, en çok 4.9.
- 10. nesil: 64 geçerli (birikimli 138), 87 niş, yayılım 0.225 (yığılma yok). En iyi genel PI 0.478 (Chupito 0.55; bu
  tohumda temel_tarama_8'in 10. neslinden 0.542 daha yavaş). ÖNE OK: birikimli 17 geçerli (5.–10. nesillerde her nesil
  2–4), nüfusta 22 öne oklu; ama hepsi çok hafif (Λo −5…0°), en iyi öne oklu genel PI 0.428. Öne ok artık yaşayabiliyor
  ama belirgin öne oka (Chupito −8.7°) gitmedi: daha çok öne ok CG ve C_nβ'yi zorlaştırıyor.
- 11. nesil ~20 dk sürdü (bilgisayar uykusu; zaman aşımı yok). Uygulamada bilgisayarı uyanık tutma açıldı (oturum
  boşta kalınca bırakır); garantili çözüm kullanıcıda (Windows güç ayarı).
- 15. nesil: birikimli 313 geçerli; en iyi genel PI 0.478 (10.) → 0.555 (Chupito 0.550'yi geçti; temel_tarama_6'da 15.
  nesilde 0.553). ÖNE OK ilerliyor: 47 geçerli öne oklu, en belirgini Λo −12° (Chupito −8.7°'den fazla), en iyi öne oklu
  genel PI 0.428 → 0.511. Gevşetme puanı düşürmedi; 10. nesildeki geri kalış tohum/erken dönem farkıydı.
- 18. nesilde DURDURULDU (yeni ayarlarla temiz koşu için). Son: en iyi genel PI 0.621, öne oklu geçerliler sürüyor.

## temel_tarama_10 — nüfus 200, yakınsama ile durdurma, 0'dan (tohum 61)

- Nüfus 100 → 200. Gerekçe: (1) gen sayısı kuralı 2–10 × 32 gen = 64–320; (2) 4 amaçlı cepheyi temsil için Das–Dennis
  referans noktası 84 (6 bölme) – 165 (8 bölme); (3) nişleme kapasitesi: nişte ≤ 5 ve %30 rezervle 100 üye ~14 niş
  taşır, 20–30 niş için 150–200 gerekir; (4) rastgele 0. nesilde uygun tasarım bulma olasılığı (p ≈ 0.006): N = 100'de
  %45, 200'de %70 (en az bir). Nesil başına süre ~2 katı.
- Durdurma: son 15 nesilde hipervolüm (birikimli geçerli cephe, Chupito'ya normalize, kutu [−2,−2,0.5,0.4]…
  [−0.5,−0.5,1.5,1.5], sabit Monte Carlo örnekleri) %0.5'ten ve her senaryonun en iyi PI'sı 0.01'den az arttıysa durur;
  üst sınır 100 nesil. PI eşiği modelin ayırt etme belirsizliğinin (süre ~%3, menzil ~%2) altında.
- Diğer ayarlar temel_tarama_9 ile aynı (gevşetilmiş yerleşim, tırmanma çıktıları, modül çaprazlaması, nişleme, rezerv, ε).
- temel_tarama_10: 2. nesil kontrol noktasından 8 işçi ve panosuz (--panosuz) sürdürüldü (kullanıcı: bilgisayarı zorlayabilirsin; 4 fiziksel/8 mantıksal çekirdek, 6 işçiyle yük %96). Sonuçlar değişmez.

### temel_tarama_10 — 5. nesil
- 7 geçerli (2. nesilde 1), ihlal medyanı 2.26 → 0.67, ε 0.056, HV 0.0196. En iyi genel PI 0.512 (Chupito 0.550).
- 7 geçerli tasarımın hepsi farklı ailelerden: 7 ayrı kök profili, 4 farklı önden biçim (polihedral, ters martı, martı, anhedral), S 0.149–0.212, AR 2.9–4.2. Tek bir kurucu ailesine yığılma yok.
- Öne oklu bir tasarım şimdiden geçerli: #6, Λo −15°, büyük alanlı (S 0.212, AR 2.9) ve ağır (1376 g); PI'si düşük (0.350). Diğerlerinde ok +12…+31°.
- Sınıra dayanan gen yok. Yön kararlılığını üst kuyruk sağlıyor (7/7), uç kıvrımı değil.
- Değerlendirme: mantıklı ilerliyor, müdahale gerekmiyor.

### temel_tarama_10 — 10. nesil
- Geçerli 111/200 (birikimli 182), ihlal medyanı 0.000, ε 0.025, HV 0.0423. En iyi genel PI 0.557: Chupito'yu (0.550) ilk kez geçti (süre 148 dk / menzil 138 km, 1093 g, S 0.130, AR 4.8, Λo +16°).
- Seçilim baskısı: en iyi 10'da kuyruk payı yk küçük (54 mm, nüfus 88), Λo yüksek (+32°, nüfus +20°), uç burulma daha negatif (−6.6°), C_L,max ve (L/D)max yüksek. Ucbaş profili s5010'da birleşiyor (8/10); kök ve kırılma profillerinde 3–4 aile var.
- Çeşitlilik: en iyi 10 en az 3 ayrı aileden geliyor (S 0.13 / 0.16 / 0.18 kümeleri). Önden biçim anhedral ×4, polihedral ×4. Uç kıvrımı ≥ 25° 8/10 (5. nesilde 0/7): kıvrım + üst kuyruk birlikte seçiliyor.
- Öne ok: geçerli 182 tasarımın 4'ü (en düşük −15°). En iyi 10'da yok; geri ok seçiliyor.
- SINIRA DAYANAN GEN: d (kırılma geçişinin yarı genişliği) üst sınırda, 45 mm. Daha yumuşak gövde–kanat geçişi isteniyor. Aralığı genişletme kararı ekibe bırakıldı (açık kararlar listesindeki Λo/yk/yt_f/d2 ile birlikte); koşu durdurulmadı.

### temel_tarama_10 — 15. nesil
- Geçerli 134/200 (birikimli 478), ε 0.006 (sıfıra iniyor), HV 0.0511 (10. nesil 0.0423), en iyi genel PI 0.598 (Chupito 0.550, %9 üstün). En iyi tasarım 10. neslin liderinin aynı ailesinden (S 0.128, AR 4.9, Λo +15°, 1088 g), V_s 11.8 / R_min 15.1'e indi: düşük hız tarafında Chupito'yu yakaladı, seyirde (147 dk / 136 km) üstün.
- İki aile öne çıkıyor: (a) küçük, yüksek AR'li ve az oklu tasarımlar (S ≈ 0.13, Λo +15°), seyirde güçlü; (b) orta alanlı, çok oklu tasarımlar (S ≈ 0.16, Λo +35°), düşük hızda ve dönüşte güçlü. Senaryolar cephenin iki ucunu ayrı tutuyor; yığılma yok.
- Seçilim: C_L,max yüksek (0.97, yüzdelik 98), orta kesit burulması negatif (−5°), dış kanatta pozitif dihedral (+6°), önden biçimde düz ya da polihedral (anhedral elendi).
- SINIRA DAYANAN GEN: dihedral1 (gövde bölgesi) üst sınırda, +3°. GA yanal kararlılığı (C_lβ) gövdeden de almak istiyor. Λo +35°'te birkaç tasarım var (tt7'deki gibi). d artık sınırda değil. Aralıkları genişletme kararı yine ekibe bırakıldı; koşu sürüyor.

### temel_tarama_10 — 20. nesil
- Geçerli 140/200 (birikimli 828), ε = 0 (kısıtlar artık tam), HV 0.0581, en iyi genel PI 0.604. Artış yavaşladı (15. nesilde 0.598).
- Genel PI'ya göre en iyi 10'un 9'u seyirci ailesi (S ≈ 0.128, AR ≈ 4.9, Λo +15°, ≈ 1085 g): 150 dk / 140 km, V_s ≈ 12. Bu genel ortalamanın seyir ağırlıklı olmasından geliyor, yığılma değil: arşiv Pareto cephesi 33 tasarım, S 0.116–0.219; son nesilde S 0.117–0.221 (medyan 0.159). Çok oklu düşük hızcı aile (S 0.16, Λo +33°) sürüyor (#9).
- Yeni ve ilginç: dış kanatta A–B arasında +15.6°, B–uçta −12.5° dihedral → kırık "martı" biçimi; uçlarda ise kıvrım 28–38°. İlk 10'da önden biçim çoğunlukla "düz" sınıfında, çünkü sınıflandırıcı ortalamaya bakıyor; kırık dihedral ayrıca incelenmeli.
- SINIRA DAYANAN GEN: yt_f (kırılma konumu) üst sınırda, 0.9: kırılma uca itiliyor. dihedral1 artık sınırda değil. Öne ok: 4 geçerli tasarım, cephede yok.
- Değerlendirme: mantıklı; seyirde verimli olan yüksek AR + az ok + düşük kanat yükü sonucu beklenen. Müdahale yok.

### temel_tarama_10 — 25. nesil
- Geçerli 140/200, HV 0.0647 (20. nesil 0.0581, +%11), en iyi genel PI 0.610 (+0.006). Cephe ilerliyor; genel PI sıralamasının tepesi doyuyor (ilk 10'un hepsi 0.599–0.610).
- En iyi tasarım: S 0.126, AR 5.0, Λo +16°, 1080 g, 151 dk / 137 km, V_s 11.8, R_min 15.0. Tüm amaçlarda Chupito'dan iyi ya da ona eşit; Chupito'ya baskın.
- Yeni: #4, S 0.116, AR 5.4, Λo +32°, 1045 g: en hafif ve en yüksek AR'li tasarım, menzil 142 km. #6 S 0.154 ile düşük hızcı (V_s 10.9, R_min 12.8) genel PI'da 0.601'e çıktı.
- Birleşme: kırılma profili oa213 10/10 (20. nesilde 7/10), ucbaş profili s5010 7/10. Kök profilinde 3 aile.
- SINIRA DAYANAN GENLER: yt_f 0.9 (sürüyor) ve a_h 60 mm (alt kuyruk yüksekliği). Yön kararlılığı için daha büyük alt kuyruk isteniyor.

### temel_tarama_10 — 30. nesil
- HV 0.0774 (25. nesil 0.0647, +%20, bu en büyük sıçrama), en iyi genel PI 0.632 (+0.022). Durgunluk yok.
- Lider değişti: düşük hızcı aile (S 0.152, AR 4.1, Λo +35°, 1167 g): V_s 10.4, R_min 11.6, süre 138 dk ve menzil 125 km ile Chupito düzeyinde. Bu aile seyirde de Chupito'yu yakaladı ve genel ortalamada öne geçti. Seyirci aile #2–#4'te (155 dk / 142 km).
- Uç nokta: #8, S 0.112, AR 5.6, 1032 g: 162 dk / 151 km (Chupito'dan %18 / %19 iyi), V_s 12.7.
- İlk 10 iki aileye eşit dağılmış (düşük hızcı 4, seyirci 6). Sınıra dayanan gen YOK (yt_f ve a_h sınırdan çekildi). Kırılma profili oa213 9/10.

### temel_tarama_10 — 35. nesil
- HV 0.0850 (+%10), en iyi genel PI 0.653 (+0.021). İlerleme sürüyor.
- Lider seyirci aileden: S 0.121, AR 5.1, Λo +27°, 1062 g; 161 dk / 149 km, V_s 11.86, R_min 15.2. Dört amacın hepsinde Chupito'dan iyi (süre +%18, menzil +%17). Alt kuyruğu neredeyse yok (2 mm); yön kararlılığını üst kuyruk (133) ve uç kıvrımı (32°) taşıyor.
- Seyirci aile ilerledikçe AR 5.1–5.3'e ve ok +26–33°'ye kaydı (20. nesilde +15°): yüksek AR'nin uç stall'ını ok + negatif burulma ile dengeliyor. Düşük hızcı aile #5–#6'da duruyor.
- Önden biçim yeniden çeşitlendi: düz ×5, martı ×2, polihedral ×2, anhedral ×1.
- SINIRA DAYANANLAR: p = 1.0 (burun biçim üssü alt sınırı: sivri, doğrusal burun). Bu doğal bir sınır (p < 1 içbükey burun verir), genişletilmemeli. yt_f 0.9'a geri döndü.

### temel_tarama_10 — 40. nesil
- HV 0.0885 (+%4; önceki iki aralıkta +%20 ve +%10), en iyi genel PI 0.653 (35. nesilden beri aynı lider). Yavaşlama başladı; yakınsama penceresi (15 nesil, HV < %0.5, PI < 0.01) sayılmaya başlayabilir.
- İlk 10 sıkıştı (0.643–0.653): 7 seyirci (S ≈ 0.121, AR 5.1, Λo +26–27°) ve 2 düşük hızcı (S ≈ 0.15, Λo +35°; #2 genel PI'da 0.650'ye çıktı: 146 dk, V_s 10.6).
- Profil birleşmesi belirginleşti: kök goe683 9/10, kırılma oa213 10/10. Uç profilleri hâlâ 4 farklı.
- SINIRA DAYANANLAR: yk 40 mm alt sınırda (kuyruk bölgesinin konumu; tt7'de de sınırdaydı) ve yt_f 0.9. Alt kuyruk birkaç tasarımda sıfıra indi (0–2 mm): GA alt kuyruğu gereksiz buluyor.

### temel_tarama_10 — 45. nesil
- HV 0.0937 (+%5.9), en iyi genel PI 0.660 (+0.007): duraklama bitti, yavaş ilerleme sürüyor.
- Lider: S 0.123, AR 5.1, Λo +26°, 1068 g; 160 dk / 145 km, V_s 11.6, R_min 14.5. 35. neslin liderinden süre/menzilde biraz geri ama düşük hızda daha iyi: daha dengeli.
- Ara aile belirdi: #2, S 0.136, AR 4.6, Λo +35°, 1111 g; 153 dk, V_s 11.1, R_min 13.3. İki ailenin arasını dolduruyor (cephe sürekli hale geliyor).
- Profil birleşmesi tam: kök goe683 10/10, kırılma oa213 10/10, ucbaş s5010 9/10. Uçta 4 profil. Kalan çeşitlilik planform, ok, dihedral ve kuyruklarda.
- Sınırdaki genler değişmedi (yk 40, yt_f 0.9).

### temel_tarama_10 — 50. nesil
- HV 0.0982 (+%4.8), en iyi genel PI 0.665 (+0.005). Durma ölçütüne yaklaşmıyor (HV hâlâ nesil başına ~%1 artıyor).
- Cephenin iki ucu birlikte ilerledi:
  - #1, seyirci: S 0.110, AR 5.7, Λo +31°, 1024 g; 167 dk / 154 km (Chupito +%22 / +%22), V_s 12.1.
  - #2, düşük hızcı: S 0.163, AR 3.8, Λo +35°, 1207 g; V_s 9.75, R_min 10.3 (Chupito −%18 / −%33), süre 139 dk ile Chupito düzeyinde.
  Genel PI'da ikisi neredeyse eşit (0.665 / 0.664): cephe dengeli.
- Önden biçim: martı ×5 (ilk kez çoğunluk), polihedral ×3, düz ×2. Martı tipi kanat (kökte yukarı, dışta düz ya da aşağı) yanal kararlılık ile uç verimini birleştiren çözüm olarak seçiliyor.
- Sınırda yalnız yk 40 kaldı; yt_f sınırdan çekildi.

### temel_tarama_10 — 55. nesil
- HV 0.1022 (+%4.1), en iyi genel PI 0.683 (+0.018, 30. nesilden beri en büyük adım).
- Lider ara aileden: S 0.142, AR 4.4, Λo +35°, 1134 g; 149 dk / 133 km, V_s 10.2, R_min 11.3. Chupito'ya göre süre +%9, menzil +%5, V_s −%14, R_min −%26: dört amaçta birden belirgin üstün, en dengeli tasarım. #2 aynı aileden.
- Seyirci uç ilerledi: #4, 168 dk / 156 km, 1028 g.
- Ucbaş profilinde de oa213 öne geçti (6/10): kırılmadan uca oa213 ailesi (oa213/oa212) yerleşiyor.
- DİKKAT: ilk üçün ikisinde Λo = +35° (üst sınır) ve düşük hızcı ailenin hepsi +35°'te. Raporlayıcı medyana baktığı için işaretlemedi. Ok sınırı genişletilirse ara/düşük hız ailesi daha da ilerleyebilir; ekip kararı (açık kararlar listesinde zaten var). p = 1.0 ve yt_f = 0.9 sınırda.

### temel_tarama_10 — 60. nesil
- HV 0.1061 (+%3.8), en iyi genel PI 0.687 (+0.004). İlerleme yavaşlıyor.
- İlk 10'un 7'si ara aile (S 0.129–0.147, AR 4.2–4.9, Λo +34–35°). Lider: S 0.137, AR 4.6, 1114 g; 154 dk / 138 km, V_s 10.5, R_min 12.0; alt kuyruk 0.
- Profil birleşmesi neredeyse tam: goe683 / oa213 / oa213 (9/10) / uçta oa213 (5/10).
- SINIRA DAYANAN DÖRT GEN: Λo +35° (üst), d 45 mm (üst), burulma3 −8° (alt), yk 40 mm (alt). tt7'deki tabloya benziyor. Ara ailenin iyileşmesi büyük olasılıkla ok ve uç burulması sınırlarıyla kesiliyor: optimum arama kutusunun dışında.
- Karar: koşu durdurulmadı. tt10 durma ölçütüyle bitince temel çizgi olarak kaydedilecek. Aralık genişletmesi (Λo, burulma3, d, yk) ekip kararı; onaylanırsa temel_tarama_11 genişletilmiş aralıklarla 0'dan başlatılacak.

- 04:12–07:12 arası bilgisayar uykuya/hazırda bekletmeye geçti (62. nesilde); süreçler korundu, uyanınca koşu kaldığı yerden sürdü. Sonuçlar etkilenmez, yalnız duvar saati süresi uzar.

- 63. nesilde oturum kapanınca koşu da durdu; kontrol noktasından sürdürüldü. Kullanıcı kararı: 100 nesil üst sınırı kaldırıldı, koşu yalnız yakınsama ölçütüyle (15 nesilde HV < %0.5 ve her PI < 0.01) durur. 63. nesilde pencere (48→63): HV +%11.4, PI artışları süre 0.024, menzil 0.025, irtifa 0.010, dönüş 0.006, genel 0.026. Ölçüt henüz sağlanmıyor.

- HATA ve DÜZELTME: üst sınır 1000 nesle çıkarılınca ε programının ufku da 1000 oldu (ε, koşunun %20si = 200. nesilde sıfıra inecekti): 64–65. nesillerde ε yeniden 0.046ya açıldı, geçerli 140 → 134. ga.py: ε ufku (eps_son) kontrol noktasında saklanıyor, --eps_son seçeneği eklendi; koşu 65. nesilden --eps_son 100 ile sürdürüldü (ε = 0). Etkisi 2 nesil, ihlalli tasarımlar Deb kuralıyla yeniden elenir.
- Hız: önbellek isabeti nesil başına 0–1/200. Sürekli genlerde SBX ve mutasyon her çocuğu yeni yapıyor; önbellek yalnız yeniden başlatmada işe yarar. Nesil süresi 282 s (3–10) → 250 s (50–63): hafif düşüş, sebebi tuhaf geometrilerin (AVL zaman aşımı) azalması.
- GERİ SARMA (kullanıcı kararı: "100 nesil fikrine dönelim, hatanın başladığı yerden geri alalım"): 64–66. nesiller (ε hatası) silindi. 63. nesil kontrol noktası saklanmadığı ve kod değiştiği için tohumla yeniden koşma tutmadı (0. nesil 0 yerine 4 geçerli). Bu yüzden 63. nesil nüfusu CSV kaydından kuruldu: her neslin çocukları ve deterministik çevresel seçim (sec_hayatta, temizleme, rezerv) 0'dan yeniden uygulandı. Doğrulama: 63. nesilde 140, 65. nesilde 134 geçerli (logla aynı); 66. nesil kontrol noktasıyla 188/199 ortak (fark: CSV genleri 4 ondalığa yuvarlı). Rastgele üreteç durumu 66. nesil kontrol noktasından alındı, yani 63 sonrası orijinalden farklı bir rastgele yol. Hatalı dosyalar 03_cikti/ga/hatali_66/ altında. Koşu 63 → 100, ε = 0.
- Önlem: ga.py artık her 5 nesilde kontrol noktasının yedeğini 03_cikti/ga/yedek_<ad>/durum_<g>.json olarak saklıyor.

### temel_tarama_10 — 100. nesil (koşu sonu)
- Koşu 100. nesilde üst sınırla bitti (63 → 100 geri sarılmış yoldan; 63–100 arası 8470 s, ~229 s/nesil). Birikimli 5227 geçerli tasarım, son nüfusta 140/200 geçerli, ε = 0.
- HV 0.1182 (63: 0.1076, +%9.9), en iyi genel PI 0.701 (Chupito 0.550, +%27).
- Yakınsama ölçütü SAĞLANMADI: 85→100 penceresinde HV +%2.8 (ölçüt < %0.5), süre PI +0.016, menzil PI +0.017 (ölçüt < 0.01); irtifa +0.001, dönüş 0, genel +0.002. Genel PI doymuş, uçlar (seyirci) hâlâ yavaşça ilerliyor.
- Senaryo liderleri (PI, 63 → 100): süre 0.979 → 1.008, menzil 0.982 → 1.013 (ikisinde de 97. nesil seyircisi: 173 dk / 161 km, S 0.105, AR 5.9, 1006 g), irtifa 0.932 → 0.947 (V_s 10.22), dönüş 0.070 (58. nesilden beri değişmedi; R_min 8.80, V_s 9.02).
- Genel lider (94. nesil): S 0.130, AR 4.8, Λo +34°, 1092 g; 157 dk / 143 km, V_s 10.59, R_min 12.13. Chupito'ya göre süre +%15, menzil +%13, V_s −%11, R_min −%21. İlk 10'un 8'i ara aile (S 0.130–0.141, Λo +34–35°), 2'si seyirci.
- Profiller: goe683 / oa213 / oa213 tam birleşti; uç profili hâlâ dağınık (e174, s5020, oa213, s3010).
- Önden biçim: martı ×8, düz ×2 (kırılma–A dihedrali ~+13°, kökte −2°).
- SINIRA DAYANAN GENLER: yk 40 (alt), Λo +35 (üst), d 45 (üst), u_lam 0.3 (alt), a_h 0 (alt), a_ok 50 (üst). 60. nesildeki tablo genişledi: optimum arama kutusunun dışında. tt11 aralık genişletmesi önerisi geçerli (ekip kararı).
- Rapor: izleme_temel_tarama_10/nesil_100.{txt,png}.

## deney1 — kısıt kuralı karşılaştırması (2026-11-05, 19:06'da başladı)
- Soru: 64–65. nesillerde kazara açılan ε (0.046) iki nesilde genel PI'yı 0.689 → 0.695 taşıdı (temiz yol 0.695'i 82. nesilde geçti). Kuralı ara ara bozmak durgunluğu kırıyor mu?
- Kurulum: temel_tarama_10'un 100. nesil kontrol noktasından 15 nesillik dallar (101–115), tt10 ile aynı ayarlar, --durmasiz. Dallar sırayla:
  - deb (kontrol): kesin Deb kuralı
  - nabiz: her 5 nesilde 2 nesil ε = 0.046 (101–102, 106–107, 111–112)
  - idea: nüfusun %20'si ihlali ≤ 0.05 olan uygunsuz tasarımlara ayrılır, ebeveyn seçiminde uygun sayılır (Singh ve diğ. 2008)
  - her biri tohum 1 ve 2 → 6 dal, ~1 saat/dal
- Karşılaştırma: 115. nesilde HV, genel ve senaryo PI'ları (dalın birikimli arşivinden), geçerli sayısı. 2 tohum istatistik için az; amaç umut veren kuralı seçmek.
- Kayıtlar: 03_cikti/ga/deney1_<kural>_t<tohum>{.csv,_log.txt}, sıra kaydı deney1_log.txt.

### deney1 sonucu (2026-11-06, 00:20'de bitti; 6 dal × 15 nesil)
Başlangıç (tt10, 100. nesil): HV 0.1182, genel PI 0.701, en uzun süre 172.6 dk, en uzun menzil 162.6 km.

| Dal | HV 115 | Genel PI | En uzun süre (dk) | En uzun menzil (km) | Geçerli üye | Geçerli çocuk % (101–115) | Çocuk süre medyanı |
|---|---|---|---|---|---|---|---|
| deb t1 | 0.1204 | 0.703 | 174.4 | 162.7 | 140 | 22.4 | 149.0 |
| deb t2 | 0.1219 | 0.702 | 175.2 | 164.1 | 140 | 20.9 | 153.1 |
| nabiz t1 | 0.1220 | 0.704 | 175.4 | 166.4 | 141 | 22.9 | 149.5 |
| nabiz t2 | 0.1219 | 0.703 | 176.4 | 167.7 | 140 | 22.3 | 153.0 |
| idea t1 | 0.1206 | 0.703 | 173.4 | 163.3 | 100 (+40 IDEA) | 19.9 | 149.8 |
| idea t2 | 0.1197 | 0.701 | 173.2 | 163.4 | 100 (+40 IDEA) | 20.4 | 151.6 |

Tohum ortalaması: HV deb 0.1211, nabız 0.1220, IDEA 0.1202.

Çıkarımlar:
- ε nabzı iki tohumda da kontrole eşit ya da üstün; en uzun süre ve menzili iki tohumda da nabız buldu (+1–3 km menzil). Avantaj tutarlı ama küçük: tohumlar arası oynama (deb: 0.0015) nabız–deb farkıyla aynı büyüklükte. 2 tohumla anlamlı denemez.
- IDEA %20 iki tohumda da kontrolün altında. 40 yeri kalıcı ayırınca geçerli nüfus 140 → 100 iniyor, sınırdan doğan çocuklar da daha sık geçersiz (geçerli çocuk %20 vs %22). Bu problemde kalıcı rezerv işe yaramıyor; kısa süreli gevşetme (nabız) daha iyi.
- Ortalama tasarım ilerlemiyor: çocukların süre medyanı 149–153 dk (tt10 86–100: 150.4), geçerli çocuk oranı ~%21–23 sabit. HV kazancı cephenin uçlarından geliyor; nüfus cephe boyunca kayıyor. Değerlendirmelerin ~%78'i geçersiz → en büyük verim kaybı burada (fizibilite sınıflandırıcısı adayı).
- Karar önerisi: tt11'de nabız açık (0.046, 5/2) + bağlı genlerin sınırları genişletilmiş; kural etkisini netlemek isteniyorsa 3–5 tohum.

## temel_tarama_11 — genişletilmiş sınırlar + kNN ön eleme + ε nabzı, 0'dan (tohum 71)
- Ayarlar: tt10 ile aynı (nüfus 200, modül çaprazlama, nişleme k5 σ0.8, --durmasiz) + `--genis` (Lo −15–45°, d 3–70, yk 25–140, u_lam 0.2–1.0, u_h 0–200) + `--on_eleme` (k10, ON_DMAX 0.4, %10 şans) + ε nabzı 0.046 (5'te 2).
- 61. nesilde PC kapatıldı, kontrol noktasından sürdü (62. nesil AVL aksaklığı ve kirli önbellek temizlendi, bkz. SUREC_GUNLUGU). 2026-11-07 02:20'de bitti.

| Nesil | tt10 HV / PI | tt11 HV / PI |
|---|---|---|
| 10 | 0.0423 / 0.557 | 0.0520 / 0.593 |
| 30 | 0.0774 / 0.632 | 0.0917 / 0.656 |
| 50 | 0.0982 / 0.665 | 0.1103 / 0.685 |
| 80 | 0.1133 / 0.693 | 0.1174 / 0.695 |
| 90 | 0.1162 / 0.699 | 0.1182 / 0.698 |
| 100 | 0.1182 / 0.701 | 0.1191 / 0.700 |

- Arşivde geçerli tasarım 7064 / 20200 (tt10: 5227). Geçerli çocuk ortalaması 70.6/200 (%35; tt10 ~%21). Ön eleme nesil başına ortalama 42 çocuğu XFOIL/AVL'ye göndermeden attı.
- En uzun süre 172.0 dk (tt10 172.6), genel lider PI 0.700: 165 dk, 150 km, 1045 g, Lo 36°, c0 460 mm, u_h 105 mm.
- Çıkarım: genişletme + ön eleme yakınsamayı ~20–30 nesil öne çekti (50. nesilde tt10'un 70. nesil düzeyi), ama 100. nesilde aynı tavana (HV ~0.118–0.119, PI ~0.70) varıyor. Tavan arama yönteminden değil, tasarım uzayından/modelden geliyor → sonraki kazanç yeni profiller ya da yeni yapılandırmadan beklenmeli.
- Liderler görseli: izleme_temel_tarama_11/liderler.png.

### Kuyruksuz test (tt11'in en iyi 40 tasarımı, u_h = a_h = 0)
- 40 tasarımın 40'ı da yalnızca C_nβ < 0.03 ile geçersiz; başka kısıt (hacim, kalınlık, statik pay, tırmanma) bozulmadı.
- C_nβ medyanı 0.0368 → 0.0155 (aralık 0.008–0.023); sınırın yarısı.
- Kazanç küçük: süre medyanı 161.2 → 163.3 dk (+%1.3), kütle −2 g.
- Sonuç: kuyruksuz yapılandırmanın önündeki engel gövde/profil kalınlığı değil, yön kararlılığı. Merkez profili hacim kısıtını zaten karşılıyor. Kuyruksuz için C_nβ'yı ok açısı/uç dihedrali/kanatçık (winglet) ile sağlamak ya da sınırı (0.03, geçici) gözden geçirmek gerekiyor. Kalın, C_m≈0 merkez profili kuyruklu tasarımda da kök veteri (c0 ≥ 353 mm, goe683) kısaltarak kazanç verebilir → CST profil GA'sı bunu sınayacak.
- Kayıt: kuyruksuz_temel_tarama_11.csv

## CST profil GA'sı (2026-11-07, 02:20–03:00)
- Amaç: kök/kırılma için kalın, C_m ≈ 0 (kuyruksuza uygun) profiller. 02_kod/cst_profil_ga.py: CST 5. derece (12 katsayı), Re 400k, Ncrit 5, C_L = 0.2'de amaçlar [t/c ↑, c_d ↓, c_l,max ↑], kısıtlar C_m ≥ −0.01, c_l,max ≥ 1.0, x_tc 0.20–0.45, kambur ≤ 0.04. Nüfus 64, 40 nesil, ~40 dk.
- 9. nesilden sonra nüfusun tamamı geçerli. 40. nesilde t/c 0.070–0.301, en az c_d 0.0068, en çok c_l,max 1.72.
- Seçim: t/c bantlarına yayılmış 20 profil → coord_seligFmt/cst01..cst20.dat, 03_cikti/cst_profil/secilen.{csv,png}. C_m −0.008…+0.037 (UIUC kütüphanesindeki kalın merkez profillerinden belirgin daha az burun aşağı).
- Dikkat: cst13/19/20 alt yüzeyi dalgalı (imalat açısından zor), cst17/18 (L/D)max ~24 (zayıf). GA eleyecek; liderlerde çıkarsa yeniden bakılmalı.
- GA'ya ekleme: `GA_CST=1` ortam değişkeni → t/c ≥ 0.12 olanlar (cst06–20) kök listesine, t/c ≤ 0.16 olanlar (cst01–09) kanat listesine. Kök 6 → 21, kanat 20 → 28 profil. 9 Re'lik polarlar GA öncesi hesaplandı (03_cikti/xfoil).

## temel_tarama_12 — tt11 ayarları + CST profil kütüphanesi, 0'dan (tohum 81)
- 2026-11-07 03:05'te başladı. Karşılaştırma: tt11 (aynı ayarlar, CST yok).
- Ara durum (33. nesilde mola için durduruldu, kontrol noktası 33; `--devam` ile sürer):

| Nesil | tt11 HV / PI | tt12 HV / PI |
|---|---|---|
| 10 | 0.0520 / 0.593 | 0.0504 / 0.584 |
| 20 | 0.0718 / 0.623 | 0.0776 / 0.636 |
| 30 | 0.0917 / 0.656 | 0.0926 / 0.670 |
| 33 | — | 0.0941 / 0.670 |

- Kökte CST profilleri hemen baskın oldu (10. nesil geçerlilerde cst11 32, cst14 10, cst15 9, cst10 8, cst17 8); kırılmada cst03, uçta cst05 de görünüyor. c0 medyanı 496 mm (10. nesil).

### temel_tarama_12 sonucu (2026-11-07 22:17'de bitti)

| Nesil | tt10 HV / PI | tt11 HV / PI | tt12 HV / PI | tt12 en uzun süre / menzil |
|---|---|---|---|---|
| 40 | 0.0885 / 0.653 | 0.1047 / 0.679 | 0.1024 / 0.687 | 170.8 dk / 166.9 km |
| 50 | 0.0982 / 0.665 | 0.1103 / 0.685 | 0.1126 / 0.696 | 176.0 / 167.3 |
| 60 | 0.1061 / 0.687 | 0.1139 / 0.694 | 0.1178 / 0.702 | 176.0 / 169.9 |
| 70 | — | 0.1160 / 0.694 | 0.1227 / 0.707 | 178.6 / 171.2 |
| 80 | 0.1133 / 0.693 | 0.1174 / 0.695 | 0.1268 / 0.719 | 179.8 / 176.2 |
| 90 | 0.1162 / 0.699 | 0.1182 / 0.698 | 0.1295 / 0.719 | 181.4 / 176.2 |
| 100 | 0.1182 / 0.701 | 0.1191 / 0.700 | **0.1317 / 0.719** | **183.0 / 176.2** |

- HV +%10.6, genel PI +0.019, en uzun süre +11 dk, en uzun menzil +15 km (tt11'e göre). tt10/tt11'in 0.119 tavanı profil kütüphanesinden geliyormuş. 100. nesilde HV hâlâ artıyor (90→100: +0.0022), tavana varılmadı.
- Geçerli çocuk ortalaması 63/200 (tt11: 71). Arşivde 6312 geçerli tasarım.
- Genel lider (nesil 84): 174 dk, 164 km, 996 g, V_s 11.8, R_min 15.0; Λo 44.7°, c0 543 mm, ck 140 mm, kök cst18, kırılma/uç başı oa213, uç s5010.
- En iyi 50 (genel PI): kök cst14 38, cst18 11, cst16 1 — kökte yalnızca kalın CST profilleri (t/c 0.22–0.27). Kırılma/uç başı hep oa213 (tt11 ile aynı); uçta oa213/s5010/goe415/vr13.
- Biçim değişti: kök veteri kısalmadı, uzadı (en iyi 50 medyanı c0 570 mm, tt11 460); merkez bölge dar (yk 41 mm, tt11 65) ve arkaya uzun sivri bir gövdeye dönüştü. Kalın, C_m ≈ 0 kök profili büyük bir taşıyıcı gövdeyi trim cezası olmadan mümkün kılıyor → "geniş gövdeyi destekleyen profil" fikri doğrulandı, ama GA onu geniş değil uzun gövde olarak kullandı.
- Sınıra dayanan genler (en iyi 50 medyanı): xk = 80 (alt sınır), ck ≈ 143 (alt 140), yt_f = 0.9 (üst), dihedral1 ≈ −2.7 (alt −3), u_lam = 0.2 (alt). Bir sonraki koşuda bunlar genişletilmeli.
- Dikkat: (1) dar ve kalın (t/c 0.22–0.27, ~125 mm) merkez gövdede şerit teorisi + XFOIL güvenilirliği düşük; liderin XFLR5/CFD ile doğrulanması gerekiyor. (2) cst18'in (L/D)max'ı zayıf (~24) ama lider onu seçti: hacim kısıtını kısa aralıkta karşılıyor. CST v2'de kalınlık %22 ile sınırlanırsa bu değişebilir.
- Liderler görseli: izleme_temel_tarama_12/liderler.png.

## Hıza göre tepki ve dinamik modlar: Chupito vs tt12 liderleri (2026-11-07)
- Betik: 02_kod/dinamik_analiz.py. Atalet bileşen yerleşiminden (kutle.py konumları + planform boyunca yapı) hesaplanır. AVL'de C1 ile 13/16/20/25 m/s'de trim, MODE ile özdeğerler. Yatış hızı için modele antisimetrik kanatçık (elevon menteşesi, işaret −1) eklendi; 10° kanatçıkta kararlı yatış hızı p = −(Cl_δa·δ/Clp)·2V/b.
- Chupito bizim ekipmanla modellendi (1168 g); gerçek Chupito daha hafif → aynı eğriler daha düşük hızda.

| 16 m/s | Chupito | tt12 genel lider | tt12 menzil lideri |
|---|---|---|---|
| Kütle / S | 1168 g / 0.152 m² | 996 g / 0.103 m² | 948 g / 0.089 m² |
| Ixx / Iyy / Izz (kg·m²) | 0.019 / 0.017 / 0.035 | 0.012 / 0.017 / 0.029 | 0.009 / 0.015 / 0.023 |
| Elevon trim | −5.3° | 0.0° | −4.0° |
| Yatış hızı (10° kanatçık), pb/2V | 208°/s, 0.090 | 247°/s, 0.106 | 287°/s, 0.124 |
| Yatış sönümü τ | 0.13 s | 0.11 s | 0.10 s |
| Kısa periyot ωn / ζ | 8.0 rad/s / 0.37 | 6.6 / 0.35 | 6.1 / 0.34 |
| Dutch roll ωn / ζ | 4.7 rad/s / 0.060 | 7.0 / **−0.009** | 6.9 / 0.037 |
| Spiral | kararsız (T2 10 s) | kararlı (T½ 18 s) | kararlı (T½ 15 s) |

- Yatış tepkisi: liderler Chupito'dan daha çevik (pb/2V 0.106–0.125 vs 0.090; 25 m/s'de 385–454°/s vs 324°/s), yatış sönümü daha hızlı. Daha küçük Ixx (dar kanat, kütle merkezde) ve elevonun açıklığa göre konumu. Önceki "yüksek C_lβ → tonoya gönülsüz" tahminim yanlış çıktı: C_lβ yüksek ama kanatçık yetkisi de yüksek.
- Yunuslama: kısa periyot frekansı daha düşük (6–10 vs 6.5–12.6 rad/s), sönüm benzer → yunuslama biraz daha yumuşak/ağır.
- Spiral: Chupito spiral kararsız (bırakınca yavaşça yatışa girer, "gevşek" his); liderler spiral kararlı (kendini düzeltir).
- Asıl sorun dutch roll: genel liderde sönüm ~0 (13–16 m/s'de hafif negatif, 7 rad/s ≈ 1.1 Hz), menzil liderinde 0.03–0.05, Chupito 0.05–0.07. C_lβ/C_nβ oranı yüksek (ok 42–45°). Uçuşta yalpa–sapma salınımı ("kuyruk sallama") olarak görülür, FPV görüntüde rahatsız edici.
- Belirsizlikler: AVL viskozsuz → profil sürüklemesinin sapma sönümü (C_nr) yok; dutch roll sönümü tüm uçaklarda olduğundan düşük (mutlak değer değil karşılaştırma anlamlı). Atalet tahmini; modlar özdeğer büyüklüğü/sönümüne göre etiketlendi (özvektörle doğrulanmadı).
- Öneri: GA'ya dutch roll sönümü kısıtı (örn. ζ_DR ≥ Chupito düzeyi 0.05, 13 m/s'de) ve izlenen büyüklük olarak pb/2V. Bir değerlendirmeye bir AVL MODE oturumu ekler (~birkaç s). Kuyruksuz deneyde (winglet/uç kıvrımı) bu kısıt kritik olacak.

## Gövde biçimi deneyi: dengeli (h/w ≤ 0.9) vs yassı (h/w ≤ 0.6), alt kuyruksuz (2026-11-08)
- Gerekçe: tt12'nin kazancı dar–yüksek "balık" gövdeden geliyordu (lider h/w 1.82; Chupito 0.89). tt12 arşivi h/w ≤ 1.0 ile süzülünce en iyi genel PI 0.683 (tt11: 0.700). AVL gövde yan alanını görmüyor; şüphe model açığı.
- Kod: ga.py `GA_GOVDE_HW` (ortam değişkeni; h/w = kök kalınlığı / 2·yk, önbelleğe dokunmadan kısıt + ihlal), `--alt_kuyruksuz` (a_h < H_YOK → alt kuyruk kurulmaz; gövde üstü iniş). Önbellek yazımı paralel koşu çakışmasına dayanıklı.
- Kurulum: tt12 ayarları + CST, nüfus 80, 25 nesil, tohum 81, iki dal paralel (4'er işçi). İlk deneme alt kuyruklarla başlamıştı (a_h medyanı ~40 mm, kuyruk kolu kısalınca); kullanıcı isteğiyle alt kuyruk yasaklanıp yeniden başlatıldı.
- Sonuç (genel PI tüm koşular için tt12 referansıyla):

| | Lider PI | Süre / menzil | Kütle | En iyi 30: h/w | yk | c0 | Λo | u_h | Kök profil |
|---|---|---|---|---|---|---|---|---|---|
| dengeli (80×25) | 0.607 | 143 dk / 126 km | 1141 g | 0.67 | 69 | 465 | 32° | 145 | naca23018 18, cst15 6 |
| yassı (80×25) | 0.596 | 136 / 124 | 1181 | 0.45 | 93 | 454 | 40° | 138 | naca23018 26 |
| tt11, ilk 25 nesil (200) | 0.649 | 146 / 133 | 1131 | 0.61 | 75 | 463 | 37° | 144 (+a_h 46) | goe683 |
| tt12, ilk 25 nesil (200) | 0.654 | 143 / 127 | 1159 | 0.64 | 67 | 398 | 38° | 130 (+a_h 15) | cst14, cst11 |

- Çıkarımlar:
  - Gövde kısıtı ve alt kuyruk yasağıyla CST profillerinin avantajı kayboldu: kökte çoğunlukla naca23018 seçildi. CST'nin tt12'deki kazancı balık gövdeye bağlıydı.
  - Dengeli dal yassıdan biraz iyi (PI +0.011). Dengeli dal sınır 0.9 olmasına rağmen h/w 0.67'de kaldı (Chupito'dan yassı); yassı dal yk'yı 93 mm'ye açtı ama kütle +40 g.
  - Üst kuyruk iki dalda da sınırda (u_h 138–145, üst sınır 150): alt kuyruk ve uzun gövde kolu olmadan yön kararlılığı kuyruk boyunu zorluyor. Kuyruksuz/winglet deneyinin gerekçesi güçlendi.
  - tt11/tt12'den düşük olması kısmen bütçeden (80×25 = 2000 değerlendirme vs 200×25 = 5000) ve alt kuyruk yasağından. Adil karşılaştırma için aynı bütçede kısıtsız kontrol dalı gerekir (koşulmadı).
- Öneri: CST v2 ve sonraki koşularda h/w ≤ 0.9 ve alt kuyruksuz standart olsun; u_h üst sınırı ya da winglet genleri gözden geçirilsin.

## CST v2 (görev bazlı profiller) ve temel_tarama_13 planı (2026-11-08)
- 02_kod/cst_profil_ga2.py: kök (ck01–10) ve kanat (cu01–10) ayrı GA. Tasarım noktaları dengeli gövdeli liderin AVL şerit yüklemesinden: kök c_l 0.10/0.33/0.50 @ Re 750k/450k/350k; kanat c_l 0.25/0.60/0.90 @ 250k/150k/100k. Amaçlar: ağırlıklı c_d (seyir 0.5) + kök −t/c / kanat −c_l,max(100k). Kısıtlar: C_m her noktada (kök ≥ −0.01, kanat ≥ −0.04), t/c (kök 0.13–0.22, kanat 0.08–0.13), c_l,max (kök ≥ 0.9, kanat ≥ 1.25), eğrilik işaret değişimi ≤ 1/yüzey, firar kama ≥ 5°, hücum yarıçapı ≥ 0.006, kalınlık konumu, kambur.
- Nüfus 60 × 60 nesil, iki görev paralel (4'er işçi). Kök ilk denemede nüfusun yarısı XFOIL'de yakınsamıyordu (t/c ~0.24, yüksek Re): kalınlığı aralığın 2 puandan fazla dışındakiler XFOIL'e sokulmuyor (kademeli geometri ihlali), başlangıç ölçeği 1.0–1.6; yeniden başlatıldı (02:15). 20. nesilde kanat 60/60 geçerli.
- Zincir (kullanıcı isteği, gözetimsiz): iki görev bitince seçilen 20 profilin 9 Re polarları hesaplanır, sonra temel_tarama_13 başlar: tt12 ayarları (nüfus 200, 100 nesil, --genis --on_eleme, ε nabzı) + `GA_CST2=1` (UIUC + ck/cu; v1 CST profilleri yok) + `GA_GOVDE_HW=0.9` (hem yassı hem dengeli gövde, balık yok) + `--alt_kuyruksuz`, tohum 91, otomatik sürdürme. Zincir kaydı: 03_cikti/cst_profil2/zincir_log.txt.
- CST v2 sonuç (05:00): kök ck01–10 t/c 0.155–0.214, ağırlıklı c_d 0.0077–0.0091, C_m −0.001…−0.010, c_l,max(350k) 1.00–1.15; pürüzsüz, hafif refleksli, kambur ~%0.7 (v1'in aynı kalınlıktaki profillerinden belirgin düşük sürükleme). Kanat cu01–10 t/c 0.111–0.128, c_d 0.0124–0.0143, c_l,max(100k) 1.35–1.49, C_m hepsi −0.04 sınırında (kısıt etkin), birbirine benzer (çeşitlilik düşük). Polarlar hesaplandı; temel_tarama_13 05:01'de başladı (kök listesi 16, kanat 30 profil).

### temel_tarama_13 sonucu (2026-11-08 10:38'de bitti; CST v2 + h/w ≤ 0.9 + alt kuyruksuz)

| Nesil | tt11 HV / PI | tt12 HV / PI (balık) | tt13 HV / PI | tt13 en uzun süre / menzil |
|---|---|---|---|---|
| 20 | 0.0718 / 0.623 | 0.0776 / 0.636 | 0.0740 / 0.624 | 159.7 dk / 154.3 km |
| 40 | 0.1047 / 0.679 | 0.1024 / 0.687 | 0.1080 / 0.681 | 169.8 / 161.6 |
| 60 | 0.1139 / 0.694 | 0.1178 / 0.702 | 0.1228 / 0.708 | 172.1 / 164.3 |
| 80 | 0.1174 / 0.695 | 0.1268 / 0.719 | 0.1302 / 0.716 | 173.3 / 167.1 |
| 100 | 0.1191 / 0.700 | 0.1317 / 0.719 | **0.1356 / 0.721** | 175.1 / 167.3 |

- Gerçekçi gövde (en iyi 50 h/w medyanı 0.74, Chupito 0.89) ve alt kuyruk olmadan HV tt12'nin (balık gövde) üstüne çıktı; genel PI 0.721 (tt12 referansıyla). En uzun menzil tt12'den 9 km düşük (167 vs 176), süre benzer (175 vs 183 dk).
- CST v2 profilleri benimsendi: en iyi 50'de kök ck09 21, ck08 19, ck10 6 (t/c 0.20–0.21, C_m ≈ 0); kırılma cu09 30, cu10 19; uçta UIUC (mh60, ag44ct02r, s5010). v1'den farklı olarak profiller balık gövde olmadan da kazanç sağlıyor.
- Genel lider (nesil 99): 164 dk, 150 km, 1064 g, V_s 10.8, R_min 12.5; h/w 0.86, c0 478, yk 58, Λo 45° (üst sınır), u_h 95, a_h 0; ck09 / cu09 / cu06 / mh60.
- Dikkat: Λo en iyi 50'de 44° (sınır 45°), C_lβ medyanı −0.124 (tt11 −0.052): dutch roll eleştirisi bu tasarımlar için de geçerli; uç kıvrımları (küçük winglet benzeri) var. Planformda merkezde hâlâ arkaya sivrilen kök bölgesi var (kırılma veteri dar), ama gövde yassı/dengeli.
- Liderler: izleme_temel_tarama_13/liderler.png.

## Dinamik kısıt: dutch roll sönümü (2026-11-08)
- tt13 liderlerinin AVL mod analizi (02_kod/dinamik_analiz.py --ad temel_tarama_13; çıktı 03_cikti/ga/dinamik_temel_tarama_13.txt): bütün senaryo liderlerinde dutch roll düşük hızda kararsız (13 m/s'de ζ −0.034…−0.061, 16 m/s'de −0.011…−0.043; ωn 5–8 rad/s); Chupito 0.069/0.060. Yatış hızı liderlerde 183–239°/s (Chupito 169°/s @13 m/s), spiral kararlı.
- 02_kod/dinamik.py: bileşen ataletleri + AVL'nin her trim noktasında yazdığı st dosyalarındaki türevlerden 4×4 yanal sistem (β, p, r, φ; kararlılık ekseni, gövde Ixz = 0 → Ixz_s = (Ixx − Izz) sin α cos α). Ek AVL koşusu yok. AVL MODE ile doğrulama (tt13 genel lideri): ωn birebir; ζ 13 m/s −0.029 (AVL −0.040), 16 m/s −0.017 (−0.025), 20 m/s +0.007 (+0.001), 25 m/s +0.025 (+0.026) → düşük hızda ~0.01 iyimser. Spiral işareti AVL ile uyuşmuyor (kısıtta kullanılmıyor).
- Kısıt: ζ_DR, 13 m/s ile seyir hızı arasındaki trim noktalarının en kötüsü; `GA_DR_ZETA` (ortam değişkeni) ≥ eşik, ihlal (eşik − ζ)/eşik Deb ihlaline eklenir; önbellekte ζ yoksa tasarım yeniden değerlendirilir. Referans: Chupito 0.068, tt11 lideri −0.005, tt13 lideri −0.029. Önerilen eşik 0.05.
- tt13 arşivinden 120 rastgele geçerli tasarım: ζ medyanı −0.013, en iyi 0.078; ζ ≥ 0.05 olanlar %8 (Λo medyanı 34° vs 40°, u_h 187 vs 120 mm). ζ–Λo korelasyonu −0.48 (en güçlü), ζ–u_h +0.15. Kısıtın uygulanabilir bölgesi var; GA'dan ok açısını düşürmesi, kuyruğu büyütmesi beklenir.

### temel_tarama_14 sonucu (2026-11-08 18:02; tt13 + dutch roll ζ ≥ 0.05)

| Nesil | tt13 HV / PI | tt14 HV / PI | tt14 en uzun süre / menzil |
|---|---|---|---|
| 20 | 0.0740 / 0.624 | 0.0655 / 0.625 | 154.4 dk / 151.9 km |
| 40 | 0.1080 / 0.681 | 0.0838 / 0.649 | 161.9 / 157.9 |
| 60 | 0.1228 / 0.708 | 0.0912 / 0.654 | 165.9 / 162.2 |
| 80 | 0.1302 / 0.716 | 0.1006 / 0.673 | 168.9 / 164.5 |
| 100 | 0.1356 / 0.721 | 0.1051 / 0.688 | 168.9 / 164.5 |

- Dinamik kararlılığın bedeli (bu modelde, bu eşikte): genel PI −0.033 (−%4.6), HV −%22, en uzun süre −6 dk (175 → 169), menzil −3 km. HV kaybı daha büyük: cephenin uç tasarımları (çok oklu) kısıtla elendi.
- Evrim: önce ok açısı ~3–11°'ye (hatta öne oka) kırıldı (18. nesil), kuyruk büyüyünce 15–30°'ye geri döndü. 33–62. nesillerde PI 0.649–0.654'te durgunlaştı, 70. nesilde 0.673'e, 100'de 0.688'e çıktı.
- Genel lider (nesil 94): 159 dk, 146 km, 1089 g, V_s 11.0, R_min 13.1; Λo 25°, u_h 120, uç kıvrımı 16°, ζ_DR 0.054; ck04 / oa213 / oa212.
- En iyi 50: Λo 25° (tt13 44°), u_h 145 (110), uç kıvrımı 17° (51°), C_lβ −0.007 (−0.124!), C_nβ 0.043, h/w 0.86, ζ 0.055 (sınırda). Kökte ck04 30, ck01 13 (tt13'te kalın ck08–10): ok azalınca ince kök profilleri yetiyor.
- Biçim Chupito'ya yaklaştı: belirgin burun/gövde, orta ok, martı biçimli dış paneller (uçlar hafif aşağı).
- Dikkat: C_lβ ≈ −0.007, kısıtın (C_lβ < 0) hemen içinde — yatış kararlılığı çok zayıf; spiral davranışı izlenmeli. ζ kısıt sınırında (aktif kısıt).
- Liderler: izleme_temel_tarama_14/liderler.png.

### tt14 incelemesi (AVL mod analizi, Fusion, gövde) — 8 Kasım
- AVL MODE (genel lider): dutch roll ζ 13 m/s'de 0.038 (model 0.054; model düşük hızda ~0.016 iyimser), 20–25 m/s'de 0.062–0.066 (Chupito 0.055). Spiral kararsız, 14–50 s'de ikiye katlanır (Chupito 7–32 s; tt13 kararlıydı). Yatış hızı (10° elevon) 16 m/s'de 333°/s (Chupito 208).
- GA dutch roll kısıtını sönüm ekleyerek değil C_lβ'yi sıfıra indirerek (uçlar AŞAĞI kıvrık: martı kanadı) sağladı; son 10 nesilde 199 tasarım "C_lβ ≥ 0" ile elendi. Kalınlık zarfı Chupito ile aynı (h/w 0.89, incelik 5.7).
- Gövde: sivri, mızrak burun (p ≈ 1, kanat kökü burundan %52 geride). Burun 50 mm'de iç genişlik 17 mm: kamera girmez; batarya yalnız x 215–390. GA'nın sebebi: AVL'de CG önündeki taşıyıcı alan nötr noktayı öne çeker; iç yerleşim modelde yoktu.
- Burun varyantları (yalnız p değişti, yeniden optimizasyon yok): p 2 148 dk, p 3 142 dk, p 3.7 140 dk (lider 159); d/yk büyütmek ζ < 0.05.
- Fusion çizimi artık AVL'nin uyarlamalı kesitleriyle (çizim = analiz geometrisi), merkez/dış ayrımı kırılma geçişinin sonunda.

### HD FPV yerleşim kısıtı ve temel_tarama_15 (tt14'ten dal) — 8 Kasım
- yerlesim.py: kamera kutusu 25.6 × 20 × 23.3 mm (DJI O4 Pro; O3 21.2 × 20 × 19.5, Walksnail Pro 24 × 19 × 19), verici 33.5 × 33.5 × 14.5 mm (O4 Pro / O3 / Walksnail en büyük ölçüler), her kenara 2 mm pay. Kamera ön yüzü burundan ≤ 30 mm, verici kameranın ≤ 40 mm arkasında başlar; kutu, tabanı boyunca alt ve üst yüzey arasında kalmalı.
- Kütle: HD sistem (anten dahil ~38 g) için analog 25 g'a +13 g burunda ayrı nokta kütle (GA_HD_EK_G=13; yapı yoğunluğu kalibrasyonu değişmez). Ayrı önbellek imzası.
- Deb ihlali: kamera ancak x'te sığıyorsa (x − 30)/50; kamera sığar verici sığmazsa 0.5; hiç 2.
- tt14 son nüfusu: ilk 200'ün 154'ü sığıyor; ilk 18 (hepsi sivri burun) sığmıyor; sığan en iyisi 19. sıra PI 0.663, 151 dk. Lider +13 g ile 156 dk.
- temel_tarama_15: tt14'ün 100. neslinden dal, tohum 111, 50 nesil (→150); tt14 ayarları + GA_FPV=1 + GA_HD_EK_G=13. Dal başında ebeveynler yeni kısıt/kütleyle yeniden değerlendirilir (ga.py).
- Kaynaklar: getfpv.com (O4 Pro, O3, Walksnail Pro Kit), lindinger.at (O4 Pro kamera), store.dji.com (O3 kamera), shop.tmotor.com (O3).
- 20:10 güncelleme: dal 103. nesilde durduruldu (kayıtları 03_cikti/ga/iptal_tt15_dal/). Dal tt14'ün eski kısıtlarla geçerli kayıtlarını taşıdığı için HV/PI geçmişi yanıltıcıydı; ilk 3 nesilde liderler p ≈ 3.1–3.2, PI 0.650 (tt14 ref), 150 dk. Ayrı önbellek imzası nedeniyle nesil ~6 dk.
- **temel_tarama_15 SIFIRDAN** başlatıldı (20:15): 200 × 100, tohum 121, tt14 ayarları + GA_FPV=1 + GA_HD_EK_G=13. Rapor: "temel_tarama_14 tasarımlarının incelemesi" ve "Yerleşim kısıtı: HD FPV sistemi ve temel_tarama_15" alt bölümleri.

### temel_tarama_15 sonucu (HD FPV + 13 g, sıfırdan, 100 nesil) — 9 Kasım 22:43
- Kesintiler: 71. ve 72./75. nesilde oturum/süreç kapanması (hata yok); --devam ile sürdürüldü. Arka plan görevi olarak oturum açıkken kesintisiz.
- 100. nesil: HV 0.0904, genel PI 0.651 (tt14 0.688, −%5.4), en uzun süre 163.5 dk, menzil 159.8 km.
- Genel lider (nesil 66): 155 dk, 143 km, 1077 g, V_s 11.4, R_min 14.1; ck01 / cu09 / cu06 / s5010.
- En iyi 50 (medyan; parantez tt14): Λo 13.7° (25°), p 1.84 (2.9; lider tt14 1.0), xk 178 (277), d 57 (5), dihedral2 14° (8°), uç kıvrımı 15° (17°), u_h 160 (145), SM 0.046 (0.08!), C_lβ −0.125 (−0.007), C_nβ 0.065 (0.043), spiral ölçütü 0.97 (0.03), ζ 0.063 (0.055), h/w 0.87 (sınırda %96), L/D 13.3, 1082 g.
- Yorum: burun kısıtı sivri burunla nötr noktayı geriye taşıma yolunu kapattı; GA bunun yerine oku 14°'ye indirdi ve SM'yi alt sınıra (0.04) yaklaştırdı (trim kaybı azalır). Son 10 nesilde en sık elenme "CG çok geride (SM düşük)" (455). Oksuzluk yatış kararlılığını geri getirdi: C_lβ sağlıklı, spiral nötre yakın, ζ kısıtı artık C_lβ'yi yok ederek değil sönümle sağlanıyor.
- AVL MODE (genel lider, +13 g): dutch roll ζ 0.063 / 0.067 / 0.070 / 0.074 (13/16/20/25 m/s; Chupito 0.068/0.060/0.055/0.054) → model ile AVL artık uyumlu, düşük hızda Chupito düzeyi. Spiral 16 m/s'de 368 s'de ikiye katlanır, 20–25 m/s'de kararlı (Chupito 8–33 s kararsız). Yatış hızı 293°/s @16 m/s (Chupito 208). YENİ: düşük SM ile fugoid 20–25 m/s'de hafif kararsız (ζ −0.01…−0.05, ikiye katlanma ~1 dk); kısa periyot ωn ~5 rad/s, iyi sönümlü.
- Liderler: izleme_temel_tarama_15/liderler.png — yuvarlak burun, az oklu düz kanat, geriye uzanan sivri gövde sonu, dışa doğru kalkan martı kesiti; dönüş lideri belirgin aşağı uç kıvrımlı.

### Düzeltme: fügoid ve statik marj — 10 Kasım
- tt15 notundaki "fügoid hafif kararsız" YANLIŞ: AVL girdisinde CDp = 0 idi (profil sürüklemesi yalnız performans hesabında). Seyir C_Dp (≈ 0.020; C_D − C_L²/(π·0.95·AR)) AVL başlığına verildiğinde fügoid ζ: genel lider (SM 0.042) 0.038/0.034/0.054 @16/20/25 m/s; SM 0.055 tasarım 0.028/0.015/0.028; SM 0.08 tasarım 0.081/0.073/0.083. dinamik_analiz.py artık CDp'yi otomatik yazıyor.
- Düşük SM'nin gerçek bedeli: kısa periyot ωn ~5 rad/s (SM 0.08'de 8–13); MAC ≈ 250 mm → 5 mm CG hatası = 0.02 MAC.
- tt15 arşivi SM eşiğine göre en iyi PI: SM ≥ 0.04 → 0.651 (155 dk); SM ≥ 0.05 → 0.640 (163 dk, 155 km, Λo 16°; süre lideri ailesi); SM ≥ 0.06 → 0.631 (142 dk, Λo 33°, SM 0.08 — başka aile). Tasarımlar ya SM 0.08 hedefine ulaşıyor ya batarya en öndeyken 0.04–0.06'da kalıyor.
- KARAR (10 Kasım): SM alt sınırı 0.04 → 0.05 (kutle.SM_ARALIK). Model imzası değişti: sonraki koşular yeni önbellekle başlar.

## tt15 200. nesil: görünüş incelemesi ve iki yeni kısıt (26 Kasım)

tt15, 100. nesil kontrol noktasından aynı ayarlarla (SM ≥ 0.04, `GA_SM_ALT=0.04`) 200. nesle sürdürüldü: HV 0.0904 → 0.1101,
genel PI 0.651 → 0.682, en iyi süre 163.5 → 169.3 dk. Son 50 nesilde PI artışı +0.011'e indi (100–150: +0.020).
Liderler (`izleme_temel_tarama_15/liderler.png`, 100. nesil: `liderler_g100.png`):

- Süre/menzil liderleri 100. nesildeki aileyle aynı (Λo 15°, martı kanat); `ck` alt, dihedral2 üst sınırda.
- Genel ve irtifa liderleri Λo = 35° (üst sınır) + aşağı kıvrık uç ailesine geçti; **C_lβ ≈ −0.007** (Chupito −0.017).
  Kısıt yalnız C_lβ < 0 olduğundan yatışta neredeyse nötr tasarımlar PI'yı irtifa/dönüşte büyütüyor.
- Bütün liderlerde c0 ≈ 550–570 mm, yk ≈ 49 mm, kırılma firarı xk + ck ≈ 300 mm: gövde firar kenarının ~255 mm gerisine
  iğne gibi uzuyor (gövde firar oku ~79°; Chupito ~28°). Hacim ve nötr nokta için kullanılan, içine yerleşim yapılamayan uzantı.

Eklenen kısıtlar (ga.py, önbelleğe dokunmadan değerlendirme sonrası; varsayılan kapalı):
- `GA_CLB_MAX`: C_lβ ≤ değer (önerilen −0.015, Chupito düzeyi; −0.03 Chupito'yu da eleyeceği için seçilmedi).
- `GA_GOVDE_FIRAR_OK`: gövde firar oku atan((c0 − xk − ck)/yk) ≤ değer, derece (önerilen 45°). CSV'ye `govde_firar_ok` sütunu.
- Düzeltme: SM aralığı model imzasına girdi. `GA_SM_ALT` imzada yoktu; tt15'in 101–200. nesilleri (SM 0.04) varsayılan
  imzanın önbelleğine yazılmıştı, SM 0.05 koşusu onları okurdu. Yeni imza `fa691a55c547` (SM 0.05).

tt15 200. nesil nüfusu SM ≥ 0.05 + C_lβ ≤ −0.015 + firar oku ≤ 45° ile yeniden değerlendirildi: **0/200 geçerli**
(SM düşük 135, firar oku 130, C_lβ payı 13). 30°/45°/60° ve −0.01/−0.015/−0.02 eşiklerinin hiçbirinde süre lideri ailesinden
geçen yok. Nüfus iki kısıtta da yanlış ailede yoğunlaştığı için tt15'ten dal yerine sıfırdan koşu (tt16) daha temiz.

## Danışman geri bildirimi (sunum 14.11.2026) — dört madde (26–27 Kasım)

Hocanın maddeleri: (1) dosya/figür/tablo düzeni, (2) etkili algoritma parametrelerinin etkisi, (3) ANN/DNN gibi başka
bir yöntemle tutarlı sonuç alınabilir mi, (4) Pareto eğrilerinin önerdiği geometriler ile Chupito arasındaki fark,
özellikle fiziksel çıktılar bağlamında.

### Madde 1 — klasör düzeni
- `03_cikti/ga/kosular/<koşu>/` (csv, durum, log, son nüfus, sıra, `yedek/`, `izleme/`, `dinamik.txt`),
  `deneyler/deney1/<dal>/`, `deneyler/govde_bicimi/<dal>/`, `deneyler/vekil_ga/`, `deneyler/vekil_parametre/`,
  `iptal/` (tt5, tt10_hatali_66, tt15_dal); `03_cikti/figurler/` (ga, geometri, rapor, pareto_<koşu>, vekil,
  parametre_etkisi), `03_cikti/tablolar/` (bütün sonuç tabloları), `03_cikti/vekil/` (ANN modelleri ve günlükler).
- Taşıma `02_kod/klasor_duzenle.py` ile (izlenen dosyalar `git mv`); eşleme `03_cikti/tablolar/tasima_esleme.csv`.
  Bu dosyadaki eski bölümlerde geçen `izleme_<koşu>/…` yolları artık `kosular/<koşu>/izleme/…`.
- Okuyan betikler (`ga_izle`, `nesil_raporu`, `uygun_bolge`, `ga_dogrula`, `kuyruksuz_test`) `02_kod/yollar.py` ile
  hem yeni hem eski düz düzeni bulur. tt16 (çalışan koşu) ve `onbellek/` taşınmadı.
- AÇIK İŞ (tt16 bitince): `ga.py` hâlâ düz yola yazıyor ve ön eleme kaynaklarını (`ON_KAYNAK`: tt10, tt11, deney1)
  düz yoldan okuyor. tt16 `--devam` ile yeniden başlarsa bu kaynaklar kaybolmasın diye eski yerlerde sabit bağlar
  (hardlink, .gitignore'da) duruyor. tt16 bitince: `ga.py` yolları `yollar.py`'ye geçirilecek, tt16 taşınacak,
  sabit bağlar silinecek, `evaluation_log_viewer.py` `yollar.kosular()` ile bütün koşuları listeleyecek.

### Madde 4 — Pareto cephesi, önerilen geometriler ve Chupito (tt15, 200 nesil)
Betik `02_kod/pareto_chupito.py`; figürler `03_cikti/figurler/pareto_temel_tarama_15/` (izdusumler, planformlar,
cephe_fiziksel), tablolar `03_cikti/tablolar/pareto_temel_tarama_15_{secilen,cephe}.csv`. Chupito aynı modelle ve aynı
ekipmanla (HD FPV, +13 g) değerlendirildi. 8124 geçerli tasarımın 4B cephesi 133 tasarım; bunların 72'si Chupito'ya
dört amaçta birden baskın.

| | Chupito | süre lideri | irtifa lideri | genel lider = diz | dönüş lideri |
|---|---|---|---|---|---|
| S (m²) / AR | 0.152 / 4.1 | 0.109 / 5.7 | 0.145 / 4.3 | 0.135 / 4.6 | 0.200 / 3.1 |
| kütle (g) / W/S (g/dm²) | 1181 / 78 | 1032 / 95 | 1161 / 80 | 1131 / 84 | 1361 / 68 |
| Λo | −8.7° | 15° | 35° | 35° | 28° |
| C_L seyir / V seyir / P seyir | 0.385 / 18.0 / 47 W | 0.468 / 18.0 / 38 W | 0.455 / 16.8 / 42 W | 0.471 / 16.9 / 41 W | 0.383 / 16.9 / 55 W |
| L/D seyir | 12.6 | 14.5 | 13.2 | 13.5 | 11.4 |
| SM / C_nβ / C_lβ / ζ_DR | 0.071 / 0.035 / −0.020 / 0.068 | 0.043 / 0.061 / −0.124 / 0.061 | 0.041 / 0.062 / −0.009 / 0.058 | 0.045 / 0.073 / −0.007 / 0.077 | 0.056 / 0.043 / −0.010 / 0.051 |
| süre / menzil / V_s / R_min | 132 dk / 125 km / 12.0 / 15.6 | 168 / 159 / 12.3 / 16.4 | 149 / 132 / 10.2 / 11.3 | 154 / 137 / 10.6 / 12.2 | 114 / 101 / 9.0 / 8.7 |

Fiziksel yorum:
- Açıklık bütün tasarımlarda sabit (b = 0.79 m, Chupito'dan). Bu yüzden AR ile S birbirine bağlı: "yüksek AR",
  aynı açıklıkta daha dar veter (küçük alan) demek. Cephe tek parametreli bir aileye benziyor: süre arttıkça S küçülüyor,
  AR, W/S ve L/D büyüyor, kütle azalıyor (yapı kütlesi alanla orantılı), seyir gücü 55 → 37 W iniyor; bedeli V_s
  (9 → 14 m/s, √(W/S / C_L,max)).
- Seyirde Chupito C_L 0.385 ile (L/D)max'ın altında uçuyor; cephe tasarımları aynı hızda (~18 m/s) C_L 0.45–0.48 ile
  (L/D)max noktasına yakın. Süre kazancının büyük kısmı daha az alan + daha düşük profil sürüklemesi (CST v2) + seyir
  noktası uyumu.
- V_s ile R_min cephede tek bir eğri üzerinde (izdüşümde V_s–R_min doğrusu): ikisini de belirleyen W/S ve C_L,max.
  Pratikte 4 amaç 3 bağımsız amaca iniyor. Öneri: R_min yerine bağımsız bir manevra ölçütü (ör. yatış hızı pb/2V) ya da
  3 amaç.
- Ok ikiye ayrılıyor: seyir ailesi ~15°, düşük hız ailesi üst sınırda 35°. Chupito'nun öne oku (−8.7°) cephede yok:
  öne ok nötr noktayı öne çekiyor, batarya burna sığmıyor (tt8'den beri gözlem).
- Cephe statik marjın alt sınırında (0.04–0.045; Chupito 0.071): trim sürüklemesi azalıyor, yunuslama kararlılığı ve CG
  toleransı daralıyor → tt16'da SM ≥ 0.05. Düşük hız ailesinde C_lβ ≈ −0.007 (yatışta nötre yakın) → tt16'da C_lβ ≤ −0.015.
- Planformlarda gövde firarı kırılma firarının ~255 mm gerisine uzanıyor (firar oku ~79°, Chupito 37°): hacim ve nötr
  nokta için kullanılan, içine yerleşim yapılamayan uzantı → tt16'da firar oku ≤ 45°. tt16 ile yenilenen
  karşılaştırma aşağıda.

### Madde 4 — tt16 ile yenileme (27 Kasım; tt15 + SM ≥ 0.05, C_lβ ≤ −0.015, gövde firar oku ≤ 45°, 200 nesil)
Aynı betik (`--ad temel_tarama_16 --sm_alt 0.05`); `03_cikti/figurler/pareto_temel_tarama_16/`,
`03_cikti/tablolar/pareto_temel_tarama_16_{secilen,cephe}.csv`. tt16 200. nesilde HV 0.0994 (tt15 0.110), genel PI
0.666 (tt15 0.682). 9199 geçerli tasarımın 4B cephesi 148 tasarım; 52'si Chupito'ya dört amaçta birden baskın (tt15
72/133). Genel lider tt16'da irtifa lideri ve diz noktasıyla aynı tasarım.

| | Chupito | süre lideri | genel = irtifa = diz | dönüş lideri | Chupito'ya baskın, en benzer |
|---|---|---|---|---|---|
| S (m²) / AR | 0.152 / 4.1 | 0.109 / 5.7 | 0.121 / 5.2 | 0.193 / 3.2 | 0.135 / 4.6 |
| kütle (g) / W/S (g/dm²) | 1181 / 78 | 1035 / 95 | 1076 / 89 | 1350 / 70 | 1125 / 84 |
| Λo / gövde firar oku | −8.7° / 37° | 28° / 39° | 27° / 24° | 23° / −40° | 16° / −15° |
| C_L seyir / P seyir / L/D seyir | 0.385 / 47 W / 12.6 | 0.473 / 37 W / 14.5 | 0.478 / 40 W / 13.5 | 0.411 / 53 W / 11.6 | 0.439 / 42 W / 13.4 |
| C_L,max | 0.86 | 0.87 | 1.09 | 1.34 | 1.10 |
| SM / C_nβ / C_lβ / ζ_DR | 0.071 / 0.035 / −0.020 / 0.068 | 0.080 / 0.036 / −0.018 / 0.059 | 0.080 / 0.033 / −0.016 / 0.051 | 0.063 / 0.039 / −0.017 / 0.051 | 0.080 / 0.031 / −0.016 / 0.056 |
| süre / menzil / V_s / R_min | 132 dk / 125 km / 12.0 / 15.6 | 169 / 159 / 13.2 / 18.8 | 161 / 144 / 11.4 / 14.1 | 118 / 103 / 9.2 / 9.0 | 149 / 138 / 11.0 / 13.1 |
| PI genel | 0.528 | 0.619 | 0.666 | 0.610 | 0.647 |

tt15'e göre fiziksel değişim:
- Üç yeni kısıt üç sınır davranışını kaldırdı. SM cephede 0.05–0.10, medyan 0.08 (= kutle.SM_HEDEF: CG yerleşimi
  hedefe oturabiliyor; alt sınırda yalnız 2 tasarım; tt15'te cephe 0.04–0.045'e dayanmıştı). Gövde firar oku medyanı
  17° (tt15'te liderlerde ~79°); dönüş lideri ve Chupito-benzeri tasarımda firar ileri yatık (−40°, −15°), yani gövde
  arkası kanat firarıyla hizalanıyor, Chupito'ya daha yakın bir planform. C_lβ cephede −0.015 sınırında yoğun (19/148
  tasarım −0.017'den büyük): yatış kararlılığı hâlâ aktif bir kısıt; tt15'teki düşük hız ailesi (C_lβ ≈ −0.007)
  artık geçersiz.
- Bedeli: süre ucu korunuyor (169 dk, tt15 168), düşük hız/irtifa ucu daralıyor: genel lider 154 → 161 dk ama V_s
  10.6 → 11.4 m/s, R_min 12.2 → 14.1 m; genel PI 0.682 → 0.666 (%2.3). Firar uzantısı kalkınca nötr nokta öne
  geliyor; aynı SM için CG öne alınıyor, trim C_L'si ve C_L,max kullanımı sınırlanıyor (genel liderde C_L,max 1.19 → 1.09).
- Ok açısı 15–33° (medyan 25°); tt15'teki iki ayrı aile (~15° ve 35°) birleşti. Chupito'nun öne oku yine yok.
- Seyir yorumu değişmedi: cephe tasarımları ~17–18 m/s'de C_L 0.44–0.48 ile (L/D)max'ta; Chupito 0.385 ile altında.
  V_s–R_min yine tek eğri üzerinde (4 amaç pratikte 3).
- Sonuç: tt16 cephesi tt15'inkinden biraz geride ama üretilebilir/uçurulabilir tasarımlardan oluşuyor; önerilen
  geometri olarak genel lider (S 0.121 m², AR 5.2, Λo 27°, 1076 g; Chupito'ya göre +22 % süre, +15 % menzil,
  −5 % V_s, −9 % R_min) ve Chupito-benzeri baskın tasarım (S 0.135 m², AR 4.6, Λo 16°) ayrıntılı incelemeye adaylar.

### Madde 2a — mevcut koşulardan parametre etkisi
Betik `02_kod/parametre_etkisi.py`; `03_cikti/figurler/parametre_etkisi/{kosular,deney1}.png`,
`03_cikti/tablolar/parametre_etkisi_{kosular,butce,deney1}.csv`. Eşit değerlendirme bütçesinde karşılaştırma; her
çiftte birden çok ayar birlikte değiştiği için etkiler yön gösterir, kesin değildir.
- Çeşitlilik mekanizmaları (tt2 → tt7, aynı tohum): geçerli çocukların gen yayılımı yalnız ε ile 0.025, rezervle
  0.027, temizlemeyle 0.05 (hepsi tek aileye çökme); modül çaprazlama + η 10 + blok mutasyonuyla 0.19–0.21. 1000
  değerlendirmede HV tt3 0.008, tt4 0.006, tt6 0.018. En etkili değişiklik çaprazlama operatörü (blok aktarımı).
- Nüfus 100 → 200 (tt9–tt10): 2000 değerlendirmede HV 0.052 (N 100) vs 0.020 (N 200). Küçük nüfus erken dönemde daha
  hızlı ilerliyor; 200'ün gerekçesi uzun dönemde çeşitlilik/niş kapasitesi (tt9 18 nesilde kesildi, uzun dönem
  karşılaştırması yok; tohumlar farklı).
- Ön eleme + ε nabzı + geniş kutu (tt10 → tt11): HV 5000'de 0.058 → 0.072, 10 000'de 0.094 → 0.109, 20 000'de eşit
  (0.117–0.119). Geçerli çocuk oranı ilk 20 nesilde %20 → %25, son 20 nesilde %23 → %34 (ön eleme etkisi). Yakınsamayı
  hızlandırıyor, tavanı değiştirmiyor.
- Kısıt kuralı (deney1, 2 tohum, 15 nesil): HV nabız 0.1220/0.1219, Deb 0.1204/0.1219, IDEA 0.1206/0.1197; farklar
  tohumlar arası oynamayla aynı büyüklükte.
- tt12–tt15: HV farkları algoritmadan değil kısıt kümesinden (CST profilleri, h/w, ζ_DR, FPV) geliyor.

### Madde 3 — ANN (MLP) vekil ile tutarlılık
Betikler `02_kod/vekil.py` (eğitim, sınama), `vekil_ga.py` (vekil üstünde aynı GA), `vekil_iyilestir.py` (uyarlamalı
örnekleme), `vekil_karsilastir.py`; tablolar `03_cikti/tablolar/vekil_{dogruluk,ogrenme_egrisi,iyilestirme,tutarlilik,cephe_geometri}.csv`,
figürler `03_cikti/figurler/vekil/`. Modeller `03_cikti/vekil/*.joblib` (git dışında).
- Vekil: 28 sürekli gen (0–1) + 4 profilin one-hot kodu → 23 büyüklük (amaçlar, kısıt büyüklükleri, geometri);
  scikit-learn MLP (256-256-128), 5 ağlık topluluk; ayrıca "performans hesaplanabilir" ve "tt15 kısıtlarıyla geçerli"
  sınıflandırıcıları. Veri: tt15 + tt16 önbelleği, 44 477 tekil tasarım (22 943'ünde performans var).
- Doğruluk (tt15'in %10'u, aynı koşu): R² süre 0.92, menzil 0.993, V_s 0.957, R_min 0.955; SM 0.92, C_lβ 0.98, ζ 0.92.
  Başka koşuya (tt16, kutu aynı, bölge farklı) genelleme düşüyor: süre 0.81, V_s 0.88, SM 0.36. Geçerlilik
  sınıflandırıcısı tt15'te AUC 0.91 (duyarlılık 0.59), tt16'da AUC 0.87 (duyarlılık 0.18). Öğrenme eğrisi: süre R²
  1000 örnekte 0.11, 18 679'da 0.73 (tt16 sınaması) — vekil için on binlerce AVL örneği gerekiyor, yani vekil AVL
  GA'sının yerini değil, onun verisini kullanan hızlı bir ikinci araç olabilir. Tahmin ~0.13 ms/tasarım
  (AVL + XFOIL birkaç saniye).
- İlk vekil üstünde GA (tt15 ayarları, 200 × 100): vekil cephesinden 60 tasarımın AVL'de 0'ı geçerli. GA vekilin
  hatalı olduğu kenar bölgeyi sömürdü (gövde h/w > 0.9: 55, yerleşim/SM: 48). Amaçların kendisi doğru tahmin edilmiş
  (hesaplananlarda menzil %1.9, V_s %1.9, R_min %4 hata); hata kısıt sınırlarında. Bilinen vekil sömürüsü.
- Uyarlamalı örnekleme (4 tur; her tur vekil GA → cepheden 60 AVL → bu tasarımlar ×3 ağırlıkla eğitime): AVL'de
  geçerli 0 → 28 → 0 → 17 → 3 / 60. Turlar arasında salınım: bir tur kısıt sınırını öğrenince GA bir sonraki hatalı
  sınıra (yerleşimde CG çok geride: performans hiç hesaplanamıyor) kayıyor. 60 örnek/tur bu sınırları kapatmaya yetmiyor.
- En iyi tur (i3) ile tt15 karşılaştırması: 17 geçerli vekil tasarımının HV'si 0.075; tt15 eşit bütçede (100 nesil)
  0.090, 200 nesilde 0.110. Eşit bütçede 17 vekil tasarımının 14'ü tt15 cephesince baskılanıyor, tt15 cephesinin 3/86
  tasarımını vekil tasarımları baskılıyor; birleşik HV 0.09046 (+%0.03). Amaç hataları süre %1.9, menzil %1.1, V_s %2.4,
  R_min %5.5. En uzun süre 161 dk, en küçük V_s 9.5 m/s (tt15 cephesinin uç değerlerine yakın).
- Geometri: vekil cephesi tt15'ten FARKLI bir aileye gidiyor. c0 452 mm (tt15 553), yk 60 mm (49), AR 5.1 (4.4),
  SM 0.08 (0.044, vekil SM'yi kısıt sınırından uzak tutuyor), profiller kök ck05 / kırılma oa213 (tt15 ck01 / cu09).
  L/D seyir benzer (13.0 / 13.3). Yani AVL tabanlı GA'nın bulduğu ailenin tek optimum olmadığı, benzer amaç
  değerlerine başka bir geometriyle de ulaşılabildiği görülüyor; ama vekilin ailesi AVL'de daha zayıf.
- Sonuç: ANN, AVL verisi üstünde amaçları %2–5 hatayla tutarlı tahmin ediyor ve cephenin aynı bölgesine (amaç uzayında
  medyan uzaklık 0.048) ulaşıyor; ancak kısıt sınırlarındaki hatası yüzünden vekil tek başına güvenilir optimum
  vermiyor, AVL doğrulaması şart. Vekili GA'da ön eleme (kNN yerine) ya da başlangıç nüfusu olarak kullanmak daha
  gerçekçi. DNN derinliğini artırmak tek başına çözüm değil (sorun veri yoğunluğu ve kısıt sınırı).

### Madde 2b — kontrollü parametre deneyi (ANN vekil üstünde)
Betik `02_kod/vekil_parametre.py`; `03_cikti/tablolar/vekil_parametre{,_ozet}.csv`,
`03_cikti/figurler/parametre_etkisi/vekil_parametre.png`; koşular `03_cikti/ga/deneyler/vekil_parametre_i3/`.
Problem tt15 (kutu, kısıtlar, ayarlar), değerlendirici uyarlamalı örneklemenin i3 vekili (AVL yerine ~0.1 ms/tasarım:
bir koşu ~4–8 dk; aynı deney AVL ile ~75 × 20 000 değerlendirme olurdu). Tek değişken (one-at-a-time), 15 varyant × 5
tohum (201–205), eşit bütçe 20 000 değerlendirme. Ölçüt: vekile göre geçerli arşivin HV'si ve en iyi genel PI.
Mutlak değerler AVL'den sapar; yalnız varyantların birbirine göre farkı yorumlanır. HV @20 000, baz 0.0762 ± 0.0045:
- **Çaprazlama operatörü en etkili parametre:** gen gen SBX (modül çaprazlama yok) HV −%33, genel PI −%8.8 (p 0.008,
  5'e 5'te ulaşılabilen en küçük p). 5000 değerlendirmede de en geride. Mevcut koşulardan (madde 2a, tt4 → tt6)
  çıkan sonuçla aynı.
- Blok mutasyonu oranı: %10 → +%13, %40 → +%9.6 (ikisinde de p 0.032); iki yönde de artış olması bazın bu tohumlarda
  düşük kaldığını da düşündürüyor; %20'nin en iyi olmadığı söylenebilir, yön belirsiz.
- Nüfus 100 (200 nesil): 5000'de HV 0.055 vs 0.041 (erken hızlı, madde 2a ile aynı), 20 000'de +%7.7 (p 0.55).
- Mutasyon η 20: −%8.7 (p 0.056, daha az keşif zararlı); η 5: +%2. SBX η 5/20: +%6.7/+%1.2. Niş σ 0.4/1.2: +%1.7/−%3.3;
  nişte ≤ 10: ~0. Rezerv %10: +%4.8. ε nabzı yok: +%9 (p 0.15). Ön eleme yok: −%3.6 (p 0.55; vekilde ön elemenin
  kazancı değerlendirme maliyeti olmadığı için küçük kalıyor).
- Genel PI'da modül çaprazlama dışındaki bütün farklar ±%3.3 içinde (tohum std ~%2–4).
- 15 karşılaştırma için çoklu sınama düzeltmesiyle yalnız çaprazlama operatörü kesin; diğerleri 5 tohumla
  ayırt edilemiyor. Sonuç: GA, çaprazlama dışındaki ayarlara karşı dayanıklı (robust); mevcut ayarlar makul.

## Düzeltme: Chupito'nun kök profili NACA 23018 değil, simetrik NACA 0009 (27 Kasım)
Kullanıcı düzeltmesi: Chupito'nun kanat kökü simetrik bir profil; NACA 23018 tanımı (3 Kasım, merkez_profil_tara:
"gövde yüksekliğine en yakın kalınlık") yanlıştı. Chupito'nun iç hacmi kanatta değil ayrı gövdesinde.
- `avl_ucan_kanat.KESIT_CHUPITO` kök → naca0009 (2 Kasım'daki ilk modeldeki simetrik merkez). `coord_seligFmt/naca0009.dat`
  eklendi (UIUC tabanında yoktu; XFOIL'in kendi NACA 0009'u, polarlar da ondan). Model dosyası değiştiği için önbellek
  imzası değişti: sonraki koşular yeni önbellekle başlar (tasarım değerleri değişmez, kütle ve boy sınırı köke bağlı değil).
- Chupito referansı (GA çözünürlüğü): 137.1 dk / 126.7 km / V_s 11.91 / R_min 15.33 → 138.0 / 128.5 / 11.89 / 15.29
  (L/D 12.6 → 12.8, C_lβ −0.019 → −0.017). Eski dosya `chupito_ref_kuyruklu_naca23018.json` olarak saklandı.
- İnce kökle Chupito modelin hacim ölçütünün altında (%62) ve HD FPV burnuna sığmıyor; bu kısıtlar GA tasarımları
  içindir, Chupito yalnız referans.
- Bütün koşularda HV ~%4, en iyi genel PI ~0.007 düşüyor, sıralama aynı: tt10 0.118→0.114 / 0.701→0.694; tt11
  0.119→0.115 / 0.700→0.692; tt12 0.132→0.127 / 0.719→0.711; tt13 0.136→0.131 / 0.721→0.713; tt14 0.105→0.101 /
  0.688→0.681; tt15 0.110→0.106 / 0.682→0.675; tt16 0.099→0.095 / 0.666→0.659. Bu dosyadaki önceki HV/PI sayıları
  eski referansla.
- `pareto_chupito.py`: Chupito artık gen kodlaması (kök kütüphanesinde 0009 yok, naca23018'le kodlanıyordu) ve
  önbellek üstünden değil, kendi köküyle değerlendiriliyor. HD FPV'li Chupito 131.5 → 132.7 dk, 125.2 → 126.9 km;
  Chupito'ya baskın cephe tasarımı tt15 72 → 67/133, tt16 52 → 49/148; tt16 genel lider Chupito'ya göre süre +%21,
  menzil +%13. Madde 4 tabloları, vekil karşılaştırması (HV 0.075/0.090/0.110 → 0.072/0.087/0.106) ve madde 2a
  tabloları yeniden üretildi; madde 2b vekil koşuları eski referansla (varyant oranları değişmez).
- `ga.chupito_genleri` (chupito=True tohum bireyi) en yakın kalın kökle (naca23018) kodlanmaya devam ediyor; Chupito'nun
  tanımı değil, yalnız başlangıç nüfusu için bir tohum.

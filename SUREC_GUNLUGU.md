# Uçan Kanat Bitirme Projesi: Süreç Günlüğü

Bu dosya projenin nasıl geliştiğini, alınan kararları ve gerekçelerini kronolojik olarak tutar. Yeni bir karar ya da önemli bir sonuç olduğunda en alta yeni bir giriş ekleyin.

---

## Projenin özeti

- **Konu:** Küçük bir RC uçan kanadın, akış analizine dayalı optimizasyonla tasarlanması. Gövde kanatla yumuşak geçişli (blended wing body) olacak.
- **Temel sorun:** Adjoint yöntemi gradyan tabanlıdır ve başlangıç geometrisine bağlı olarak yerel optimuma iner.
- **Yaklaşım:** Önce hızlı ve düşük doğruluklu bir modelle global arama yapmak, seçilen tek tasarımı sonra adjoint ile inceltmek.

**Resmi kapsam: EK-2 Proje Öneri Formu** (`EK_2-MMT_Proje_Öneri_Formu_2627G.docx`, 2026/27 Güz, 8 ay). Aşağıdaki iş paketleri forma göredir; eski "XFOIL+VLM havuzu + GA" planının yerini aldı (bkz. 2026-11-01 girişi).

| İP | Ay | İçerik | Sorumlu | Durum |
| --- | --- | --- | --- | --- |
| Ön çalışma | – | Referans geometri ve parametrik CAD (Fusion, `temiz_parametre.json`) | Abdullah | Kabul edilebilir benzerlik (2026-11-01); uç kapakları açık |
| İP-1 (%40) | 1–3 | AVL ile makro parametre taraması, ≥100 konfigürasyon, Cm=0 ve SM>0 kısıtı, senaryo ağırlıklı Performans Endeksi ile aday seçimi, Python tasarım aracı | Abdullah (katkı: Yunus Emre, Yusuf Selçuk) | Sıradaki |
| İP-2 (%50) | 3–7 | ANSYS Fluent RANS + Adjoint (mikro-geometri), rüzgar tüneli verisiyle doğrulama, stall/off-design | Yunus Emre | Başlamadı |
| İP-3 (%10) | 6–8 | Ayrıntılı model, tek yönlü FSI (SF>1.5), malzeme/üretim, imalat resimleri | Abdullah, Yusuf Selçuk | Başlamadı |

--- | --- | --- | --- |
| 1 | 1.1 | Parametrik gövde/kanat geometrisi (Python CAD) | Devam ediyor: referans geometri çıkarılıyor |
| 1 | 1.2 | Parametrik tasarımın hızlı çözümü (XFOIL + VLM, OpenVSP/VSPAERO) | Başlamadı |
| 1 | 1.3 | Genetik algoritma ile tasarım havuzundan en iyi tasarımın seçilmesi | Başlamadı |
| 2 | 2 | Seçilen tek tasarımla adjoint CFD optimizasyonu (ANSYS Fluent veya OpenFOAM) | Sonraya bırakıldı |

---

## 2026-10-22: İlk planlama

- Proje çerçevesi belirlendi: RC ölçek, tasarım parametrelerini ekip kendisi belirliyor, optimizasyon adjoint ile yapılacak.
- Yerel optimum sorununa karşı **iki kademeli strateji** önerildi: önce VLM ile global arama, ardından adjoint ile yerel inceltme.
  - Gerekçe: Literatürde kesit/profil optimizasyonu büyük ölçüde tek modlu, çok modluluk daha çok planform değişkenlerinden geliyor (Chernukhin ve Zingg 2013; Bons ve diğ. 2019).
- **Referans uçak olarak TBS Chupito seçildi:** Küçük, analizi ve üretimi ucuz; düşük hızlarda VLM kullanımı mantıklı.
- Hocaya sunulmak üzere bir plan belgesi ve 12 slaytlık bir sunum hazırlandı.

## 2026-10-23: Hoca onayı ve yöntemin netleşmesi

- **Hoca planı onayladı.**
- Karar: **XFOIL + VLM** ile Chupito tarzı bir uçak için tasarım havuzu oluşturulacak, **genetik algoritma** ile en iyi tasarım seçilecek.
- Karar: Tam akış analizi pahalı olduğu için adjoint aşamasına **tek tasarımla** geçilecek.
  - "Global en iyiyi bulduk" iddiasını desteklemek için GA, farklı tohumlarla birkaç kez çalıştırılacak.

## 2026-10-24: Düşük doğruluklu modelin ve geometri yaklaşımının belirlenmesi

- 3D kanadın hızlı çözümü için **yarı-3D yaklaşım** seçildi:
  - VLM, 3D etkileri verir: taşıma, indüklenmiş sürükleme, C_m, nötr nokta.
  - XFOIL, şerit teorisiyle her kesitin viskoz profil sürüklemesini verir.
- VLM için **OpenVSP/VSPAERO** çekirdeğinin kullanılmasına karar verildi.
- Geometri **kendi Python CAD'imizle** (CadQuery) oluşturulacak. Gerekçe: VSP'nin geometri oluşturma biçimi yerine radyüslü, yumuşak geçişli gövdeyi daha iyi tasarlayabilmek.
  - Aynı parametre seti hem CAD'i hem de analiz için OpenVSP modelini besleyecek.
- Gövde **kanatla yumuşak geçişli (BWB)** olacağı için gövde kesitleri de profil olarak ele alınacak.
- Not: VLM ve panel yöntemi aslında ampirik değil, "düşük doğruluklu (low-fidelity) potansiyel akış yöntemleri". Raporda bu terim kullanılmalı.

## 2026-10-25: Referans geometri: Chupito'dan Peregrine'e

### Referans uçağın değişmesi
- 1.1'in ilk kıstası **"aynı planform"** olarak belirlendi: Parametrik modelimiz önce mevcut uçağın planformunu yakalamalı.
- Gerçek Chupito'nun CAD verisi bulunamadı. Bunun yerine internette **Chupito klonu olarak geçen "Peregrine"** adlı 3D baskıya uygun bir tasarımın STL dosyaları bulundu.
- **Referans uçak artık Peregrine.**
  - Peregrine'in açıklığı yaklaşık **845 mm**, Chupito'nunki **800 mm**. İkisi benzer sınıftan ama birebir aynı değil.
  - Chupito'nun resmi değerleri (800 mm açıklık, ~650 g uçuş ağırlığı, 50×50×150 mm batarya yeri) yalnızca karşılaştırma için kullanılacak.
  - Yapılacak: Peregrine STL'lerinin indirildiği sayfa raporda kaynak olarak gösterilmeli.

### Montaj
- STL'ler 12 parça halinde, baskı tablasına dizilmiş ve monte edilmemiş olarak geldi.
- Parçalar **birbirine oturan kesim yüzeylerinden** ve **pim/çubuk deliklerinden** eşleştirilerek otomatik monte edildi:
  - Gövde: 03 (burun) → 04 → 07 → 08 (kuyruk, dikey dengeleyiciler, motor yatağı). Yüzey eşleşme hatası yaklaşık 0.3 mm.
  - Kanat: 02 (iç panel) + 11 (elevon) + 09 (yuvarlak uç). Delik eşleşme artığı 0.2 mm'nin altında. Diğer taraf aynalanarak üretildi.
  - Kapaklar: 01 → 04, 06 → 07.
- Monte edilen uçak, referans resimle aynı görünüyor.

### Kanadın dış yüzeyi (OML)
- Baskı detayları (menteşe çentiği, servo cebi, delikler) her kesite **CST dış zarf uydurarak** temizlendi.
- Bulgular:
  - Profil açıklık boyunca aynı: **t/c ≈ %10.2** (x/c = 0.28), en büyük kamburluk %1.9.
  - Burulma ≈ 0°, dihedral ≈ 0.2°.
  - Firar kenarı düz. Hücum kenarı kökte gövdeye doğru kıvrılıyor, uçta yuvarlanıyor.
- **Kanat STEP'i hazır:** `03_cikti/oml/kanat_sag.step`, `kanat_sol.step`. STL'ye göre medyan sapma **0.09 mm**.
- Tek profil + planform eğrilerinden oluşan **parametrik temsil** çıkarıldı (`03_cikti/oml/kanat_parametre.json`, sapma yaklaşık 0.5 mm). Bu, 1.1'deki parametrik modelin başlangıç noktası olacak.

### Gövdenin dış yüzeyi
- Gövde kesitleri karmaşık: içinden kanat çubuğu kanalı geçiyor, burunda kamera açıklığı var, kuyrukta dikey dengeleyiciler ve kanat köküne uzanan geçişler var.
- Gövde dört parça halinde kuruluyor: ana gövde, iki kök geçişi, üst ve alt dikey dengeleyici.
- İlk denemede dengeleyiciler bozuk çıktı. Sebep: Dengeleyiciler profil değil, kare uçlu düz plakalar; CST bunları temsil edemiyor.
- Kod düzeltildi, **henüz çalıştırılıp doğrulanmadı.**

### Tam uçak dış yüzeyi (OML) tamamlandı
- Gövde dört yerine üç parçadan kuruldu:
  - **Ana gövde:** Eksen boyunca kesitlerden loft. Kanat çubuğu kanalı ve delikler kapatıldı. İnce dengeleyiciler kesitlerden ayıklandı; kalın gövde-kanat geçişi gövdenin parçası olarak kaldı.
  - **Burun:** Alttaki kamera açıklığı, kamera yüzeyi hizasında kapatıldı (dış bükey zarf).
  - **Dikey dengeleyiciler:** Profil değil, kare uçlu düz plakalar. Kesit konturu doğrudan kullanıldı.
  - Gövde yüzeyindeki buruşukluklar, kesitler Fourier ve Savitzky–Golay ile yumuşatılarak giderildi.
- Kanat kökü, gövde içine düz ekstrüzyonla uzatıldı. İlk denemede loft'a ek kesit eklemek spline taşmasına yol açmıştı.
- **Sonuç:** `03_cikti/oml/ucak_oml.step` geçerli **tek bir katı**.
  - Açıklık 839 mm, uzunluk 498 mm, ıslak alan yaklaşık 3920 cm².
  - Monte edilmiş STL'nin dış yüzeyine göre sapma: medyan **0.14 mm**, %90'lık dilim 1.0 mm. Yüksek sapmalar, bilinçli olarak temizlenen detaylardan (menteşe çentikleri, servo cebi, delikler) geliyor.
- Bilinen basitleştirmeler:
  - Kanat firar kenarı kökünün arkasında, gövdeye uzanan ince etek yok (yaklaşık 15×25 mm'lik küçük bir çentik).
  - Motor ve pervane yok; gövde arka ucu düz kesik.
  - Elevonlar nötr konumda.
- `ucak_oml.stl` görselleştirme amaçlı ve tam kapalı (watertight) değil. CFD için ana dosya STEP.

### Açık noktalar
- Elevon için 11 ile 12 (ayna çifti) arasındaki seçim kesin değil.
- Dikey dengeleyici kökündeki yuvarlatmalar yaklaşık olarak modellenecek. Motor ve pervane dış yüzeye dahil değil, elevonlar nötr konumda.
- Plan belgesi yeni kararlara göre güncellenmeli: SU2/AeroSandbox yerine OpenVSP + XFOIL ve Fluent/OpenFOAM.
- Peregrine'in üst dikey dengeleyicisi düz kesik bitiyor. Gerçek Chupito'da üst uçta yumuşak bir yuvarlatma var; Peregrine'de büyük ihtimalle yazıcıya sığmadığı için yok. Chupito kullanım kılavuzundaki görseller referans alınarak **bilinçli bir değişiklik olarak** sonradan eklenecek ve Peregrine ölçeğine uyarlanacak.

### Sıradaki adımlar
1. ~~Gövde dış yüzeyini doğrulamak, kanatlarla birleştirip tam uçak STEP'ini almak.~~ Tamamlandı.
2. Chupito kılavuzundaki görsellerden üst dengeleyici ucuna yuvarlatma eklemek.
3. Bu referanstan **parametrik gövde + kanat modelini** (1.1) kurmak.

## 2026-10-26: Kuyruk sorunu, "CAD çizeri gibi" yaklaşım ve STL'deki B-rep izleri

### Sorun
- v1 dış yüzeyinde kuyrukta belirgin bozulma vardı: dalgalı yüzey, üst dengeleyici ile gövde arasında yarık, kopuk yan etekler.
- Sebep: Gövde, z-kesitlerinden tek kapalı eğri olarak loft ediliyordu. Kuyruk kesiti ise gövde, iki dengeleyici ve iki etekten oluşan dallı bir şekil; tek eğriyle ifade edilemiyor.
- Ayrıca kanat kökündeki yerel CST uydurmaları montaj detaylarıyla (kök kaburgası, cepler) bozulmuştu. Kök 1–7 mm fazla kalın, firar kenarı küttü.

### Karar: Mevcut yüzeyden kesit almak yerine CAD çizerinin kurgusunu izlemek
STL yalnızca parametreleri ölçmek için kullanılıyor; montaj detayları bilerek dışarıda bırakılıyor. v1 dosyaları `03_cikti/oml/eski_v1/` klasörüne yedeklendi, yeni çıktılar `03_cikti/oml/tasarim/` klasöründe.

- **Gövde çekirdeği** (`02_kod/govde_tasarim.py`):
  - Süper-elips kesitli loft. Ön gövdede n ≈ 2.33/2.38 sabit, kuyrukta motor çevresinde daireye (n = 2) iniyor.
  - Genişlik, üst/alt yükseklik ve merkez eğrileri STL'den uydurulup yumuşatıldı. Ön ve kuyruk bölgesinde sapma 0.05–0.3 mm.
- **Kanat** (`02_kod/kanat_tasarim.py`):
  - Tek CST profili ve planform eskizi: firar kenarı tek doğru (eğim −0.4416), hücum kenarı ölçülen eğri (kökte R ≈ 52 mm yay), ön görünüşte uca doğru +5.5 mm kıvrım.
  - Sapma medyanı 0.05 mm (v1'de 0.07). Kanat gövde içine kadar uzatıldı.
- **Dengeleyiciler:**
  - Üst: hücum kenarı rayı, dik firar kenarı ve anahtar yüksekliklerde kalınlık tablosu.
  - Alt: 6 mm planform ekstrüzyonu, kenarları tam yuvarlatılmış.
- **OCC sorunu:** Kanat–gövde fillet'i yalnızca bir tarafta oluşuyor. Sonuç, gövde yüzeyinin parametrizasyonuna (dikiş konumuna) bağlı. Aynalanmış geometride fillet hiç oluşmuyor; sol kanat bu yüzden aynalanmadan, ayrıca loft edildi.

### STL'deki orijinal CAD yüz izleri (`02_kod/brep_iz.py`)
- **Yöntem:**
  - CAD programı STL'yi yüz yüz yazmış: dosya sırasında her orijinal yüz ardışık bir blok.
  - Blok sınırları, k'yi kesen komşuluk sayısının keskin yerel minimumları; bloklar bağlı bileşenlere ayrılınca orijinal yüzler elde ediliyor.
  - Her yüz için asal eğrilik (normal farkı yöntemi) ve dış yüzey testi (ışın) yapılıyor.
- **Doğrulama:**
  - Ham parçalar montaj konumuna birebir taşındı (rms 0.0000 mm).
  - Sağ-sol simetrik yüzler çift çift ve aynı değerlerle çıkıyor.
  - Fillet yarıçapları yuvarlak tasarım değerleri olarak okunuyor.
  - Görseller `03_cikti/render/brep/` klasöründe.
- **Bulunan tasarım değerleri:**

| Özellik | Parçalar | Değer |
| --- | --- | --- |
| Kanat–gövde fillet'i (kökten kuyruğa tek zincir, üst ve alt) | 04, 07, 08 | R = 10.0 mm |
| Üst ve alt dengeleyici kök fillet'i | 07, 08 | R = 16.0 mm |
| Alt dengeleyici kenarları (6 mm plakanın tam yuvarlatması) | 08 | R = 3.0 mm |
| Üst dengeleyici tepe köşesi | 08 | R = 1.2 mm |
| Etek ucu ile motor halkası geçişi | 08 | R ≈ 25 mm |
| Gövde omzu (kapak kenarları) | 07, 01, 06 | R ≈ 34 mm |
| Burun kamera açıklığı kenarı | 03 | R = 2.0 mm |
| Kızaklar (montaj / iniş detayı) | 07 | R = 2, 4, 5 mm |

- **Yapısal bulgular:**
  - Kanat derisi her panelde tek bir loft yüzü.
  - Kuyruk gövdesi büyük ölçüde fillet yüzlerinden oluşuyor. İnce çekirdek (yarıçap ≈ 20 mm), plakalar (dengeleyiciler ve kanadın gövde içindeki aft kısmı) ve aralarındaki R16/R10 filletler kuyruğun şeklini veriyor.
  - Benim önceki tahminlerim (kanat–gövde 6 mm, dengeleyici–gövde 4 mm) gerçek değerlerin altındaydı.
- **Bilinen sınır:** Işın testi, birbirine değen montaj yüzlerini (örneğin kanat kökü birleşim yüzü) dış yüz sanabiliyor; bunlar elle ayıklanıyor.

### Sıradaki adım
Modeli bu gerçek değerlerle yeniden kurmak: R10 kanat–gövde, R16 dengeleyici–gövde, R3 ve R1.2 kenar yuvarlatmaları. Fillet'in OCC'de iki tarafta da tutması için gövde yüzeyinin topolojisi gözden geçirilecek.

---

## 2026-10-26 (gece): Parametrik model planı ve ilk parametrik OML

### Ne yapıldı
1. **Ara sürüm (`govde_tasarim.py`, artık silindi):** Uydurulmuş gövde çekirdeği üzerine gerçek fillet değerleri denendi.
   - Sağ kanat R9–R10, üst dengeleyici R16, alt dengeleyici R6 oluştu.
   - Simetri için sağ yarı kesilip aynalandı ve dikildi (`simetrik_tamamla`); bu yöntem çalışıyor.
   - Kuyruk önü ise kötü kaldı. Sebep: kuyruk elemanları (dengeleyici kökleri ve R16'lar) son parçada (08) değil, bir öndeki parçada (07, z = 0…18) başlıyor. Gövde uydurması bu bölgede fillet'lerle kirleniyordu.
2. **Kullanıcı kararı: parametrik model için tasarımcı akışı.** Model üç bölümden kuruluyor, sonra birleştirilip fillet veriliyor:
   - Gövde: yaklaşık 10 kesit arasında geçiş.
   - Kanat: iki kesit arasında kılavuz eğrili süpürme.
   - Dengeleyiciler: aşağıdan yukarı birkaç kesit ve kılavuz.
   - Kanat ve dengeleyiciler gövdenin içinde merkez çizgisinde başlıyor; içte kalan kısmı boolean birleştirmede kayboluyor.
3. **Plan (`02_kod/kesit_plani.py` → `03_cikti/oml/plan/plan.json`, görseller `03_cikti/render/plan/`):**
   - **Gövde:** 11 süper-elips kesit (z = −146 … 349). Kuyrukta n = 2.0 (daire), önde n ≈ 2.35. Kuyruk değerleri B-rep'ten ölçülen oval kesitlerden (yüz 47/53, daire uydurma sapması 0.2–0.5 mm).
   - **Burun:** 62.7°'lik eğik kamera düzlemiyle kesim, kenarda R2.
   - **Kanat:** tek CST profili. Kök kesiti simetri düzleminde. Kılavuzlar: hücum kenarı, firar kenarı, hücum kenarı yüksekliği. Gövde içinde hücum kenarı sabit z.
   - **Üst dengeleyici:** NACA 00xx kalınlık dağılımı ve STL'deki gibi küt firar kenarı (2.2–1.6 mm). Ölçülen hücum kenarı eğrisi gövdeye y ≈ 158'de iniyor.
   - **Alt dengeleyici:** R3 yarım daire kenarlı 6 mm plaka.
   - **Kılavuzların gövde yüzeyini deldiği noktalar STL ile uyumlu:**
     - kanat hücum kenarı z = 148, firar kenarı z = −125;
     - alt dengeleyici dış hattı z = −1.
4. **İlk parametrik model (`02_kod/parametrik_model.py` → `03_cikti/oml/parametrik/`):**
   - Parçaların hepsi geçerli. Tam model geçerli ve tek parça.
   - STL'ye göre sapma: ortalama 0.59 mm, %99'u 2.5 mm altında (önceki sürümde 4.6).
   - Gövde yüzeyi temiz; kuyruk önündeki eski kırışık kalktı.
   - **Fillet'ler henüz tutmuyor:** kanat–gövde ve üst dengeleyici hiç oluşmadı, alt dengeleyici R6, burun R1.
5. **Arka uç düzeltmesi:** STL'de gövde ucu ve dengeleyici firar kenarları z = −148.53'te aynı düzlemde.
   - Gövde −152'ye, dengeleyiciler −155'e uzatılıyor; fillet'lerden sonra bütün uçak −148.53'te tek düzlemle kesiliyor.
   - Kod hazır, tam model bu sürümle henüz kurulmadı.
6. **Temizlik:** Vazgeçilen iki yöntemin çıktıları ve 8 eski betik silindi (`03_cikti/oml` 795 MB'tan 167 MB'a indi).

### OCC ile ilgili öğrenilenler
- Fillet'ler dikey prizma ya da düzlem yüzeylerde tutuyor, çok kesitli loft yüzeylerinde çoğu zaman tutmuyor.
- Aynı düzlemde biten yüzler (firar kenarı = gövde ucu, kesim düzlemi = mevcut yüz) fillet ve boolean'ı bozuyor.
- Loft'ta birbirine çok yakın kesitler (1 mm) sonraki kesimleri geçersiz kılıyor.
- Simetri düzleminde tam kesmek, düzlem üzerinde yatan kenarlar yüzünden kendini kesen tel üretiyor; 0.02 mm kaydırarak kesip dikmek çalışıyor.

### Kaldığımız yer
- **Arka uç uzatmalı sürümde fillet testleri yarım kaldı:** alt dengeleyicide R16 ve R10 150 saniyede bitmedi.
  - Şüphe: gövdenin loft yüzeyi ile arka uzatma ekstrüzyonu arasındaki birleşim çizgisi.
  - Paralel deneme yapıldı: uzatmayı loft'un kendisi yaptı, tek yüzey kaldı. Sonuç: alt dengeleyicide R6 ve R16 yine oluşmadı (~70 s). Sebep birleşim çizgisi değil. Eski çekirdekte aynı plaka R6 ile tutuyordu; fark yeni gövde yüzeyinde ya da dengeleyicinin arka ucunun gövde ucundan 3 mm taşmasında aranmalı.
- **Sıradakiler:**
  1. Uzatmayı tek yüzeyle yapan sürümü test etmek.
  2. Kanat–gövde R10'un neden hiç oluşmadığını bulmak (kesişim kenarlarını incelemek).
  3. Üst dengeleyici R16 için çözüm: STL'ye sadık kalarak; gerekirse kök bölgesini prizma yüzeyli kurmak.
  4. Tam modeli kurup STL ile karşılaştırmak.

### 2026-10-26 (devam): Gövde arka ucu – motor flanşı incelemesi
- Kullanıcı tahmini: arkadaki bozulma, sonradan eklenmiş motor yuvası ekstrüzyonu ve onun fillet'inden geliyor olabilir. B-rep yüzleriyle doğrulandı (`02_kod/arka_yuz_gorsel.py`, `arka_kesit_karsilastir.py` → `03_cikti/render/stl_arka/`).
- Bor (yüz 47/53) z = 0'dan uca kadar daralan bir loft. Uçta (z = −148.5) merkez (742.4, 117.1) olan R18.5 bir çembere iniyor. Parametrik modelin bor kesitleri bununla örtüşüyor.
- Motor flanşı: bor çemberine 30×30 mm kare düzende dört vida kulağı eklenmiş, delikleri R1.3. Kulaklar uçtan öne doğru daralarak (eğimli ekstrüzyon) z ≈ −130'da bor yüzeyine karışıyor, kenarları R2 fillet'li. 45° köşegenlerdeki çıkıntılar bunlar.
- Ayrıca yanda R26 fillet (yüz 50/56, z −142…−118): kanat firar kenarı köküyle bor arasında. Parametrik modelde bu henüz yok.
- STL'de kanat ve dengeleyici kök fillet'leri uç düzleme kadar sürüyor; flanş bunların üzerine sonradan eklenmiş görünüyor (tasarımcının sırası: gövde + kanat + dengeleyici → fillet → flanş → R2).
- **Kullanıcı düzeltmesi:** asıl sorun flanş değil. Arka bölgede gövde ile motor kökünü tek bir cisim gibi uydurduğum için kesitler karışıyor. Tasarımcının kurgusu şöyle: gövde önden arkaya dengeli bir geçişle süpürülmüş, sonra kanat ve dengeleyiciler, sonra motor için dairesel bir skeç arkadan öne süpürülmüş; hepsi birleştirilip fillet verilmiş, ardından detaylandırılmış. Motor kulakları şimdilik gerekmiyor.
- STL'de gövde ile motor kökü arasında görünür bir dikiş yok; fillet teğet geçiş yapmış, bor yüzü uçtan z = 0'a kadar tek parça. Sınır ölçüyle ayrılamıyor, kurguyla yeniden kurulmalı.

### Geçiş planı v2 (`02_kod/gecis_plani.py` → `03_cikti/oml/plan/gecis_plan.json`, `03_cikti/render/plan_v2/`)
1. **Gövde (önden arkaya):** süper-elips kesitler, n sabit (2.33 üst / 2.38 alt).
   - Arka bölüm yalnızca motor çemberinin 1.5 mm dışında kalan köşegen noktalardan ölçüldü. z ≥ −80'de temiz (rms ≈ 0.1 mm); arkasında ölçümü motor kökü ve fillet belirliyor.
   - z < −80'de kılavuzlar −80'deki eğimle doğrusal sürdürüldü. Gövde uca doğru incelip motor çemberinin içine iniyor: z = −148.53'te a 10.2, b_üst 16.4, b_alt 13.8, yc 115.1.
   - Eski plandaki "n → 2.0 (daire)" geçişi kaldırıldı; o geçiş bor ölçüsünün yan etkisiydi.
2. **Motor kökü (arkadan öne):** z = −148.53'te R18.5 çember, merkez (742.4, 117.1). Düz eksen boyunca z = −33'e kadar süpürülür; gövde onu z = −43'ten itibaren tamamen içine alıyor.
3. **Kanat ve dengeleyiciler:** `kesit_plani.py`'deki planlar değişmedi.
4. **Birleştirme ve fillet sırası:** gövde ∪ motor kökü → geçiş fillet'i; ardından kanat R10 (firar kenarı–bor R26) ve dengeleyici kökleri R16.
- **Test** (`02_kod/govde_motor_dene.py`, `gecis_karsilastir.py` → `03_cikti/oml/gecis_test/`, `render/plan_v2/gecis_test_kesitler.png`):
  - Gövde ∪ motor kökü geçerli tek katı. Geçiş fillet'i R5, R10, R15, R20 ve R30'un hepsinde ~1 saniyede oluştu.
  - Gövde ile silindir neredeyse teğet kesiştiği için fillet şekli çok az değiştiriyor (R30 ile filletsiz arası en çok 0.4 mm). Geçişi asıl dengeli gövde kılavuzları sağlıyor.
  - STL'ye köşegen sapma: z > −90'da medyan 0.15–0.2 mm. z −147 … −90'da 0.9–1.15 mm; bu fark motor kulaklarından ve STL'nin altta hafif konik olmasından geliyor.
  - Burun kesiği gövdede duruyor; kenar fillet'i R2 yerine R1.5'te tuttu.
- **Firar kenarı incelemesi** (`firar_bak.py`, `render/stl_arka/firar_*.png`):
  - Dengeleyici firar kenarları küt ve düz: üstte ~2 mm, altta 6 mm; köşelerinde fillet görünmüyor.
  - Kanat firar kenarının bora birleştiği yerde yelpaze biçimli büyük bir fillet var (R26, yüz 50/56, z −142 … −118). Kullanıcı da bunu işaret etti.
### Tam model v2 (`02_kod/gecis_model.py` → `03_cikti/oml/gecis/`, görseller `03_cikti/render/gecis/`, `gecis_render.py`)
- **Sonuç:** geçerli tam katı, 3742 cm³, açıklık 840.3 mm, ~34 s. STL'ye sapma medyan 0.13 mm (eski model 0.59), %90 1.47, %99 3.77 mm.
- **Fillet'ler:** alt ve üst dengeleyici kökleri R16 (ilk kez ikisi birlikte), kanat–gövde R6 (R10 bu kurguda tutmadı), burun kenarı R1.5.
- **Bulunan OCC kuralları:**
  - Fillet şeridi dar bir uç yüzünde bitemiyor (`StartsolFailure`). Dengeleyiciler motor kökünün arka kapağını (−150.5) geçmeli ki şerit geniş kapak yüzünde bitsin; uç kenarları `z_alt` ile listeden çıkarılır.
  - Konik motor kökü (0.025 mm/mm) gövdenin altından z ≈ −39'a kadar taşıyor; alt dengeleyici kenarları koniyle sığ açıda kesişip fillet'i bozuyor. Düz silindir kullanılıyor.
  - Üst dengeleyicinin çok kesitli loft yüzeyinde fillet `TwistedSurface` ile çöküyor. Kök bölgesi (y 114 → 160) y=160 kesitinin düz ekstrüzyonu yapıldı; R16 tuttu.
  - Gövde–motor kökü R10 geçiş fillet'i üst dengeleyici fillet'ini kapak köşesinde bozuyor. Şekli ≤0.4 mm değiştirdiği için kaldırıldı (`R_GECIS = 0`).
  - Fillet sonrası bellekteki katı simetrik dikişte 4 serbest kenar bırakıyor; STEP'e yazıp geri okununca temiz dikiliyor (yedek yol eklendi).
  - Üst dengeleyici hücum kenarı artık y > 175'ten ölçülüyor (altındaki STL konturu R16 kök fillet'inin kendisi) ve aşağı düz uzatılıyor.
  - İki dengeleyicinin iç uçları y=120'de yüz yüze değiyordu; üst dengeleyici y=114'e indirildi (hacimce örtüşme).
- **Kanat firar kenarı köşesi (kullanıcı önerisi):** önce kısa firar yüzü–gövde (üstten görülen) fillet'i, sonra akış yüzeyleri–gövde.
  - Firar yüzü 1 mm yüksek olduğu için ilk fillet 1 mm'lik bir şerit oluyor (R15 tuttu). Ardından R10 akış yüzeyi fillet'i bu şeridin başında sonlanamıyor.
  - STL'de R26 yüzü 17 mm yüksek (≈ 1 mm firar + iki R10); tasarımcı muhtemelen önce R10 sonra R26 yapmış. `--kanat-iki-adim` bayrağıyla denenebilir, varsayılan kapalı.
- **Açık işler:**
  1. Üst dengeleyicide y ≈ 160–168'de prizma/loft birleşiminde ~1 mm kabarıklık.
  2. Kanat–gövde R10 (şu an R6) ve firar köşesi R26.
  3. Alt dengeleyici R3 dış hat yuvarlatması tutmuyor.
  4. Burun kenarı R2 (şu an R1.5).
  5. Motor kökü konikliği (yalnızca son ~30 mm'de).
- **Açık nokta:** motor kökü sabit R18.5 silindir varsayıldı. STL'de altta 0.023 mm/mm'lik çok hafif bir açılma var; gerekirse koniklik parametresi eklenebilir.

### Fusion 360'a geçiş denemesi (2026-10-26)
- **Gerekçe:** Açık işlerin çoğu OCC fillet hatası. Fillet'ler Fusion'da elle denenecek, parçalar Python'dan geliyor.
- **Köprü:** `02_kod/fusion/FusionKopru` eklentisi + `fusion_calistir.py` istemcisi; Fusion içinde betik çalıştırıp çıktıyı geri okur.
- **Referans geometri** (`fusion_referans_hazirla.py` → `03_cikti/fusion/`, Fusion'da `referans_kur.py`): simetri düzlemi x = 0'a kaydırıldı (x − 742.4); y ve z değişmedi.
  - STL onarımı: sol taraf parçaları aynalanırken üçgen sırası çevrilmemişti (normaller içe, hacim negatif). kanat_uc'ta kopya köşelerden sıfır alanlı üçgenler vardı. 12 STL'nin hepsi artık kapalı ve geçerli.
  - Paneller (`panel_step_cikar.py`): gecis_model kurgusuyla gövde, motor kökü, iki kanat, iki dengeleyici; fillet'siz, birleştirilmemiş, arka kesim yok (dengeleyiciler ve motor kökü z = −148.53'ün gerisine uzanıyor).
- **Bulgu:** Kanat loft'unun hacmi OCC'de 996 cm³, Fusion'da ve üçgenlenmiş mesh'te 918 cm³. OCC kanat yüzeylerinin kütle özelliklerini yanlış hesaplıyor; kanat–gövde fillet sorunlarıyla ilişkili olabilir, incelenmedi.
- **Timeline modeli** (`fusion_veri.py` → `03_cikti/fusion/model_verisi.json`, Fusion'da `fusion/model_kur.py`, belge **peregrini v1**): parçalar artık içe aktarılmıyor, Fusion özellikleriyle kuruluyor.
  - Gruplar: 1 Gövde (11 kesit eskizi + 4 kılavuz → kılavuzlu loft, burun kesimi), 2 Motor kökü (çember + ekstrüzyon), 3 Kanat (16 istasyon + hücum/firar kılavuzu → loft, YZ aynası), 4 Üst dengeleyici (kök prizması + loft, birleşim), 5 Alt dengeleyici (dış hat eskizi, simetrik ekstrüzyon), arka kesim düzlemi.
  - Kullanıcı parametreleri: `Z_SON`, `motor_R`, `motor_z_arka`, `motor_z_on`, `alt_kalinlik`.
  - Betik yeni belge açmaz; tek aşama `ASAMALAR = [...]` ile timeline'daki yerinde yeniden kurulur, gerisinde elle eklenmiş özellik varsa atlanır. STEP'ten alınmış eski "Paneller" bastırıldı.
  - Kanadın en uç istasyonu (x_uc + 0.4) atıldı: o küçük kesitle Fusion loft'u kendini kesiyor (OCC'deki yanlış hacim de muhtemelen buradan). Kanat uçtan 1.7 mm içeride küçük düz yüzle bitiyor.
  - **Kanat istasyonları seyreltildi (16 → 13):** uçta 7 istasyon (yuvarlatma), açıklıkta eşit aralıklı 3, kökte 3. Denenenler:
    - Ara istasyonsuz (10 kesit): Fusion'ın kılavuzlu loft'u profili veterle orantılı ölçeklemiyor, kalınlık −300'de 1.2 mm eksik, −100'de 2.2 mm fazla.
    - Uç istasyonları seyreltilince kılavuzlu loft kendini kesiyor.
    - Sweep (yol hücum kenarı, kılavuz firar kenarı, "ölçekle"): t/c korunmuyor (kök profiliyle uçta veter bile tutmuyor).
    - 13 kesit: gövde dışı yüzey sapması medyan 0.08 / %90 0.61 mm (16 kesit: 0.07 / 0.32). Fark kökte (x > −130).
  - **Kök bölgesi:** 16 kesitte de x > −130'da kalınlık STL'den 0.5–0.8 mm fazla. Sebep loft değil parametrik temsil: −100'de veter 205.7 (STL 203.2) ve STL'de t/c köke doğru %10.1 → %9.8'e iniyor; sabit profil varsayımı burada tam tutmuyor.
  - **Hata (düzeltildi):** "hücum" kılavuzu hücum kenarından değil veterin %50'sindeki üst yüzey noktalarından geçiyordu (`profil(x, 3)` 5 nokta döndürür, LE indisi 2; 1 alınmıştı). Yukarıdaki loft/sweep denemelerinin hepsi bu yanlış kılavuzla yapıldı; kullanıcının fark ettiği anlamsız yüzey geçişleri ve sweep başarısızlıkları büyük olasılıkla buradan.
  - **Seyrek kılavuzlar:** hücum 19 noktalı spline (uçtan kök köşesi x = −48.4'e) + gövde içinde doğru; firar 17 noktalı spline. Yoğun veriye sapma: hücum maks 0.62 / medyan 0.04, firar maks 0.06 mm. Her iki kılavuz 13 kesitin hücum ve firar noktalarından tam geçiyor. Kanat loft'u ve aynası kullanıcı isteğiyle kaldırıldı (elle kurulacak).
  - **Kanat ucu dalgası (kullanıcı: uçta STL'den uzaklaşan dalga, winglet yuvarlatmasından):** ölçüm (`03_cikti/render/kanat_uc_sapma.png`): x > −410'da sapma küçük (medyan ~0, maks ≤ 0.45 mm); büyük sapma yalnız son 10 mm'de (1.2 mm), kanat STL ucundan 1.66 mm önce küçük düz yüzle bitiyor.
    - Kılavuz nokta sınırı: 19 noktada hücum / üst / alt kılavuz yoğun veriden 0.27–0.45 mm sapıyordu → `KANAT_KILAVUZ_N` = 30 (0.08–0.10 mm). Görüntüde fark yaratmadı. `secici`'de sonsuz döngü hatası düzeltildi (en kötü nokta zaten seçiliyse küme büyümüyordu).
    - Uç istasyon dizilimi B-rep açıklık yönü eğrilik salınımıyla karşılaştırıldı (`kanat_uc_dalga.py`, `03_cikti/fusion/kanat_uc_dalga.json`): 4 kılavuz + 30 noktayla sık kosinüs dizilimi (uçta 7 istasyon) en düzgün (%8 şeritte salınım 19 → 7). Varsayılan bu (13 kesit).
    - Ucu noktada kapatma (`uc_nokta`, x_uc + 0.6 istasyonuyla kuruluyor): kanat STL ucunda biter ama yüzey kılavuzlarda bölünüyor ve son 10 mm'de sapma artıyor (+0.55 mm); kullanılmıyor.
    - Hücum kenarındaki parlama çizgisinin uca doğru incelmesi büyük olasılıkla geometrinin kendisi (uçta profil ve hücum yarıçapı küçülüyor).
  - **Kanat ucu kapağı (kullanıcının "uçak" tasarımındaki yöntem):** "uçak v24"te kanat paneli (Loft13, iki profil, kılavuzsuz) uç profilinde düz biter; uç "Winglet bölgesi" (Loft17) ayrı gövde: uç profilinin **üst yarısı** (veter çizgisiyle kapalı) → **veter düzleminde planform** (veter çizgisi + 38.6 mm dışa uzanan 6 noktalı dış hat) → **alt yarısı**, kılavuzsuz loft.
    - Uygulama (`fusion_veri.uc_kapagi`, `model_kur.kanat_uc_kapagi`): kanat loft'u x_uc + `UC_KAPAK`'ta biter; kapak profil eskizi kanadın uç yüzünde (yüz kenarları yansıtılır, veter çizgisi yüzü ikiye böler), planform düzlemi üç noktayla tam veter çizgisinden geçer (profil hafif burulmalı), planform dış hattı firar tarafında doğru, hücum tarafında spline; uç noktasında hücum ve firar kenarı buluşur.
    - Karşılaşılanlar: planform eskizi ters sırada çizilince alt yarıya eşleşme kendini kesiyor (çizim sırası hücum(x_t) → uç); kapak kanatla boolean birleştirilemiyor (veter üç kesitte aynı yerde, `ASM_INCONS_REL`) → ayrı gövde `kanat_ucu` (kullanıcının tasarımında da ayrı); gövde olarak aynalanınca bozuluyor → loft özelliği aynalanır (`kanat_ucu_sol`); teğet/pürüzsüz uç koşulu yalnız yüz kenarı kesitlerinde mümkün → serbest.
    - Kapak boyu: 50 mm'de kapak STL'den 3–5 mm şişkin; 30 ve 6 mm'de ana loft kılavuzsuz kalıyor, 9 ve 20 mm'de kapak kurulmuyor. Seçilen **12 mm** (uç istasyonları 19.6…60 korunur): uçtan 15 mm içeride sapma ≤ 0.15 mm, son 6 mm'de medyan +0.8 / maks 1.8 mm; kanat STL ucunda (x = −420.57) kapanıyor. Kapak–kanat birleşiminde teğetlik yok (görünür kırılma).
  - **Kanat iki eskizle (kullanıcının "uçak" tasarımı gibi):** panel (x_uc + 12 → x = −120) ve kök (−120 → merkez profili) ayrı iki kesitli loft'lar (`IKI_ESKIZ`, `X_KOK_KESIT`).
    - Ayrım −58.4'te (gövde yanı) panel hücum kenarının x ≈ −90'daki V dönüşünde kendini kesiyor; dönüş kök loft'una bırakıldı.
    - Yalnız hücum/firar kılavuzuyla kalınlık 2.6 mm'ye kadar sapıyor (−300'de 12.6, STL 15.2; −70'te 25.3, STL 21.7): iki kesitte Fusion kalınlığı veterle orantılı ölçeklemiyor. Kullanıcı seçimi: 4 kılavuz (`KANAT_RAYLAR`). Kalınlık STL'ye oturuyor; gövde dışı sapma medyan 0.15 / %90 0.66 (istasyonlu 0.05 / 0.19). Panel ve kök birleştirilemiyor (`ASM_INCONS_FACE`, kılavuzlar yüzleri bölüyor) → ayrı gövdeler `kanat_kok`, `kanat_kok_sol`.
  - **Uç kapağı teğet:** kanadın uç yüzü veter çizgisinden bölünür (`kanat_uc_yuz_bolme`), yarı yüzlerin kenarları loft kesiti olur → Fusion teğet uç koşulunu kabul ediyor (eskiz bölgelerinde yalnız serbest). Birleşimdeki kırılma görüntüde belirgin azaldı. Uç sapması: son 6 mm medyan +0.58 / maks 1.8 mm.
  - **Kanat ucu yükseltildi:** teşhis (`03_cikti/render/kanat_uc_teshis.png`): planform ve veter STL'ye oturuyor ama STL'de uç yukarı kalkıyor (son 12 mm'de ~1.8 mm, küçük winglet gibi); düz planformlu kapak uçta ~1–1.5 mm aşağıda ve ince. Planform düzlemi veter çizgisi ile STL uç noktasından (y = 122.87) geçecek şekilde eğildi (`uc_nokta`): son 6 mm sapma +0.49 / 1.86 → −0.26 / 0.84, x −415…−409 −0.12 / 1.22 → −0.22 / 0.67. Uç hâlâ ince (x = −418'de 0.46, STL 1.62). Yan etki: uçta firar tarafında, küt firar kenarının eğik planformun sıfır kalınlıklı firar çizgisine inerken büküldüğü ince bir şerit görünüyor (teğet ağırlığı 0.5 ve serbest koşulla da var; `UC_TEGET_AGIRLIK`).
  - **Kanat kökü gövde içinde (kullanıcı önerisi, "yunus denemesi" tasarımından):** hücum kenarı gövde yüzeyine değdiği yere (x = −48.4, z = 146; STL ölçüsü) kadar aynı; içeride oradaki eğimle (2.44) teğet bir parabolle devam edip simetri düzlemine dik varıyor. x = 0'da aynı profilin büyütülmüşü: veter 340 mm, kalınlık ~35 mm (gövde içinde). Eski "kıvrım + düz çizgi" Fusion'da G1 olmadığı için ray olarak kabul edilmiyordu.
    - Kanat 14 kesit (uç 7, açıklık 3, kök 2, iç 1, merkez 1); hücum 19, firar 18 noktalı tek parça spline (maks sapma 0.76 / 0.05 mm). Kılavuzlu loft kuruldu, ayna merkezde birleşiyor. Hacim 971.7 cm³ (iç kök büyüdüğü için).
    - Gövde dışında STL'ye sapma medyan 0.09 / %90 0.29 mm. Görsel: `03_cikti/render/kanat_kok_plani.png`, `kanat_merkezA_ust.png`.
  - **Dört kılavuz ve istasyon optimizasyonu (kullanıcı önerisi: uçta sık istasyonlar garipleşme yapıyor; kılavuzlar 3B):**
    - Kılavuzlar: hücum, firar, üst ve alt yüzeyin en kalın noktası (üst x/c 0.31, alt 0.23). Kalınlık dağılımını seyrek istasyonlarda da taşıyor. Eskiz noktaları otomatik seçiliyor (`secici`: istasyon noktaları + spline'ın yoğun veriden en çok saptığı yerler; ≤19 nokta).
    - `kanat_istasyon_dene.py` ile 9 düzen denendi (`03_cikti/fusion/istasyon_denemesi*.json`). Seçilen: uç ofsetleri 1.66 / 6 / 20 / 50 mm + açıklıkta 2 ara + kök 4 = **10 istasyon**. Gövde dışı: STL sapması medyan 0.06 / %90 0.21 mm; kalınlık hedeften maks 0.09, rms 0.02 mm; veter maks 0.92 mm. (14 istasyon + 2 kılavuz: STL 0.09 / 0.29.)
    - 3 uç istasyonlu düzenlerin bir kısmında kılavuzlu loft kurulamıyor; uçta en az 4 istasyon gerekli.
  - **Üst dengeleyici aynı yöntemle:** y düzlemlerinde kesit + 4 kılavuz (hücum, firar uzatma ucu, iki yanda x/c 0.30 kalınlık çizgisi). OCC için yapılmış kök prizması kaldırıldı; loft gövde içine (y = 114) hücum kenarının son eğimiyle uzanıyor. `ust_deng_istasyon_dene.py` ile 5 düzen; seçilen **3 istasyon** (y = 114, 178, 243): kalınlık rms 0.05, veter maks 0.39 mm. STL sapması tüm düzenlerde ~0.3 mm (fark istasyondan değil profil uydurmasından). Hacim 151.8 cm³ (gövde içindeki kök büyüdü).
  - **Kuyruk Chupito'dan (kullanıcı: Peregrine kuyruğu 3B yazıcıya sığsın diye kesilmiş):** Chupito kılavuzu s. 28 (adım 9) yandan kuyruk render'ından siluet çıkarıldı → `01_referans/chupito_kuyruk_siluet.csv`.
    - Kalibrasyon: motor ekseni y = 117.1, firar kenarı Z_SON, alt dengeleyici alt ucu Peregrine'deki gibi y = 48 → 4.75 px/mm. Bu ölçekte alt dengeleyici dış hattı Peregrine ile üst üste biniyor (bağımsız doğrulama). Gövde siluetinden ölçek uydurma tutmadı (gövdeler birebir aynı değil); motor yuvasını 37 mm kabul etmek gövdeyi büyük gösterdi (bu ölçekte yuva 34.3 mm).
    - Fark üst dengeleyicide: Chupito'da tepe 255 (Peregrine 244), hücum kenarı üstte ~17 mm önde. Üst dengeleyicinin hücum kenarı ve tepesi siluetten (`fusion_veri.chupito_ust_le`), kalınlık Peregrine STL'den ölçülen t/c ile yeni vetere ölçekli (`ust_dengeleyici_p(le_yeni, tepe_yeni)`). Hacim 156 cm³. Görsel: `03_cikti/render/kuyruk_chupito_peregrine.png`, `ust_deng_chupito_yan.png`.
    - **Motor yuvası Chupito gibi:** `motor_z_arka` = −161.5 (Z_SON − 13; `fusion_veri.MOTOR_UZATMA`). Dengeleyiciler Z_SON'da kesilecek, motor yuvası kesilmeyecek. Gerekçe: pervane diski dengeleyici firar kenarından 13 mm uzakta (Peregrine'de baskı tablası için feda edilmiş); motor 13 mm geride → CG ~1 mm geri. Yuva çapı 37 mm kaldı (Chupito ölçeğinde 34.3; motor bağlantısı ve gövde teğetliği için korundu). Görsel: `03_cikti/render/kuyruk_chupito_model.png`.
    - Üst dengeleyici ucunu yumuşatma denemesi (arka üst köşe R20 yay + tepe kenarlarına R0.6 fillet; daha büyük fillet hücum ucunda kurulmuyor) kullanıcı beğenmedi, geri alındı.
    - **Üst dengeleyici ucunu loft içinde yuvarlatma denendi, geri alındı:** tepeye yakın 5 ek istasyonla köşe yayı (R7.5, firar kenarı öne kayar) + kalınlık çeyrek elipsle incelen tepe; API ile tam yuvarlak radyus da (`ASM_ABL_CAP_COMPLEX`) denendi. Kullanıcı elle yuvarlattığı sürüme dönmek istedi: dengeleyici yeniden 3 kesitli düz tepeli loft (`kesit_uv(dz, olcek, uz)` seçenekleri kodda duruyor). Kullanıcının fillet'leri geri getirilemedi: Kavis6 (R7.5 köşe) aşama yeniden kurulurken Fusion tarafından silindi, Kavis7 (R0.78 kenar) bastırılmış ve referansları kopuk ("hedef unsur yok"). Betikle R7.5 köşe + R0.78 kenar yeniden kurma denemesinde Fusion 200 s'de yanıt vermedi, değişiklik yapılmadı.
  - **Gövde yüzey dalgalanması giderildi:** sebep kesit parametrelerinin PCHIP ile enterpolasyonu (yalnızca C1; eğrilik her anahtar kesitte sıçrıyor) ve 62 noktalı kılavuzlar. Yeni: kübik spline (C2), 8 kılavuz (üst, alt, iki yan, dört omuz 45/135/225/315°), her biri 12–13 nokta (`fusion_veri.govde_verisi`).
    - Ölçüm Fusion B-rep'inde (ana yüzde 260×48 parametre ızgarası, z yönü normal eğrilik): eğriliğin yerel ortalamadan sapması rms üst 1.04 → 0.23, yan 1.66 → 0.21, omuz 4.47 → 0.26 (1/m); eski yüzeyde anahtar kesitlerde (z = 45, 200, 275) belirgin sıçramalar vardı, yenisinde yok. Görsel: `03_cikti/render/govde_dalgalanma.png`. STL'ye sapma medyanı 0.50 → 0.36 mm. Hacim 2152.8 cm³.
    - Not: ilk ölçüm denemesi (her nokta için ışın sorgusu) sırasında Fusion çöktü; kurtarma sürümünde gövde ve `motor_z_arka` yeniden kuruldu.
  - **Gövde yan profili yumuşatıldı (kullanıcı: yandan görünüş daha düzgün olsun, Chupito referansıyla):** kılavuzda tam yan görünüş yok (s. 21, 31 perspektif; s. 28 yalnızca kuyruk, gövdeden z ≈ 15–86 görünüyor ve şekli Peregrine'den farklı). Referans "dalgasız, monoton incelme" olarak alındı.
    - Arka gövdede üst çizgide z = −80 … −10 arası S dalgası vardı. Üst çizgi (yc + b_ust), alt çizgi (yc − b_alt) ve genişlik (a) anahtar değerleri yumuşatma spline'ıyla düzeltiliyor (`govde_yumusat`, anahtar başına ≤ `GOVDE_TOL` = 1 mm; burun z ≥ 275 ve kuyruk ucu sabit).
    - B-rep z yönü eğriliğinin toplam değişimi (üst / yan / alt): eski 72.9 / 93.7 / 40.0 → C2 19.7 / 25.4 / 10.7 → yumuşatılmış 4.2 / 13.7 / 4.4. Bedeli: STL sapma medyanı 0.36 → 0.56 mm (eski PCHIP 0.50).
  - **Burun dikişi:** loft yüzünün dikişi Fusion'da ilk kılavuzun yerinde oluşuyor (kesit spline'larının başlangıç noktası değil). Kılavuz sırası alt orta çizgi başta olacak şekilde değiştirildi; dikiş artık alt orta çizgide ve burunda kamera kesiminin içinde bitiyor (z = 333). Kesit spline başlangıçları da alta alındı.
  - **Burun kesiğinde kalan şerit:** loft z = 349'daki son kesitte düz kapakla bitiyordu; kamera kesim düzlemi orada y = 136'dan geçtiği için kapağın tepesinde 4 mm'lik (80 mm²) düz şerit kalıyordu. Gövde, eğrilerin doğal devamıyla z = 353'e uzatıldı (`BURUN_UC_Z`; z = 351'de kesit tepesi kesim çizgisinin altında). Kesim yüzü artık her yandan gövde yüzeyiyle çevrili; gövdede 3 yüz kaldı (ana yüzey, burun kesim yüzü, arka kapak). Burun ucu z = 350.6 (STL 349.8).
  - **Gövde sapma haritası ve ara ölçüm denemesi:** işaretli sapma haritası (`03_cikti/render/govde_sapma_haritasi.png`): büyük sapmalar kanat / dengeleyici / kapak birleşimleri (fillet aşamasında oluşacak). Eklentisiz bölgelerde burun gerisi (z 285–320) +0.5…+1, kanat önü yanlar (z 150–260) −0.5…−1 mm.
    - z = 160, 240, 300'de STL'den süper-elips ölçümü (rms 0.23–0.28) yumuşatmaya ek veri olarak eklendi (`govde_ek_olcum`): sapma medyanı 0.62 → 0.33 mm, bölgesel hatalar yarıya indi; ama tek yumuşatma parametresi tüm gövdede gevşediği için arka gövdedeki dalga geri geldi (eğrilik değişimi üst 4.2 → 17.5). Burun anahtarları (275, 325) STL ile uyuşuyor: z = 300'deki fark gerçek şekil ayrıntısı (burun profili orada içe çökük). Görünüş öncelikli olduğundan kapatıldı (`GOVDE_EK_Z = ()`); mekanizma kodda.
    - Son hal: eğrilik değişimi (üst / yan / alt) 6.2 / 20.3 / 6.3 (başlangıç 72.9 / 93.7 / 40.0); farkın çoğu burun uzatmasının burunda eğriliği artırmasından, arka gövdedeki dalga yok. STL sapma medyanı 0.63 mm.
  - Hacimler: gövde 2144.8, kanat 921.3 (mesh ölçümü 918), üst dengeleyici 137.9, alt 57.8, motor kökü 118.8 cm³. STL'ye yüzey uzaklığı medyanı kanat 0.10, gövde 0.50 mm; diğer gövdelerin ve %90 değerlerinin büyük kısmı başka gövdenin içinde kalan kök bölgelerinden. Doğru karşılaştırma birleşimden sonra yapılmalı.


## 2026-10-29: Kanat profilinin kimliği

- Kullanıcı UIUC profil veritabanını indirdi (`coord_seligFmt/`, 1665 profil). `02_kod/profil_bul.py` kanadın CST profilini (t/c %10.2 @ x/c 0.28, kamburluk %1.87) veritabanıyla karşılaştırır (hücum kenarı (0,0), veter 1, x/c 0.005…1 kosinüs ızgarası).
- **Sonuç: MH 60 (Martin Hepperle, %10.08, uçan kanat için reflex profil).** Sapma rms %0.132, maks %0.294 veter (150 mm veterde ~0.2 / 0.44 mm); CST profilinin STL'ye kendi uyumu ~0.09 mm. Sonraki en yakınlar belirgin uzak: MH 45 (%0.227), MH 44 (%0.255), E221 (%0.308). Kalınlık ölçekli karşılaştırmada da MH ailesi önde (MH 62 ×1.11 %0.100, MH 60 ×1.02 %0.114). Çıktı: `03_cikti/profil_eslesme.json`, `03_cikti/render/profil_eslesme.png`.
- **Kuyruk (`02_kod/kuyruk_profil_bul.py`):** alt dengeleyici 6 mm düz plaka (profil değil). Üst dengeleyici simetrik, %7.8–8.6 kalın; firar kenarı z = Z_SON'da sabit ~2.3 mm kalınlıkta kesik (gerçek profil ucu kesimin gerisinde). STL kesitlerinde (y = 195, 210, 225, 238) yarı kalınlık, kesilen uzunluk Δ ortak uydurularak 153 simetrik profille karşılaştırıldı (iç boşluk / ayrım çizgisi okumaları ayıklandı). Belirgin tek eşleşme yok: S9027 (%8, Δ 6 mm) rms 0.195 mm, S9033 (%7.5) 0.218, FX 77-080 (%8) 0.219, HT 14 (%7.5) 0.221 — fark ölçüm gürültüsü mertebesinde. Sonuç: ~%8 ince simetrik kuyruk profili (Selig S90xx / HT ailesi tipi); tasarımcı standart bir profil kullanmamış da olabilir. Çıktı: `03_cikti/kuyruk_profil_eslesme.json`, `03_cikti/render/kuyruk_profil_eslesme.png`.


## 2026-10-30: Temiz parametrik model (TBS Chupito referanslı)

- **Karar (kullanıcı):** STL'yi birebir doğrulamak yerine yeni ve temiz çizim; tüm uçak, parametrik planform, yeni Fusion belgesi; referans TBS Chupito kılavuzu.
- **Referanslar:** kılavuz s. 11 üst görünüşü → `01_referans/chupito_ust_planform.csv` (800 mm açıklık; 0.4462 mm/piksel). Peregrine planformu bu görünüşe k = 0.9713 ölçekle rms 0.55 mm oturuyor (Peregrine açıklığı bu ölçekte 817: uçlar ~8 mm uzatılmış klon). Kılavuzda ölçeklenebilir gövde yan görünüşü yok (s. 21, 31 perspektif) → gövde yan profili ve kuyruk Peregrine'den k ile.
- **Çerçeve:** x açıklık (0 simetri), y yukarı (0 motor ekseni), z burun yönü (0 dengeleyici firar / gövde ucu).
- **Dosyalar:** `02_kod/temiz_parametre.json` (tek doğru kaynak), `02_kod/temiz_veri.py` → `03_cikti/temiz/temiz_verisi.json`, `02_kod/fusion/temiz_kur.py` (yeni belgede kurar, gruplar: Gövde, Motor yuvası, Kanat, Üst/Alt dengeleyici).
- **Kanat:** MH 60 (+0.5 mm küt firar; sivri firar uç kapağında loft'u bozuyordu). Chupito hücum kenarı x −290…−85 düz (ok −9.9°, sapma ±0.4 mm), firar tek doğru. Panel −290…−85 (2 kesit + hücum/firar), uç paneli −370…−290 (2 kesit + 4 kılavuz, Chupito uç eğrisi), kök geçişi −85…0 (Chupito kök fillet'i + gövde içinde teğet devam, merkezde eğim 0; 2 kesit + 4 kılavuz), uç kapağı −370…−400 (üst yarı → planform → alt yarı). Panel, uç paneli ve kök tek gövde. Kapak 110 mm uzunken (−290'dan) loft kendini kesiyordu → uç paneli eklendi. Kapakta teğet koşul bu geometride kurulmuyor (`ASM_BAD_UV_SKIN_DIR`), serbest.
- **Gövde:** Peregrine süper-elips anahtarları ×k, kuyruk ucu motor yuvası çemberi (R 17.97; Chupito'daki gibi yuva dışarı taşmıyor), yan profil yumuşatma, burun uzatması ve kamera kesimi.
- **Kuyruk:** üst dengeleyici S9027, hücum kenarı Chupito siluetinden, firar z = 0'da dik (2 kesit + 4 kılavuz). Alt dengeleyici 6 mm plaka; dış hat Chupito siluetinden, siluet gövde altına geçtiği yerde gövdemizin alt çizgisine teğet Hermite eğrisiyle bağlanır (önde basamak kalmasın).
- **Kullanıcı önerisi — uç için açılı eskiz + sweep:** yol firar/hücum, kılavuz diğeri, ölçekle/ger, dik/paralel, 0° ve 8° düzlem, raylar uçtan 0–6 mm önce bitirilerek denendi; hepsi `ASM_SWEEP_CANNOT_SPLIT_RAILS` (kılavuz uca doğru yola yakınsıyor). Uç loft kapağıyla kaldı.
- **Sonuç:** açıklık 800.1, boy 497.4 (motor yuvası dahil), yükseklik 199.5 mm. Üstten ve yandan (kuyruk) Chupito kılavuz görüntülerine oturuyor: `03_cikti/render/temiz_chupito_karsilastirma.png`, `temiz_ust_kontrol.png`.

- **Kanat iki çizgiyle (kullanıcı önerisi, `kanat.kurgu = "iki_cizgi"`):** iki eskiz (merkez x = 0 ve uç x = −290 MH 60 kesiti) + iki referans (düz hücum ve firar doğrusu) → tek loft; ayna. Profil eskizde firar tarafından veterin %98'inde dik çizgiyle kesik (`firar_kesim`; firar kalınlığı kök 0.39 / uç 0.25 mm), firar doğrusu kesim çizgisi. Planform doğrusal konikli olduğundan iki kesitli loft profili veterle orantılı taşır (eğri planformda görülen kalınlık sapması yok). Kanat gövde içinden merkeze geçer; Chupito kök fillet'i, uç yuvarlatması / winglet sonra (eski uç paneli + kapak kurgusu kodda `kurgu` ile seçilebilir). Kanat 663 cm³ (yarım), loft 4 yüz.

---

### 2026-10-30: Gövde 4 profil + 2 referans; kanat hücum kenarı kökte eğri
- Gövde (`govde.kurgu = "az_kesit"`, `kesit_z = [0, 150, 350]` + burun ucu 487.3): yalnız yan görünüş (üst/alt çizgi) referansıyla genişlik sapması büyük kaldı (5 profilde en fazla 4.5 mm, rms 1.6–1.9). Üst görünüş konturu (sağ/sol) ikinci referans eskizi olunca 3–5 profilin hepsinde sapma en fazla 0.6–0.9 mm, rms 0.2 mm (`temiz_govde_dene.py`). 4 profil seçildi. Referans eskizleri: `govde_yan_referans` (YZ), `govde_ust_referans` (XZ).
- Kanat (kullanıcı önerisi: referans eskizinde hücum kenarı eğri): `kanat.hucum_egri = {x_bas: -85, c_kok: 340}`. Hücum kenarı x = -85'ten merkeze kübik Hermite eğrisi: -85'te doğruya teğet, merkezde eğim sıfır, merkezde tam veter 340 mm. Dış panel doğrusal kalsın diye x = -85'te ara profil eklendi (3 profil + 2 referans). t/c dış panelde %10.0–10.3, kökte %10.6. Hücum kenarı Chupito planformuna x = -70/-60'ta 3–4 mm önde, dışta 0.5 mm içinde.
- Hacimler: gövde 1965.4 cm³, kanat 807.4 cm³ (her biri).

### 2026-10-30: Kanat ucu: açılı düzlemde biten süpürme
- Kullanıcı önerisiyle süpürme yapıldı: x = −290 uç profili firar doğrusu boyunca (yol) süpürülüyor. Kılavuz, Chupito uç planformundan alınan hücum kenarı: yumuşatma spline'ı, −290'da kanat hücum doğrusuna 20 mm'de teğet harmanlı. Ölçek seçeneği "scale" olduğu için veter ve kalınlık birlikte küçülüyor. x_kalkis = −350'den sonra yol ve kılavuz birlikte 5 mm yukarı kıvrılıyor (Peregrine ucu gibi). `kanat.uc_supurme`, `temiz_veri.kanat_uc_supurme`, `temiz_kur.kanat_uc_supurme`.
- Fusion kesitleri yola dik düzlemlere koyuyor; firar doğrusuna dik olduklarından ~24° açılılar. Yol x = −394'te bitince son düzlem ucu çapraz kesiyordu (−350'den sonra hücum kenarı 44 mm geride kalıyordu, kılavuz değişikliği etkisizdi). Çözüm: yol, son açılı düzlem kılavuzun ucundan (x_ray_son) geçecek kadar uzatıldı. x_ray_son = −395'te hücum kenarı Chupito'ya −390'a kadar 2 mm içinde; −399.3 kötü (−16 mm). Uç x = −409.5'te bitiyor (Peregrine −408.5).
- Açık belgeye `kanat_ayna`'dan önce eklendi: `kanat_uc_yol_kilavuz` eskizi, `kanat_uc_acili_duzlem`, `kanat_uc_supurme` (kanat_sag'a birleşik). Kanat hacmi 896.5 cm³ (her biri). Uçtaki x-dilim t/c −385 sonrası %12–16 (açılı kesitler). Karşılaştırma: `03_cikti/render/temiz_kanat_ucu.png`.

### 2026-10-30: Winglet kökü geçişi düzeltildi
- Kullanıcı uç süpürmesinin kökünde (x = −290) bir geçiş kusuru gördü. İki nedeni vardı:
  1. Hücum kılavuzu düz çizgiden Chupito spline'ına 20 mm'de harmanlanıyordu; bu, üstten görünüşte bir tümsek oluşturuyordu. Kılavuz artık hücum doğrusu − g(s); g = s³..s⁵ en küçük kareler. Başlangıçta değer, eğim ve eğrilik sıfır (G2). Chupito'ya en fazla ~2 mm.
  2. Loft'un uç profili düz (YZ) düzlemdeydi, süpürmenin kesitleri ise yola dik (~24°) düzlemlerde. Ölçek hızı farklı olduğundan dikişte yansıma kırılıyordu. Uç profili artık süpürme yolunun başına dik açılı düzlemde (`kanat_uc_kok_acili_duzlem`, `temiz_veri.kes_egik`): düz panelin o düzlemle kesiti, hücum noktası x = −229.6, firar x = −290. Loft orada bitiyor, süpürme aynı kesitten devam ediyor; render'da yansıma kesintisiz.
- Açılı düzlemdeki eskizde yuvarlama payı (0.0015 mm) spline'ı düzlem dışına çıkarıp profil oluşmasını engelledi; `nokta_listesi(duz=True)` ile noktalar eskiz düzlemine izdüşürülüyor.
- Yeni belgede (Adsız) kuruldu. Kanat 903.5 cm³ (her biri), uç x = ±409.6. Kullanıcının kaydettiği "peregrini 2 v1" eski uçla duruyor.

### 2026-10-30: Alt dengeleyici Chupito gibi omurga; artık "peregrini 2 v1" belgesinde çalışılıyor
- Kullanıcı: "her tasarımda yeni çalışma açma, peregrini v2'yi kullan". `temiz_kur.py`'ye `ASAMA_SEC` kipi eklendi: `fusion/belgede_asama.py` etkin belgede yalnız seçilen aşamayı yeniden kuruyor. Eski grup silinmiyor; bastırılıp "(eski)" adını alıyor. Hata olursa eklenenler geri alınıyor ve eski grup geri açılıyor.
- Chupito kılavuzu s. 26–27: alt dengeleyici düz plaka değil, köpük omurga (Peregrine'deki 6 mm plaka 3B baskı basitleştirmesi). Yan dış hat aynı kaldı (Chupito s. 28 silueti).
- Kesit: alt kenar yuvarlak (yarıçap = alt yarı genişlik), yanlar yukarı genişliyor (üst = 2 × alt), üst uç gövde altının 6 mm içinde.
- Alt yarı genişlik: firarda 4 mm, z = 60'ta 6 mm, buruna doğru elips gibi sıfıra iniyor (sivri burun). Bu değerler kılavuz görsellerinden tahmin; `alt_dengeleyici` parametrelerinde.
- Loft: 6 profil (z 0, 30, 60, 95, 125, 150) + burun noktası + yan görünüş alt çizgisi kılavuzu. Kılavuz spline'ı her kesitin alt noktasından geçsin diye o noktalar kılavuza eklendi; önce ASM_GUIDE_NOT_INTERSECT verdi.
- Hacim 103.8 cm³ (plaka 57.3). Alttan görünüş Chupito s. 11 alt görünüşündeki sivri mercek şekline benziyor. Gövdeye kök fillet'i yok (elle).
- Açılı düzlemli kanat ucu "peregrini 2 v1"e aktarıldı (`belgede_asama.py`, ASAMA_SEC = ["3 Kanat"]). Eski kanat "3 Kanat (eski)" grubunda bastırılmış; yeni "3 Kanat" grubu timeline sonunda. Kanat 903.5 cm³ (her biri), uç ±409.6. Sağlık hatası yok; dikişte yansıma kesintisiz (`03_cikti/render/uc_kok_peregrini2.png`).
- Alt omurgada dalga (kullanıcı ekran görüntüsü): kılavuz, dış hat noktalarına doğrusal enterpolasyonla bulunan kesit alt noktaları eklenerek oluşuyordu; fitted spline bu yüzden dalgalanıyordu. Artık alt çizgi tek bir yumuşatma spline'ı; kesit alt noktaları ve kılavuz aynı eğriden.
- Kesit daha yumuşak: süper elips alt (m = 3, yuvarlama yüksekliği 1.6 × alt yarı genişlik, omuzda eğrilik sürekli). 8 yerine 6 profil aynı kaldı.
- Alttan görünüş referansı eklendi: `alt_deng_alt_referans` (sağ/sol omuz çizgisi). Kılavuzlar: yan alt çizgi + iki omuz; hepsi burun noktasında birleşiyor. Hacim 104.0 cm³. Ara omurga grubu silindi, plaka "(eski)" bastırılmış duruyor.
- Timeline toparlandı: bastırılmış "3 Kanat (eski)" ve "5 Alt dengeleyici (eski)" grupları silindi, "3 Kanat" grubu "4 Ust dengeleyici"nin önüne taşındı. Sıra 1–5, hiçbir özellik bastırılmış ya da hatalı değil.
- Kullanıcı önerisi: alt kuyruk daha basit: yandan eskiz (Chupito dış hattı) → simetrik ekstrüzyon (`alt_kalinlik` = 10 mm) → dış hat kenarlarına `alt_yuvarlama` = 4.5 mm fillet (`alt_deng_yuvarlama`). Firar, üst ve ön (gövde içi) kenarlar keskin kalıyor. `alt_dengeleyici.kurgu = "plaka"`; omurga kodu seçenek olarak duruyor. Hacim 94.0 cm³. Omurga grubu silindi (grup silme InternalValidationError verdi; özellikler tek tek silindi).
- Alt kuyruk dış hattı sadeleştirildi (kullanıcı: "2 köşe ve 2 ara nokta"): firardan düz alt kenar (doğru, z 0…20.4), sonra 4 noktalı spline. Köşe 1 düz bölüm sonu, alt kenara teğet; köşe 2 gövde altının 1 mm içinde (z 135). Ara noktalar Chupito siluetine en küçük kareler (`temiz_veri.alt_deng_dort_nokta`): sapma en fazla 4.5, rms 2.5 mm. Gövdeye geçişteki içbükey S artık yok, eğri gövdeye açıyla giriyor. Hacim 81.4 cm³.
- Mola (2026-10-30). Kullanıcı "peregrini 2" belgesini kaydetti. Sonraki iş için kullanıcı notu: az noktalı eğrilerde teğet yönü ve ağırlığı (tutamak) da ayarlanmalı; alt kuyruk eğrisi bu yolla Chupito'ya daha yakın yapılabilir (gövdeye içbükey geçiş dahil).
- Teğetli eğri denemesi: 4 nokta + her noktada teğet yönü ve uzunluğu. Fusion dışında (cubic Hermite modeli) Chupito siluetine sapma en fazla 0.84, rms 0.44 mm (önceki 4 noktalı spline: 4.5 / 2.5). Uç 2 gövdeye teğet, içbükey geçiş. İlk deneme uydurmayı Fusion içinde binlerce spline kur/sil ile yapıyordu; 590 s sonra Fusion çöktü. Kuyruktaki iş dosyası silindi ki yeniden açılınca tekrar çalışmasın. `teget_uydur.py` artık yalnız birkaç ölçüm yapıyor (tutamak → türev ilişkisi); uydurma numpy'de.

## Ek: Dosya yapısı ve araçlar

```
btp1/
├── SUREC_GUNLUGU.md          bu dosya
├── 01_referans/peregrine/    stl_parcalar/ (parca_01..12.stl, isim_eslesmesi.txt), ust_gorunum.jpg
├── 02_kod/                   montaj*.py, kesitler.py, cst.py, kanat_*.py, govde_cad.py, vtk_render.py ...
└── 03_cikti/                 montaj/ (monte edilmiş STL'ler), oml/ (STEP ve parametreler), render/ (görseller)
```

- Kodlar **Python 3.12** ile çalışıyor (`py -3.12 betik.py`). CadQuery, Python 3.15'i desteklemiyor.
- Kullanılan paketler: CadQuery 2.8, trimesh, shapely, numpy, scipy, matplotlib, vtk.
- Plan belgesi: https://claude.ai/artifact/Hwb8R8d4uDxbnU89pYrkUc
- Hoca sunumu: https://claude.ai/artifact/HcBGneBACcWTweqVbyMpRW
- Teğetli alt kuyruk eğrisi uygulandı. Fusion tutamak uzunluğu Hermite modeliyle aynı işlemiyor: doğrudan aktarınca sapma 10.8 mm. Bu yüzden `fusion/teget_sur.py` ile Fusion dışından yavaş sürüldü: değerlendirme başına tek geçici spline (`teget_uydur.py`), ~260 değerlendirme, değişkenler 4 tutamak uzunluğu + 2 ara açı. İlk sonuçta (0.93 mm) kancalar vardı (R 0.4 mm) ve fillet tutmadı; kurulum geri alındı. Eğrilik cezası (R ≥ 15 mm) ve tutamak ≥ 5 mm ile yeniden uyduruldu.
- Sonuç: eskizde 4 fit noktası + 4 tutamak (`alt_teget.json`, `temiz_parametre.alt_dengeleyici.teget`). Siluete sapma en fazla 1.16, rms 0.73 mm. Uç 2 gövde alt çizgisine teğet, içbükey geçiş geri geldi. 10 mm kalınlık + 4.5 mm fillet tuttu, hacim 93.8 cm³.
- Kullanıcı eğriye Fusion'da elle ince düzeltme yaptı: 2. ara noktayı (z 41.9) kaldırdı, alt köşe tutamağını 10.2 mm'ye kısalttı. Sonuç 3 nokta + 3 tutamak; siluete sapma en fazla 1.46, rms 0.56 mm. Bu değerler `alt_teget.json`'a okundu, yeniden kurulumda korunuyor. Uydurma sonucu `alt_teget_uydurma.json`'da duruyor.
- `temiz_kur` ASAMA_SEC kipi başarılı kurulumdan sonra bastırılmış eski grubu siliyor, " (1)" eklerini temizliyor ve grupları kapatıyor (timeline'da pasif/açık öğe kalmasın).

### 2026-10-30: Kanat da az nokta + teğet tutamağıyla (paralel profiller, tek loft)
- Kullanıcı: "kanatta da bu yöntemi kullanalım, kök ve uç profili şimdilik paralel, wingleti uygun gördüğün şekilde". `kanat.kurgu = "teget"`.
- Hücum referansı (`kanat_hucum_referansi`, y = 0.4 düzleminde): kök eğrisi (2 noktalı spline; x = 0'da teğet −x, x = −85'te doğruya teğet) + düz hücum doğrusu (−85 … −290) + uç eğrisi (3 noktalı spline; −290'da doğruya teğet, ara nokta, uç −395). Tutamaklar `fusion/kanat_teget_sur.py` ile Fusion'da ölçülerek hedef hücum eğrisine (eski kök Hermite + doğru + uç G2 polinomu) uyduruldu: hedef→eğri < 1.5 mm. Kesitler Fusion'da örneklenen eğriden hesaplanıyor (raylar kesitlerden geçsin).
- Firar: kesitlerin firar ortalarından geçen spline (planda düz). Profiller: x = 0, −85, −290, −335, −375, −395, hepsi YZ'ye paralel; tek loft, dikiş yok. Winglet kesitleri dalga ölçümüyle seçildi (üst yüzey ikinci farkı, t/c): yoğun dizilim (−340/−370/−388/−395) uçta t/c %7.1'e düşüp dalga yaptı. −335/−375/−395 ile t/c %9.8–10.6.
- Ölçüm (B-rep dilimleri): t/c %10.1–10.5, hücum kenarı Chupito'ya ≤ 3 mm. Hacim 891.2 cm³ (her biri), uç x = ±395 (40 mm veterli küt uç yüzü). Uç kalkışı (5 mm) şimdilik yok.
- Denenip bırakılanlar:
  - Doğru–eğri birleşiminde G2 (smooth) kısıtı tutamaklarla birlikte eğrileri bozdu (kök −60'ta 12 mm). Kesitler raylarla kesişmedi, kurulum geri alındı.
  - Uç eğrisi başında eğrilik cezası −320'de 5 mm taşma yaptı. G1 sürümü kaldı.
  - Uç eğrisinin doğrudan ayrıldığı yerde (x ≈ −300) yansımada hafif bir eğrilik sıçraması görünüyor.
- Kullanıcı: "−375 profilini kaldır, etrafındaki noktaların eğimiyle çöz". Ara profil kalkınca dalga ölçüsü 0.07 → 0.02. Ama kalınlık −335 ile −395 arasında doğrusal azaldığından t/c −370…−390'da %8'e düştü.
- Uç profiline loft yön uç koşulu (eğim + ağırlık 0.5/1/2) raylı loft'ta etkisiz kaldı.
- Çözüm: uç (−395) profili 1.5 kat kalın (`kanat.uc_kalinlik_oran`), −335…−395 arasındaki kalınlık eğimi yükseliyor. t/c −380'e kadar %9.7–10.5; son 10 mm'de %12–14'e çıkıyor (Peregrine ucu gibi). Dalga ölçüsü 0.017, en düşük. Profiller: 0, −85, −290, −335, −395. Hacim 891.5 cm³.
- Hücum noktaları bağlandı (kullanıcı: "foil ile referans çizgisinin noktalarını bağla"). Referansın fit noktası olan istasyonlarda (0, −85, −290, −395) profilin hücum fit noktası `kanat_hucum_referansi`'na izdüşürülüyor ve referans noktası ona çakıştırılıyor; profil oynayınca referans da geliyor. Ara istasyonda (−335) referansın profil düzlemini deldiği nokta (`intersectWithSketchPlane`) profil eskizine alınıyor, profilin hücum noktası ona çakışık; referans oynayınca profil hücumu da geliyor. Timeline sırası: 4 profil → hücum referansı → −335 profili → firar → loft. İlk denemede loft "Profil 1 eksik" uyarısı verdi (izdüşüm profil nesnelerini yeniledi); profiller bağlardan sonra toplanınca düzeldi. Hacim 891.5 cm³, uyarı yok.
- Kullanıcı uç eğrisinin ara noktasındaki tutamağı elle düzeltti: açı +8°, uzunluk 6.4 → 6.8 mm. `kanat_teget.json`'a okundu (önceki `kanat_teget_onceki.json`), eğri yeniden örneklendi. Veri ile belge −335 hücumunda aynı (286.47). Hacim 897.0 cm³. "peregrini 2" kaydedildi (sürüm notu: kanat, az nokta + teğet tutamaklı hücum referansı).
- Not: `teget_uydur.py` gibi ölçüm betikleri ETKİN belgede geçici eskiz açıp siliyor. Bu sırada etkin belge "peregrini v6" idi; net değişiklik yok. Bundan sonra ölçümler "peregrini 2" belgesine açıkça yönlendirilmeli.

### 2026-10-30: Winglet yukarı kıvrımı (parametrik)
- Kaza: winglet'li kanat kurulumu yanlışlıkla etkin belge "peregrini v6"da çalıştı; orada bir "3 Kanat" grubunun içeriği silindi. Kullanıcı v6'yı kaydetmeden kapattı. `belgede_asama.py` artık YALNIZ "peregrini 2"de çalışıyor: gerekirse geçici etkinleştiriyor, belge açık değilse duruyor.
- Parametreler `kanat.winglet`: `kalkis` 3.3 mm, `x_bas` −355, `us` 2.3. Kıvrım x_bas'tan uca (son kesit) kalkis·s^us, x_bas'ta değer ve eğim sıfır. Değerler Peregrine STL'inden: veter ortası −395'te 3.3 mm, üs ≈ 2.3.
- Uygulama:
  - Kesitler kalkis(x) kadar yukarı kaydırılıyor.
  - Hücum uç eğrisi 3B: fit noktası yüksekliği kalkis(x), tutamağın y bileşeni kalkis'(x)·Δx.
  - Firar referansına winglet boyunca ara noktalar eklendi.
  - Profil hücum noktaları referansa `sk.include` ile (3B) bağlanıyor; `project` düzleme indirirdi.
- Sonuç ("peregrini 2", 893.9 cm³): alt sınır Peregrine ile örtüşüyor (−385: 0.07 / −0.41, −395: 1.75 / 1.93). Üst sınır uçta 1.3 mm yukarıda (7.8 / 6.4), çünkü uç profili 1.5 kat kalın. t/c −365…−375'te %9.6–9.7, uçta %13.7. `03_cikti/render/winglet_on_karsilastirma.png`.

### 2026-10-30: Gövde istasyonları az nokta + teğet tutamağıyla
- Kesitler (`govde.teget`):
  - z = 150, 350, 487: 4 noktalı kapalı fitted spline (üst, yan, alt, yan). Tutamaklar üst/altta yatay, yanlarda düşey. Üç uzunluk (üst, yan, alt) super elips kesite Fusion'da ölçülerek uyduruldu (`fusion/govde_teget_sur.py` → `govde_teget.json`); sapma en fazla 1.2 / 1.4 / 0.4 mm. Yan tutamak Fusion'da simetrik olduğundan üst ve alt yarıya aynı uzunluk düşüyor; asıl sınır bu.
  - z = 0: motor yuvası çemberi, tam çember (nokta yok).
- Referanslar (yan: üst/alt, üst: sağ/sol) aynı kaldı. 4 fit noktası referansların kesitten geçtiği noktalar.
- Loft ilk denemede "profil/ray kayıp" verdi (tutamak hareketi profil nesnelerini yeniledi); profiller en son toplanınca düzeldi.
- Sonuç ("peregrini 2"): super elips hedeften radyal sapma kesitlerde ≤ 0.3 mm, aralarda ≤ 1.1 mm (z 460). Gövde 1961.5 cm³ (önce 1965.4).
- Üst dengeleyici bozukluğu (kullanıcı fark etti): `ust_deng_kilavuzlar` içindeki −x kenar kılavuzu kaymıştı (x −10.85…+1.61; olması gereken −7.63…−1.78). Gövde bir yana şişmiş, hacim 128.2 → 141.7 olmuştu. Ne zaman olduğu belli değil (v6 kazası sırasında 141.7 görülmüştü). "4 Ust dengeleyici" veriden yeniden kuruldu: 128.2 cm³, x ±7.6, simetrik.
- Gövde referansları az nokta + teğet tutamağı (`govde.kilavuz_teget`):
  - Üst/alt (yan görünüş, `govde_yan_referans`) ve sağ/sol (üst görünüş, `govde_ust_referans`; sol sağın aynası) her biri 4 fit noktalı (z 0, 150, 350, 487) spline.
  - Tutamak yön ve uzunlukları Fusion'da ölçülerek uyduruldu (`fusion/govde_kilavuz_sur.py` → `govde_kilavuz.json`): sapma en fazla ≈ 2.1, rms 0.7–0.9 mm. Sağ/sol 3B: fit noktası yüksekliği yc, tutamak y eğimi dyc/dz.
  - Fit noktaları kesit noktalarına bağlı (`include` + çakışık; kuyrukta motor çemberine nokta-eğri çakışık). 16 kısıt/eskiz.
- Hata: veri `govde.kurgu`'yu taşımıyordu; "peregrini 2" baştan beri tek eskizli eski kılavuzlarla kurulmuştu. Düzeltildi.
- Sonuç: genişlik/üst/alt referans hedefinden ≤ 1.1 mm; radyal en fazla 1.9 mm (z 220, kesitler arası). z 470'te alt +3.3 mm, ama burun kesiminin altında kaldığı için görünmüyor. Gövde 1969.0 cm³, x ±47.2.
- Kullanıcı: gövde sapması (≤ 1.1 mm referans, ≤ 1.9 mm kesit arası) şimdilik savunulabilir. Sapmayı düşürmek için yeni nokta eklenmeyecek, yalnız tutamaklar / referans çizgileri ayarlanacak.

### 2026-10-31: Parçaları birleştirme ve fillet (sivri kenar kalmasın)
- Fusion iki kez zorlandı/çöktü: tek çağrıda birleştirme + döngüyle tüm kenarları sınıflandırıp çok sayıda fillet denemesi. Yeni düzen: her çağrıda tek işlem. `6 Birlesim` yalnız birleştirme; fillet'ler `fusion/fillet_adim.py` ile tek tek. Kenar sınıfı geometrik: dışa normaller, bir yüzün normali yönünde malzeme varsa içbükey; birleşim türü konumdan. Hatalı hesaplanan fillet geri alınıyor.
- Geometri düzeltmeleri:
  - Motor yuvası gövdenin z = 0 uç yüzünden geriye ekstrüzyon oldu (`motor_yuvasi.uctan`, govde'ye birleşik). Ayrı çember üst üste binince birleştirmede sıfır kalınlıklı şerit yüz ve manifold olmayan köşe kalıyordu. Gövde kuyrukta motor yarıçapından dar olduğundan uzun silindir yanlardan 1 mm taşıyordu; yuva artık yalnız dışarı çıkan kısım.
  - Üst kuyruk 5 mm geri alındı (`ust_deng_kaydir` −5, kullanıcı önerisi); firarı halkanın gerisinde, silindir üzerinde.
  - Üst kuyruk firarı %98'de küt kesildi (`ust_dengeleyici.firar_kesim`).
  - Kanat ve üst kuyrukta firar profil eskizinde yay (`firar_yuvarlak`; firar referansı yay tepesinden). Kalınlığı 0.25–0.6 mm olan küt firar yüzünün kenarlarına hiçbir fillet tutmuyordu; yuvarlak firarla kenar kalmadı.
  - Kullanıcı alt kuyruğu elle öne aldı (firar z ≈ 2.7) ve Kavis8'i (firar çevresi 5 mm) ekledi. Plaka ön noktası 3 mm gövde içine alındı, uç tutamağı +20° döndürüldü; gövdeye teğet girişte ince şerit oluşuyordu. Plaka yuvarlamaları (alt_deng_yuvarlama, Kavis8) bastırıldı, birleşim filletinden sonra aynı yarıçaplarla yeniden yapıldı.
- Tutan fillet'ler (`03_cikti/temiz/fillet_tarifi.json`):
  - Birleşimler: alt kuyruk–gövde 2 mm kapalı halka; kanat–gövde 8 mm (firar yayı dahil kapalı halka, sabit yarıçap; açık halkada değişken yarıçap da tutmuştu); üst kuyruk–gövde 4 mm kapalı halka.
  - Plaka: 4.5 mm (alt kenar/hücum) ve 4.9 mm (firar).
  - Burun kesimi 3 mm, motor ucu 1.5 mm.
  - Hepsi sağlıklı; kullanıcı "peregrini 2 v6" olarak kaydetti.
- Kalan keskin kenarlar: üst kuyruk tepe kapağı (y 132.4) ve kanat uç yüzleri (x ±395). Fillet (0.3 mm'de bile), değişken yarıçap ve tam yuvarlak denendi, olmadı (kapak loft'un düz uç yüzü, firar orada ~0.15 mm). Yan yüzü x = 0'da bölüp tam yuvarlak ve firardan 3 mm önde bölme de tutmadı; deneme özellikleri silindi. "Profili hücumdan böl" seçeneği kanat aşamasında hata verdi, kapatıldı (`profil_hucumdan_bol` false).
- Mola (2026-10-31). Açık işler:
  1. Uç kapaklar (üst kuyruk tepesi, kanat uçları) keskin; sonra bakılacak.
  2. Alt kuyruk firarının asıl konumu belirsiz. Veride Chupito yan siluetine göre z = 0 (gövde bitimi, üst kuyrukla aynı hizada); kullanıcı fillet için elle z ≈ 2.7'ye aldı. Üst kuyruk şimdi −5'te.

### 2026-10-31: Kuyruk firarlarının asıl konumu (Chupito kılavuzu s. 28, adım 9 yan görünüş, 300 dpi)
- Ölçek: motor yuvası silindiri çapı 109 px = 35.94 mm → 3.03 px/mm. Gövde bitimi (gövde → silindir halkası) x = 778 px.
- Üst kuyruk firarı: tepede 805 px, gövde yanında 815 px. Alt kuyruk firarı: gövde yanında 814 px, altta 806 px. İki firar aynı hizada ve hafif eğik: gövdeye yakın uç daha geride.
- Halkanın gerisinde: uçlarda ≈ 9 mm, gövde yanında ≈ 12 mm. Chupito'nun motor yuvası silindiri ≈ 24 mm uzun (modelde 12.6, Peregrine'den).
- Modelde: üst kuyruk firarı −5 (düşey), alt kuyruk +2.7 (kullanıcı elle öne aldı). Chupito'ya göre ikisi de ≈ −9…−12 olmalı.
- Uygulandı (kullanıcı onayı):
  - `kuyruk_firar`: iki kuyruğun firarı gövde yanında −12, uçta −9 mm, y'ye doğrusal (eğik), aynı hizada.
  - Motor yuvası 24 mm (`motor_yuvasi.z_arka` −24, mevcut ekstrüzyon uzunluğu değiştirildi).
  - Alt kuyruğun kullanıcı düzeltmeleri `alt_teget.json`'a işlendi: ön nokta +3 mm, uç tutamağı +20° (önceki hâl `alt_teget_kullanici_v1.json`). Kavis8 silindi; yerine fillet sırasında firar 4.9 mm.
  - Kuyruklar yeniden kuruldu, birleştirme ve fillet'ler `fillet_tarifi.json` sırasıyla tek tek uygulandı. Alt kuyruk birleşimi artık 3 mm (firar silindir üzerinde, halkadan uzak). Hepsi sağlıklı.
  - Yan görünüş kılavuzdakine benziyor: firarlar motor yuvası üzerinde, gövde bitiminin gerisinde. `03_cikti/render/kuyruk_chupito_*.png`.

### 2026-10-31: Uç kapakları denemesi; Fusion çöktü
- Fillet yerine geometrik kapak denendi (`fusion/uc_kapak.py`). Önce kanat yüzü hücum noktası ile firar ortasından geçen, açıklık yönündeki düzlemle bölündü; uç kenarı üst ve alt diye ayrıldı.
  - Kiriş boyunca yarım daire kesitlerle loft (raylar uç kenarları): oldu, ama dikişte ~10° kırık vardı. Taşma yönü yüzeye teğet yapılınca ve kesit yarım daire yerine iki uçta yüzeye teğet tutamaklı eğri olunca kırık 0–5°'ye indi.
  - Hücum burnunda (uç kenarının döndüğü yer) kesit düzlemleri hızla döndüğü için kapakta şişkinlik ve 46–82°'lik kısa kenarlar kaldı.
- Sonra bölünmüş üst/alt yüzlerle tam yuvarlak fillet denendi; iki uç birden (mutlak |x| = 395) tek çağrıda hesaplanırken Fusion 300 s'den uzun sürdü ve çöktü. Kuyruk temizlendi.
- Ders: tam yuvarlak fillet ağır; gerekirse tek uçta, kapak yüzü kesin seçilerek denenmeli. Kuyrukları Chupito yerine taşıma ve fillet'ler v8'den sonra kaydedilmemişti; kayıp olabilir, yeniden açınca bakılacak (tarif `fillet_tarifi.json`'da).

### 2026-11-01: Resmi EK-2 formu; İP-1 planı
- Kullanıcı resmi EK-2 Proje Öneri Formu'nu verdi. Resmi kapsam bu; form düzenlenmeyecek, plan ona göre yapılacak. Özeti yukarıdaki tabloda. Yöntem AVL veri seti (≥100 konfigürasyon) + senaryo ağırlıklı Performans Endeksi; GA yok. Sonra Fluent adjoint ve tek yönlü FSI.
- Kullanıcı geometrinin (ön çalışma) şimdilik yeterli olduğunu söyledi; sıradaki İP-1.
- İP-1 için teknik notlar (forma işlenmedi, uygulamada karşılanacak):
  1. AVL yalnız indüklenmiş sürüklemeyi verir. Uçuş süresi ve menzil endeksleri için XFOIL profil polarları AVL'ye (CDCL) verilecek.
  2. C_L,max ve dolayısıyla R_min AVL'den çıkmaz; XFOIL kesit C_l,max + kritik kesit yöntemiyle hesaplanacak.
  3. PI formülünde "maksimum irtifa" terimi yok; tırmanma/güç fazlası ile temsil edilip edilmeyeceği ekiple konuşulacak.
  4. Başarı ölçütleri için nicel hedef önerildi (ör. L/D'de en az %5, SM %5–10).
  5. Fluent adjoint geçiş modeliyle çalışmayabilir (dondurulmuş türbülans) – İP-2 riski.
- İlk somut adım: AVL ve XFOIL kurulumu; `temiz_parametre.json` → AVL geometri dosyası; mevcut modelin AVL'de trim, statik marj ve seyir C_L kontrolü.

### 2026-11-01: İP-1 başladı: AVL ve XFOIL kuruldu, ilk AVL çözümü
- Kullanıcı onayıyla MIT (Drela) resmi sayfalarından indirildi: `04_araclar/avl/avl352.exe` (AVL 3.52), `04_araclar/xfoil/xfoil.exe` (XFOIL 6.99). Sisteme kurulum yok; Python'dan komut satırıyla çalışıyor.
- Test: XFOIL MH 60, Re 2e5, α 3° → C_L 0.480, C_D 0.0099, C_m −0.015.
- Chupito kılavuzundan:
  - İleri ok açılı ("forward-swept"), 650 g, seyir 55 km/h (15.3 m/s), stall 35 km/h, 20 dk, menzil 30 km.
  - CG işareti kanat hücum kenarında, gövde geçişinin yanında (modelde x ≈ ±85, z ≈ 252) → başlangıç CG z = 250 mm.
- `02_kod/avl_model.py`: `temiz_verisi.json` → `03_cikti/avl/temiz.avl` (+ `.mass`).
  - Eksenler: AVL X = (Z0 − z), Y = |x|, Z = y, m.
  - Kanat 31 kesit (kök eğrisi ve uç 10 mm, düz bölge 25 mm), MH 60 AFILE, winglet kalkışı, kesit başına ~5 mm'de bir girdap.
  - Elevon Peregrine'den (açıklık 59–273 mm, menteşe %75). Dikey kuyruklar yanal için.
  - Sref 0.1399 m², Cref 0.1975 m, Bref 0.79 m (AR 4.46), kanat yüklemesi 45.6 N/m².
- `02_kod/avl_calistir.py` ilk sonuç (C_L 0.318 = 650 g, 15.3 m/s):
  - Elevonsuz: α 4.39°, C_m −0.025; nötr nokta Xnp 0.1149 m → statik marj %9.6 MAC (CG işareti tahmini makul).
  - Trim (C_m = 0): elevon −4.2° (firar yukarı, reflex), α 5.79°.
  - Her iki durumda C_Di ≈ 0.0072–0.0074, e ≈ 0.97–1.0.
- Sıradaki: XFOIL polarlarıyla profil sürüklemesi (şerit yöntemi), toplam C_D, L/D ve C_L^1.5/C_D; C_L,max için kritik kesit.
- Notlar: gövde merkez bölgesi kanat kesitleriyle temsil ediliyor (BWB), ayrı BODY yok. 300 dpi ölçümde Chupito motor yuvası ve kuyruk konumları Fusion modelinde güncellendi ama kayıt durumu belirsiz (çökme).

### 2026-11-02: AVL istasyonları, merkez gövde, GA kararı
- Planform Fusion'daki gibi kalır (tek polinom denendi: hücum kenarı 8. derecede ±3.4 mm, katsayılar anlamsız).
- AVL yarım kanat 31 istasyon: merkez gövde (y < 85) 0, 46.4 (hücum gövdeye girer), 59.4 (elevon başı); dış kanat 85 → 395 yarım kosinüs, sabit 273.1, 290, 363.9, 395. Tam kosinüs y = 85'te sahte c_l tepesi verdi (C_L,max 0.92 → 0.77); 2.5 mm referans modelle gösterildi.
- Elevon menteşesi düz: z = 0.3697·y + 68.8 (Peregrine elevon STL'si).
- S_ref ve MAC gerçek planformdan (1 mm kesit). Şerit sürüklemesine yalnız gövde dışındaki veter kısmı girer.
- Merkez gövde (y < 85) simetrik NACA 0009, tüm tasarımlarda sabit; stall ölçütü dışı. Gövde etkisi İP-2'de Fluent ile sabit düzeltme (ΔC_L0, ΔC_Lα, ΔC_m0, ΔC_mα) olarak kalibre edilecek. Tüp gövde çarpanları (Nielsen, DATCOM) uymadığı için kullanılmadı.
- Veri seti GA ile (≥100 taban). Gövde ve planform sabit ("havuzu kontrollü tutmak"). Genler kök hariç 4 istasyonda (85, 290, 363.9, 395): profil 4, burulma 4, dihedral 3 panel = 11 gen.
- Proje `abcmakine/btp-1` (özel) reposunda; `ucak_oml.step` (102 MB) hariç.

#### Açık işler (İP-1)
1. Amaç formülleri ve PI: uçuş süresi (C_L^1.5/C_D), menzil (L/D), dönüş (C_L,max ya da güvenli işletme sınırı), irtifa (itki/güç modeli gerekir: Chupito motor, pervane, batarya).
2. Kısıtlar: SM alt sınırı, trim elevonu sınırı, dihedral için yanal kararlılık (C_lβ < 0, spiral).
3. Profil kütüphanesi: 20 profil seçildi (12 refleks + 8 geleneksel, 3 C_m bandı), 9 Re polar hazır (profil_tara.py). KARAR (kullanıcı): çok Re'li puana geçilecek (Re 60k, 150k, 300k), seçim yenilenecek, rapor 5.3–5.4 güncellenecek (rapora 5.6 olarak işlendi). Mola sonrası yapılacak. M6 ve M17 koordinatları kaba.
4. Genlerin avl_model'e bağlanması: burulma, panel dihedralı, istasyon profili + polar karıştırma.
5. Duyarlılık taraması (gen başına), sonra GA (tür, nüfus, kuşak).
6. Elevon sapmasının profil sürüklemesi (elevonlu XFOIL polarları) – kullanıcı: sonra.
7. Zincirin doğrulanması: kılavuz stall hızı 9.7 m/s (model 9.0 m/s), literatür rüzgâr tüneli verisi.
8. CG: sabit SM hedefiyle tasarım başına CG yerleşimi (değerlendirilecek).
9. Performans taraması yeni (simetrik merkez) düzenle yeniden koşulacak.

### 2026-11-03: Kuyruksuz parametrik uçan kanat, kütle modeli, değerlendirme zinciri, NSGA-II
- Kullanıcı düzeltmesi: Chupito yalnız temel geometri; tüm uçak tek uçan kanat, kuyruksuz (dikey kuyruk yok), açıklık sabit 790 mm.
- `ucan_kanat_param.py`: 10 planform parametresi (burun eğrisi, kırılma, dış kanat, yuvarlak uç, teğet sürekli geçiş); Chupito zarfına uydurma, hücum RMS 1.9 mm.
- `avl_ucan_kanat.py`: 4 kontrol istasyonunda profil (koordinat karışımı), burulma, dihedral; winglet (5 gen, kök veteri = uç veteri); iç hacim ≥ %85 Chupito gövdesi.
- `merkez_profil_tara.py`: %14–20 merkez kesit profilleri (NACA 23015/23018, GOE683, DAVIS, E474, E1213); temel kök NACA 23018.
- `kutle.py`: tipik bileşenler, alanla orantılı yapı (2.05 kg/m²), batarya yuvası → ulaşılabilir CG; Chupito CG 238 mm (kılavuz 237 mm).
- Bulgu: Chupito ileri oklu planformda winglet C_nβ'yi düşürüyor; geriye ok gerekli (Λo +25°, h 80 mm → 0.021/rad).
- `performans_uk.py`: tam zincir (trimli C_L taraması, karışık polar şerit sürüklemesi, C_L,max, t, R, V_s, R_min, kısıtlar, PI). Chupito: t 114 dk, R 87 km, V_s 8.9 m/s (kılavuz 9.7), R_min 8.5 m.
- `ga.py`: NSGA-II (25 gen, 4 amaç), paralel işçiler; GA'da AVL 6×10 mm (12×5'e göre C_Di −%3, 22 kat hızlı), Pareto cephesi sonda 12×5 ile yenilenecek. Duman testi (16 tasarım) çalıştı, tasarım başına ~5–8 s.
- Spiral ölçütü kısıttan çıkarıldı (AVL viskoz C_nr'yi içermiyor), izleniyor.

#### Yarın (kalanlar)
1. Çok Re'li profil taraması bitti mi bak (`03_cikti/profil_tarama/coklu_re_log.txt`); `profil_tara.py --asama sec` ile yeni 20 profil, değişenlerin 9 Re polarları (`xfoil_polar.py --liste`).
2. Küçük GA denemesi (24 birey × 3 nesil); C_nβ ≥ 0.03 ulaşılabilir mi bak; uzun koşu için süre tahminiyle kullanıcıya SOR (onaysız başlatma).
3. Rapor: 4.3–4.4 ve 4.6'yı (çok Re kararı) yeni seçimle güncelle; 5.3'te spiral satırı "izlenir"; GA sonuçları bölümü.
4. Eşikler ekip onayı bekliyor: SM %5–15, |elevon| ≤ 8°, C_nβ ≥ 0.03, stall payı 0.9, gen aralıkları.

### 2026-11-03 (akşam): Kuyruk + uç kıvrımı, kütle kalibrasyonu, 0. neslin kurulma yöntemi
- Koşu 1 (kuyruksuz, ayrı winglet) bulguları: wingletler 30–40 mm veterli ince çubuklar (uç yuvarlak olduğundan kök veteri küçük); dışa eğik winglet açıklığı 790 mm'nin üstüne taşıyordu; GA tek bir geçerli atadan türedi (0. nesilde 48'de 1 geçerli) → tüm sonuçlar aynı aile (gen yayılımı 0.29 → 0.02–0.1).
- Değişiklikler (kullanıcı kararıyla):
  - Ayrı winglet kaldırıldı; uç paneli dihedralı −5…60° yumuşak rampalı "uç kıvrımı" (açıklık içinde kalır); dik panelin gerçek alanı kütleye.
  - Üst ve alt dikey kuyruk ayrı genlerle (h, c, λ, ok; h < 15 mm yok), AR ≤ 2, ortalama veter ≥ 40 mm.
  - Kütle: kuyruklar ince plaka 300 g/m²; yapı yoğunluğu kuyruklu Chupito'ya kalibre (CG 239.5 mm, kılavuz 237 mm); kuyruklu Chupito modelde geçerli (SM %5.4, C_nβ 0.035) ve yeni referans.
  - Burun balastı (≤ 40 g): batarya en öndeyken hedef SM'ye ulaşılamıyorsa; kütleye girer (dengesi zor tasarım elenmez, ağırlaşır).
- 0. nesil neden böyle kuruluyor (KARAR, unutma):
  - Düzgün rastgele örnekleme (LHS) uygun bölgeye neredeyse hiç düşmüyor (yeni uzayda ilk 348 tasarımda 0 geçerli; başlıca neden ulaşılamayan CG, sonra C_nβ ve iç hacim). Kısıtlar birlikte çok dar bir uygun bölge bırakıyor.
  - GA'yı rastgele nüfusla başlatınca, Deb kısıt kuralı ilk bulunan geçerli tasarımın soyunun nüfusu ele geçirmesine yol açıyor (koşu 1'de olan) → erken yakınsama, tek tasarım ailesi.
  - Bu yüzden 0. nesil iki aşamada kurulur: (1) düzgün tarama (uygunluk haritası: hangi gen hangi kısıtı belirliyor; rapor için), (2) çeşitlilik modunda uygunluk araması (geçerliler arasında yalnız gen uzayındaki uzaklık seçer; geçersizler ihlale göre) → uygun bölgenin farklı köşelerine yayılmış çok sayıda geçerli tasarım. 0. nesil bu havuzdan maximin (gen uzayında birbirine en uzak) seçilir.
  - Asıl GA'da çeşitlilik korunur: kalabalık mesafesi amaç + gen uzayında, %10 göçmen, mutasyon 2/n.
- Kullanıcı isteği: önce yalnız 0. nesli 100 üyeyle üret, EvaluationLogViewer ile aç (asıl GA sonra).

### 2026-11-03 (gece): Seyir odaklı kütle, tek kuyruk profili
- Kullanıcı düzeltmesi (kuyruk): "0009 ya da 0012'den biri işimizi görür" demişti; üst 0009 / alt 0012 ya da gen DEĞİL. Karar: iki kuyrukta da NACA 0009 (Re 40–80 bin'de c_d0 0012'den ~%30 düşük; kuyruk kaldırma için değil kararlılık için, 0012'nin yüksek c_l,max'ı gereksiz). Kuyruk profili genleri kaldırıldı → 28 gen.
- Kullanıcı düzeltmesi (kütle): Chupito'nun "~650 g uçuş ağırlığı" BOŞ (bataryasız) kütle kabul edilir; benzer gövdeler buna uyuyor (ZOHD Dart XL EV 1000 mm: boş 706 g, en çok 1350 g; AtomRC Dolphin 845 mm: 4S ~300 g batarya / 4S1P 21700 Li-ion ile ~42 dk). Seyir odaklı = büyük batarya, ağır uçak:
  - Batarya: 4S1P 21700 Li-ion (4 × 4500 mAh), 295 g, 64.8 Wh (%85 kullanılabilir = 55 Wh), 2×2 paket 75×43×43 mm (Chupito yuvası 50×50×150 mm'ye sığar; 270 g sınırı bilerek aşılır).
  - Yapı yoğunluğu bataryasız 650 g'a kalibre: 3198 g/m² (eskisi 2011).
  - Kuyruklu Chupito (yeni referans, GA çözünürlüğü): 945 g, kanat yükü 62 g/dm², SM %8 balastsız, seyir elevonu −6.5°, t 182 dk, R 169 km, V_s 10.9 m/s, R_min 12.8 m.
- Havuz (havuz2+havuz3) yeni modelle yeniden değerlendirildi → havuz4; 0. nesil buradan yeniden seçilecek.
- Kullanıcı kararı (aynı gece): batarya 6S 5 Ah Li-ion; "garanti olsun" diye yapıya ve bağlantılara pay:
  - Batarya 6S1P 21700 (5000 mAh hücre), 440 g, 108 Wh (%85 kullanılabilir = 91.8 Wh); yassı paket 145×65×24 mm (2 hücre boyuna × 3 yan yana).
  - Yapı (kanat + kuyruk) Chupito kalibrasyonunun %10 üstü (YAPI_PAY = 1.10 → 3518 g/m²); bağlantılar (yüksek akım kabloları, konnektör, montaj) +30 g, kök veterinin %50'sinde.
  - Chupito karşılığı: 1169 g, kanat yükü 77 g/dm², SM %5.9 (uzun paket CG'yi daha öne alamıyor), balastsız, elevon −5.7°, t 234 dk, R 238 km, V_s 12.0 m/s, R_min 15.6 m.
  - Havuz yeniden → havuz5.
  - havuz5: 272 tasarımın 136'sı geçerli (elenen: 116 seyir elevonu, 17 işletme bölgesi, 3 CG). 0. nesil (nesil0_100) havuz5'ten maximin: 1061–1313 g, t 181–258 dk, R 172–252 km, V_s 10.2–13.7, R_min 11.3–20.3; gen yayılımı 0.25.
  - Havuz değerlendirmesi artık her sonucu geldikçe kayda yazar; EvaluationLogViewer `--canli` (5 s yenileme, kayıt yokken bekler).
  - Açık: motor+pervane 63 g ve ESC 25 g Chupito değerleri; 1.2 kg ve 6S için gözden geçirilmeli. Elevon sınırı (8°) ağır uçakta uygun bölgeyi daraltıyor.
- Seyir noktası her tasarımın kendi (L/D)max noktası (sabit 15.3 m/s yerine): Chupito karşılığı 19.5 m/s = 70 km/h (üreticinin ~70 km/h seyri), elevon −2.6°. Motor+pervane 70 g, ESC 30 g (6S). Balast kaldırıldı (kullanıcı: denge yalnız bataryayla, ölü ağırlık yok); Chupito SM %5.2.
- havuz6: 238/272 geçerli (17 CG, 14 işletme bölgesi, 3 C_nβ); 0. nesil havuz6'dan, gen yayılımı 0.26. EvaluationLogViewer donması giderildi (değişmeyen kayıt yeniden çizilmez, yalnız görünen sekme, seçim gecikmesi, seçim korunur).
- Kullanıcı kararı: planform genişlesin (c0 300–620, ck 140–420, λ 0.3–1.2), uçağın boyu ≤ 1.2 × Chupito (506.5 → 608 mm; burun → kanat/kuyruk firarı, pervane hariç), açıklık ≤ Chupito (790 sabit, sağlanıyor). Kullanılmayan 0. nesil havuzları silindi (havuz2–5, deneme, duman_testi; git geçmişinde).
- cesit2 (çeşitlilik araması, havuz6'dan, 100 × 6): 565/700 geçerli ama yeni bölgeye ulaşamadı (ck ≤ 311). genis1: geçerli tasarımlara c0, ck, λ yeni aralıklardan LHS → 27/240 geçerli (111 CG çok geride, 70 boy, 63 C_nβ): geniş dış kanat CG'yi ve nötr noktayı geri atıyor; uzun kök uygulanabilir.
- 0. nesil: havuz6 + cesit2 + genis1 (673 geçerli) → maximin 100 (yayılım 0.24): c0 369–606, boy ≤ 606, kütle 1052–1443 g; c0 > 560: 10, ck > 320: 1, λ > 1: 2 üye.
- Eski koşular kaldırıldı (kullanıcı): cesit1, kosu1 (+doğrulama), tarama1, eski referans chupito_ref.json ve izleme klasörleri; git geçmişinde. Kalan: havuz6, cesit2, genis1 (0. neslin kaynakları), nesil0_100.
- Değerlendirme önbelleği (ga._degerlendir): 03_cikti/ga/onbellek/<model imzası>/…; imza = model dosyalarının içeriği + coz + GA çözünürlüğü; git dışı.
- ga1 (100 × 6 nesil, nesil0_100'den, performans modu): 594/700 geçerli; en iyiler 0. nesil → 6. nesil: t 256 → 285 dk, R 256 → 283 km, V_s 9.93 → 9.54 m/s, R_min 10.65 → 9.83 m (Chupito 235 / 240 / 11.96 / 15.47).
- Kullanıcı önerisi: dış kanata iki ek geçiş noktası (A, B). Ön izleme gecis_ornekleri.py → 03_cikti/ucan_kanat/gecis_ornekleri.png (martı, ters martı, kırık ok, kuş kanadı, çift sivrilme, sınırsız dalgalı). Henüz modele eklenmedi.
- İki ek geçiş noktası (A, B) — kullanıcı düzeltmesi: ilk denemede A ve B'de veter ve ok açısı da değişiyordu ("geometriyi anlamsız bozuyor") → A ve B YALNIZ dihedral geçişi: genler fa (A'nın yeri, dış kanadın 0.15–0.6'sı), fg (A–B aralığı 0.15–0.6), dihedral_d2 / dihedral_d3 (A'da ve B'de panel dihedralı değişimi, ±20°); ilk dış panel dihedralı −15…+15°, merkez −3…+3°, panel dihedralları −20…+20° (kullanıcı: pozitif ve negatif dihedral eş olasılıklı; uç kıvrımı −5…60° ayrı). Planform eski modelle aynı (nötr / herhangi bir A–B için fark 0). A ve B AVL'de kesit istasyonu. Genler 32 (28 sürekli + 4 profil).
- Eski havuzlar silindi (havuz6, cesit2, genis1; git geçmişinde). Yeni havuz `havuz`: eski 830 geçerli tasarım başlangıç, dihedral genleri tüm aralıklarından LHS, 600 tasarım.
- Genel değerlendirme (kullanıcı): 'genel' = dört senaryo PI'sının ortalaması (ağırlıklar 0.325/0.25/0.2/0.225). EvaluationLogViewer'da varsayılan senaryo; genel en iyi tabloda sarı satır, durum satırında ve amaç uzayında ★; nesil kaydında PI_genel / en_iyi_genel. Model dosyalarına dokunulmadı (önbellek geçerli).
- Kullanıcı: "süre ve menzil hiç inandırıcı değil" → kalibrasyon (performans_uk): XFOIL Ncrit 9 → 5 (27 profilin polarları yeniden), ΔC_D0 0.0015 → 0.008 (bileşenler), η 0.5 → 0.4, sürekli elektronik yükü 6 W; süre = E / min P(V), menzil = E·max V/P(V) (seyir noktası bu hızda). Dayanak: ZOHD Dart XL (~1.2 kg, 4S 3300 ≈ 49 Wh, üretici en çok 40 dk ≈ 62 W ort.), Dolphin kullanıcı bildirimi ~0.9 Wh/km.
  - Chupito karşılığı: önce 234 dk / 240 km / 0.38 Wh/km / (L/D)max 16.6 → şimdi 141 dk / 129 km / 0.71 Wh/km / 12.9; seyir 64 km/h, 45.5 W; V_s 11.9 m/s. Değerler sabit hızlı ideal seyir (rüzgâr, tırmanma, manevra yok).
- AVL kesit yerleşimi (kullanıcı: "kesit, geometride major etki yaratıp yaratmamasına göre konsun"): AVL iki kesit arasını doğrusal birleştirir, girdap şeritleri kesitlerden bağımsızdır → kesitin tek işi geometriyi tarif etmek. Eski dağılım (31 kesit, uca sıklaşan kosinüs; merkezde 4 sabit) burnu kırık çizgiye çeviriyordu (hücum sapması medyan 6.9, en çok 15 mm).
  - Yeni (KESIT_YONTEM = "uyarlamali"): zorunlu kesitler (kök, kırılma ve teğet geçişinin iki ucu, A, B, elevon uçları, uç başı, kıvrım rampası sonu, uç) + doğrusal ara değerin hücum/firar/z sapması 1 mm'nin altına inene kadar en büyük sapmaya kesit (komşuya ≥ 4 mm). Burulma ve profil karışımı kontrol istasyonları arasında doğrusal → ek kesit gerekmez.
  - Test (kesit_testi.py, havuzdan 200 geçerli tasarım, GA çözünürlüğü 6 × 10 mm, referans = tolerans 0.1 mm, ort. 38.4 kesit): uyarlamalı ort. 24.6 kesit, 9.6 s (kosinüs 31, 10.3 s); referanstan sapma p95 (kosinüs → uyarlamalı): süre 12.9 → 3.1 %, menzil 2.6 → 2.2 %, V_s 3.2 → 0.9 % (en çok 21 → 1.1), R_min 6.5 → 1.8 % (en çok 46 → 2.2), C_nβ 2.4 → 1.7 %, C_lβ 6.4 → 4.0 %, nötr nokta 0.86 → 0.34 mm, seyir elevonu 1.2 → 0.3°; geçerliliği değişen 0 / 0. Çıktılar 03_cikti/kesit_testi/c6_s10/.
  - Kalan sapma: yuvarlak ucun son birkaç mm'si (kenar dikleşir; kesit eklenemez, alanı ihmal edilebilir).
- Havuz kalibre model + uyarlamalı kesitlerle yeniden başlatıldı. Chupito ref: 137.9 dk, 127.2 km, V_s 11.87, R_min 15.24.
- havuz (yeni model: kalibre, A–B dihedral, simetrik dihedral, uyarlamalı kesit): 466/600 geçerli. Elenen: C_lβ ≥ 0 47 (çoğu güçlü anhedral, ilk panel medyan −8.5°), CG 42, C_nβ 39, işletme 6. Geçerlilerde negatif dihedral oranı panel 1/2/3: %44/41/41; martı tipi 35. Değerler: t 91–156 dk (Chupito 138), R 97–143 km (127), V_s 10.2–14.5, R_min 11.3–22.8, seyir 59–73 km/h, 40–60 W.
- Yeni modelle uygunluk taraması tarama2 (1200 LHS) başlatıldı (rapordaki kısıt haritası görselleri için).
- tarama2 (yeni model, 1200 LHS): 7 geçerli (%0.6). Elenme: ulaşılamayan CG %63, boy %23, yön kararlılığı %13.5, geometri %11, stall/elevon %10, iç hacim %8, pervane %4, C_lβ %1.6. Kısıt haritası: en belirleyici genler c0 ve xk; uzun kök (c0 > 500) CG ve boy elenmesini artırır (motor ve kütle geride), kısa burun (xk < 150) CG'yi, uzun burun (xk > 250) C_nβ ve boyu bozar; λ büyüdükçe boy; geri ok CG'yi kolaylaştırır.
- GA araçları: nesil kontrol noktası + --devam (--mutasyon, --goc), nesil_raporu.py (en iyi 10, baskın özellikler, sınıra dayanan genler). Havuzda en iyi 10: kök hep GOE683, Λo ≈ +33° (üst sınırda), kıvrım 60° (üst sınırda), C_lβ medyan −0.26 (Chupito −0.017) → C_lβ alt sınırı önerildi.
- C_lβ ≥ −0.15 kısıtı eklendi (kullanıcı onayı; Chupito −0.017'nin ~10 katı): havuzda 466 geçerliden 214'ü elendi (aşırı yatış kararlılığı) → 252; tarama2'de etkisiz (7). Mevcut kayıtlara clb_kisiti_uygula ile uygulandı (değerler kayıtta; yeniden değerlendirmeyle aynı). Çeşitlilik araması cesit3 (havuzdan, 100 × 6) ve 0. nesil başlatıldı.
- Not (kullanıcı: şimdilik mesele değil): anhedral + uç kıvrımlı tasarımların bir kısmında kanat gövde tabanının altına iniyor (cesit3 1. nesil: 239 geçerliden 40'ı, en kötü 36 mm) → göbek üstü inişte kanat önce yere değer. Yer açıklığı kısıtı ileride ele alınabilir.
- cesit3 (havuzdan, 100 × 6, çeşitlilik): birikimli geçerli 165 → 312 → 373 → 442 (nesil 1/3/4/5); en iyiler (genel PI) hafif, küçük alanlı (0.135 m²), AR 4.6, kök GOE683, Λo +25…35°, üst kuyruk yatık (ok 44°), C_nβ sınıra yakın (0.036). 0. nesil: havuz + cesit3'ten 648 geçerli → maximin 100 (nesil0_100). Asıl GA mini koşusu ga2 (100 × 10, göçmenler havuz+cesit3) başlatıldı; her nesil en iyi 10 incelenecek.
- Kullanıcı: dışarıdan göç yok, tüm havuzlar kaldırıldı (havuz, cesit3, nesil0_100, ga1, tarama2 kayıtları; git geçmişinde; önbellek ve tarama2 görselleri duruyor). Sıfırdan GA: ga2, 100 × 10, 0. nesil Chupito + 99 LHS, --goc 0.
- Kullanıcı: 0. nesil tamamen rastgele, 100 geçerli üye birikene kadar örneklensin (havuz yok). rastgele_nesil0: LHS partileri (600), AVL'siz ön eleme (geometri, boy, iç hacim; örneklerin ~%63'ü), kalan değerlendirilir; nesil0_rastgele. Sonra GA göçsüz (--goc 0) bu nesilden.
- Kullanıcı: uygunluğa göre ön seçim yerine elemeyi GA'ya bırak (uygunsuzlar nüfusta kalır, kısıtlı baskınlıkla alt sıralarda). ga2: 100 × 100, göç yok, 0. nesil tamamen rastgele ve Chupito'suz (--chupitosuz; tek uygun ata nüfusu ele geçirmesin). İzleme: ilk 5 nesil ve her 5 nesilde en iyi 10 değerlendirmesi.
- ga2 (100 × 100, göçsüz, Chupito'suz rastgele başlangıç) arka planda sürüyor; kullanıcı: bitene kadar izleme yok, bitince topluca bakılacak. 0. nesil 0/100 geçerli; 1. nesilde ilk geçerli tasarım (Chupito'dan bağımsız: Λo −11°, martıya yakın dihedral, 43° kıvrım; 98 dk, 109 km); 2. nesilde 2 geçerli. ~2.7 dk/nesil → ~4.5 saat.
  Kayıtlar: 03_cikti/ga/ga2.csv (her değerlendirme, nesil nesil), ga2_durum.json (her nesil kontrol noktası; kesilirse `py -3.12 ga.py --ad ga2 --devam --nesil <kalan> --nufus 100 --goc 0`), ga2_log.txt, izleme_ga2/ (panolar), bitince ga2_son_nufus.json. Değerlendirme: viewer --ad ga2; nesil_raporu.py --ad ga2 --nesil <g>.
- Kullanıcı: geçersizlere yeterli ceza yok gibi, geçerliler ilk rastgele zayıf atadan türüyor → ε-kısıt seçimi (ihlali ε altındakiler seçimde uygun sayılır; ε = 0. nesil ihlallerinin %20'liği, koşunun yarısında sıfıra iner, sonra kesin Deb); viewer'da PI yalnız geçerlilere. ga2 yeniden başlatıldı (100 × 100, göçsüz, Chupito'suz).
- Evrim adlandırma (kullanıcı): temel_tarama_1, 2, 3 … Notlar 03_cikti/ga/evrim_notlari.md. temel_tarama_1 (eski ga2) 16. nesilde durduruldu: ε0 ≈ 1 çok gevşek, nüfus kısıtları gevşetti (0 geçerli). Düzeltme: EPS_MAX 0.1, EPS_ORAN 0.2, ε kontrol noktasında. temel_tarama_2 başlatıldı (aynı tohum).
- temel_tarama_2 5. nesilde durduruldu (ε iyi: 38 geçerli; ama gen yayılımı 0.026, tek ata ailesi). Düzeltme: çeşitlilik rezervi %30 (maximin, rezerv de ürer). temel_tarama_3 başlatıldı.
- temel_tarama_3 10. nesilde durduruldu (rezerv nüfusu dağınık tuttu ama geçerliler tek aile). Düzeltme: temizleme ile nişleme (σ 0.6, nişte ≤ 15). temel_tarama_4 başlatıldı.
- temel_tarama_4 9. nesilde 4.5 saat takıldı: AVL bozuk geometride girdi bekliyor, zaman aşımı 120–240 s. AVL_ZAMAN = 30 s; --devam ile 8. nesilden sürdürüldü.
- temel_tarama_4 10. nesilde durduruldu (geçerliler tek gövde/dihedral; 3 niş). Düzeltme: iki fazlı evrim (faz A 15 nesil keşif), nişte ≤ 10. temel_tarama_5 başlatıldı.
- temel_tarama_5 iptal (kullanıcı keşif fazını istemedi). temel_tarama_6: modül çaprazlaması, blok mutasyonu (%10), η 10; faz yok.
- temel_tarama_6 10. nesil: 54 geçerli, 44 niş, geçerli yayılımı 0.227; modül çaprazlaması tek ata sorununu çözdü. Λo üst sınıra dayanıyor (izlenecek).
- temel_tarama_6 24. nesilde durduruldu (çeşitlilik 15. nesilden sonra azaldı). temel_tarama_7: aynı nüfustan sürdürme, nişte ≤ 5, σ 0.8, blok mutasyonu %20.
- temel_tarama_7 40. nesilde durduruldu. temel_tarama_8: 0'dan temiz koşu, tohum 37, son ayarlar; öne ok izlenecek.
- temel_tarama_8 14. nesilde durduruldu. temel_tarama_9: enine batarya yerleşimi, pay 3 mm, SM ≥ %4; tırmanma (150 W) hızı/açısı, 1000 m süresi/enerjisi; 0'dan, tohum 53.
- temel_tarama_9 18. nesilde durduruldu (genel PI 0.621). temel_tarama_10: nüfus 200, hipervolüm + senaryo PI durgunluğuyla durdurma (15 nesil, %0.5, 0.01), en çok 100 nesil, tohum 61.
- temel_tarama_10 100. nesilde bitti (64–66 ε hatası sonrası 63'ten geri sarılmış yoldan): genel PI 0.701, HV 0.1182; durma ölçütü sağlanmadı (85→100 HV +%2.8). Altı gen aralık sınırında (Λo, d, a_ok, y_k, u_lam, a_h). Temel çizgi olarak kaydedildi. Rapor 5.9'a sonuç tablosu ve değerlendirme, 5.8 notuna rastgele 0. nesil açıklaması eklendi. Açık: aralık genişletmesi ile temel_tarama_11 (ekip kararı).
- deney1 (2026-11-05/06): tt10 100. nesilden 15 nesillik 6 dal (Deb / ε nabzı 0.046 5:2 / IDEA %20 × tohum 1, 2). HV tohum ortalaması: nabız 0.1220, Deb 0.1211, IDEA 0.1202; nabız iki tohumda da en uzun süre/menzili buldu ama fark tohum oynamasıyla aynı büyüklükte. IDEA geçerli nüfusu 140 → 100 indirdi. Ortalama çocuk ilerlemiyor (süre medyanı ~150 dk, geçerli çocuk ~%22). Rapor 5.9'a 'Kısıt kuralı deneyi' alt bölümü eklendi. Öneri: tt11'de nabız açık + sınır genişletme, 3–5 tohum, uygunluk sınıflandırıcısı.
  Rapor 5.9'a deney1 HV grafiği eklendi (nesil 100–115, 6 dal).
- 2026-11-06/07: temel_tarama_11 (ε nabzı + --genis + --on_eleme, tohum 71) 61. nesle kadar hatasız koştu, PC kapanışı için durduruldu, kontrol noktasından sürdürüldü. 62. nesil (05:38–05:42, kapanış öncesi) 164/200 "AVL" hatası verdi: geçici aksaklık, sonuçlar önbelleğe yazıldı; 63. nesilden itibaren normal. Açık: önbellekteki o pencereye ait "AVL" kayıtları temizlenmeli (aynı tasarım yeniden gelirse yanlış geçersiz sayılır).
- Fusion: tt10 genel lideri parça parça loft ile çizildi (çökmedi; 16 parça, 3'ü yüzey). Kullanıcı pürüzsüz tek yüzey istedi; `fusion/ga_tasarim_puruzsuz.py` ile tek loft denendi: kök bölgesi (hücum kenarı 50 mm'de 100 mm geriye) ile dış kanat aynı loft'ta birleşince "LOFT_TOOLBODY_CREATE_FAIL"; 0–5 ve 3–15 ayrı ayrı kuruluyor; uç kesiti (16) ve sıfır kalınlıklı firar sorun çıkarıyor; kırılmada G1 teğet loft da kurulamadı. Kullanıcı Fusion işini bıraktı (2026-11-07). Öneri (kullanıcı): az noktalı, teğet tutamaklı yumuşak kılavuz eğrileri.

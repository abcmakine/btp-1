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

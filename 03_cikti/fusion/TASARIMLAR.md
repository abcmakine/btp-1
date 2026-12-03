# Fusion tasarım dosyaları

Her tasarım için `.f3d` (Fusion arşivi), `.step` (genel CAD), `.png` (görsel) ve `.json` (kesit verisi) var.
Ölçüler mm; x burundan geriye, y açıklık (sağ +), z yukarı. Her tasarım tek katı gövde: dikey kuyruk simetrik NACA 00xx
düz kesitlerden (kökü gövdeye gömülü, firar ~0.1–0.2 mm açık) katı olarak kurulup kanada birleştirildi.
Uçtaki en ince birkaç kesit Fusion'da loft'u bozduğu için dış kanadın ucu son sağlam kesitin ölçeklenmiş kopyasıyla kapatıldı.

| Dosya | Tasarım | Genel PI | Süre | Menzil | V_s | Not |
|---|---|---|---|---|---|---|
| `GA_producibility_secilmis.*` | GA, tt15, 174. nesilde bulunanların genel PI birincisi | 0.669 | 159 dk | 147 km | 11.3 m/s | **Üretilebilirlik için seçilen tasarım** |
| `tasarim_ga_tt15.*` | GA, tt15'in genel PI birincisi (196. nesil) | 0.675 | 154 dk | 137 km | 10.6 m/s | rapordaki Şekil 5.12-g |
| `tasarim_vekil_i3.*` | ANN vekil + GA, tur 3, AVL'de geçerli olanların birincisi | 0.630 | 151 dk | 141 km | 11.4 m/s | ML karşılaştırması |
| `tasarim_ga_vekil.png` | son ikisinin üstten / arkadan karşılaştırması | | | | | |

PI Chupito'ya göre normalize (Chupito = 0.55). Üretim: `02_kod/fusion/ga_tasarim_veri.py` → `tasarim_ayri_kaydet.py`.

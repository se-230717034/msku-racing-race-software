# Şasi / yapısal simülasyon fizik denetimi

Kapsam: `origin/main` üstünden açılan `codex/chassis-validation` branch'i. Bu denetim gerçek MSKU şasi CAD'i veya ölçülmüş malzeme/deney verisi olmadan **araç doğrulaması değildir**. Kaynak kodun yapısal yolu `services/ansys_bridge/src/msku_ansys_bridge/{analysis,modal,studio_transfer}.py` içindedir. `packages/engineering` kinematik, yük aktarımı ve rijit-cisim dinamiği sağlar; **şasi gerilme/şekil değiştirme FEM'i içermez**. Three.js çizimi yapısal çözücü değildir.

İlgili ama yapısal FEM olmayan motorlar: `kinematics.py` rijit upright'ın 6 geometrik kısıtını SciPy least-squares ile çözer; `quasi_static.py` link kuvvetlerini kuvvet/moment dengesiyle değerlendirir; `vehicle_dynamics.py` çeyrek araç ODE'si, `full_car_dynamics.py` 7DOF lineer araç modeli, `bicycle_dynamics.py` lineer yanal/yaw modeli kullanır. Bu motorların kabul koşulları kendi Phase 2–6 doğrulama raporlarında yer alır. Hiçbiri otomatik olarak bir şasi tüpünün FEM gerilmesi, kaynak ömrü veya burkulma dayanımı üretmez. UI'daki GLB/prosedürel geometri yalnızca görseldir; yapısal CAD ile eşdeğer olduğu kanıtlanmadı.

## Öncelikli bulgular

| Öncelik | Bulgu / kanıt | Mühendislik etkisi / gerekli işlem |
| --- | --- | --- |
| Kritik | Gerçek şasi CAD'i, bağlantı/yük yüzeyleri, malzeme kuponu ve test korelasyonu yok. Örnek AGDB başka bir geometridir. | Örnek `Done` yalnızca o modelin sayısal çözümüdür. Şasi dayanımı, güvenlik katsayısı veya homologasyon iddiası yasak; gerçek CAD ve ölçümler gerekir. |
| Yüksek | `studio_transfer.py` dokuz hardpoint'i beyana dayalı rijit koordinat dönüşümüyle aktarır. `analysis.py` bu noktaları izleme değişkenine yazar; CAD topolojisine, yük yüzeyine veya moment koluna bağlamaz. | Gerçek yük yolu ve sınır koşulu doğrulanmamış. CAD ölçüm/anchor eşlemesi ve bağlantı yüzeyi incelemesi gerekir. |
| Yüksek | Static modelde `Structural Steel` ANSYS kütüphane malzemesi, ideal `FixedSupport`, tek named-face kuvvet vardır. Kaynakta şasi tüp/kompozit malzemeleri, kaynak/birleşim, cıvata/temas veya gerçek fikstür yok. | Yerel gerilme ve rijitlik gerçek araç için temsil edici olmayabilir. Malzeme E, ν, akma, yoğunluk ve bağlantı kanıtı gerekir. |
| Yüksek | Mevcut üç-mesh ölçütü yalnızca **küresel maksimum** von Mises/deformasyon değişimini ve artan mesh sayısını denetler. Önceki 500/400/300 mm gerçek örnekte gerilme 253,53→264,89→278,74 Pa, orta→ince fark %4,969; kaba→orta %4,287. Son fark büyüdüğü için `NOT_CONVERGED`. | Tepe gerilme konumu, yüzey/kenar tekilliği, lokal mesh, reaksiyon dengesi ve enerji normu incelenmeden yakınsama/şasi onayı verilmez. Bu uyarı korunmalı. |
| Orta | `analysis.py` `Done`, sonlu SI sonuç, boş olmayan `.rst`, seçili yüzey sayısı ve bazı MAPDL uyarılarını denetler; ancak toplam reaksiyon kuvvet/momentini sonuç kanıtı olarak dışa çıkarmaz. | Çözüm dosyasının varlığı yük/mesnet denge kanıtı değildir. Gelecekte Mechanical reaksiyon probları ve `ΣF`, `ΣM` toleransları eklenmeli; bu branch'te kanıtsız kabul eklenmedi. |
| Orta | Modal analiz aynı kütüphane malzeme/mesnetle, ön-gerilmesiz çalışır; `meshConvergenceStatus=NOT_ASSESSED`. Mod şekli ölçeği fiziksel zorlanmış deplasman değildir. | Doğal frekansların gerçek şasiyle eşleştiği söylenemez. Modal mesh çalışması ve darbe/EMA ölçümü gerekir. |
| Orta | MAPDL `MP/TB` malzeme-enerji uyarıları önceki örnekte sürüyor; `solve.out` ve `file0.err` tam teknik inceleme gerektiriyor. | Uyarılar sonuçlarla birlikte taşınmalı; enerji çıktısı ve etkilenen eleman tipi kanıtlanmadan kullanılmamalı. |

## Matematik, birimler ve kabul sınırı

- Mechanical Static Structural 3B katı eleman FEM'ini çözer; proje kendi global stiffness matrix'ini, eleman DOF dönüşümünü veya reaksiyon vektörünü kurmaz. Bunları kaynak içinden bağımsızca denetlemek mümkün değildir; `ds.dat`, eleman tipi, solver logları ve Mechanical probe çıktısı gerekir.
- Studio aracı sağ elli `+X` ileri, `+Y` sol, `+Z` yukarı ve m kullanır. CAD dönüşümü `p_CAD,mm=1000 R(p_vehicle,m-origin_vehicle,m)`, `det(R)=+1`; kuvvet `F_CAD,N=R F_vehicle,N`. Dönüşümün aritmetiği testlidir, gerçek CAD kayıt doğruluğu değil.
- `analysis.py` Mechanical MKS seçer; mesh girdisi mm, kuvvet N, sonuç gerilme Pa, toplam deformasyon m; modal Hz. Gerilme/şekil değiştirme sonuçları gerçek deney korelasyonu olmadan `UNVALIDATED_PHYSICALLY` kalır.
- Statik lineer elastik küçük-yer değiştirme modeli varsayılır. Yükün fiziksel uygulanma yüzeyi, sabit mesnet rijitliği, çoklu yük durumları, burkulma, yorulma, kompozit/anisotropi, geometrik/malzeme nonlineerliği ve kaynak detayları kapsanmaz.
- `forceN=0` ve sıfır vektör istekleri reddedilir; bu nedenle sıfır-yük değişmezliği üretim API'sinde doğrudan çalıştırılamaz. Ayrı bağımsız referans çözücüde sıfır yük test edildi. Bu bir güvenlik kısıtı, sıfır-yük FEM doğrulama kanıtı değildir.

## Yapılan düzeltme ve ertelenenler

Bu branch ana yapısal algoritmayı değiştirmedi: bağımsız SciPy/NumPy referans FEM'i, sürümlü sentetik benchmark verisi ve analitik testler eklendi. Bunlar önceki testlerden **bağımsız karşılaştırma zemini** sağlar, ama ANSYS'e otomatik eşdeğer CAD kurmaz. Fiziksel belirsizliği tolerans genişleterek veya sentetik değerleri ölçüm gibi göstererek gidermek mümkün değildir. Reaksiyon/moment denge kanıtı, lokal mesh ve CAD/topoloji eşleme düzeltmeleri gerçek model ve yeni Mechanical kanıtı geldikten sonra uygulanmalıdır.

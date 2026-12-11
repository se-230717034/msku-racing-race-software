# Şasi simülasyonu doğrulama raporu

Durum: **Yapısal referans hesaplar benchmarklandı; gerçek MSKU şasisi fiziksel olarak doğrulanmadı.** Kaynak: `codex/chassis-validation` branch'i. Benchmarklar sentetik, lineer, izotropik, küçük-deplasman problemleridir; gerçek araç girdisi değildir. [Denetim](PHYSICS_AUDIT.md), [veri kümesi](validation/benchmarks.json), [analitik karşılaştırma grafiği](validation/benchmark_comparison.svg), [önceki gerçek örnek mesh grafiği](validation/historical_mesh_stress.svg), [bağımsız çözücü](validation/reference_fem.py).

## Başlangıç ve tekrar ölçümü

| Aşama | Komut | Sonuç |
| --- | --- | --- |
| Koda dokunmadan başlangıç | `.venv/Scripts/python.exe -m pytest -q` | **222 geçti**, 1 Starlette/httpx deprecation uyarısı, 16,49 s; Windows sandbox'ında asyncio socketpair izni yüzünden aynı komut takılmıştı, izinli yerel çalıştırmada tamamlandı. |
| Bağımsız benchmark sonrası | `.venv/Scripts/python.exe -m pytest validation/test_reference_fem.py -q` | **7 geçti**; bu testler üretim kodunu çağırmaz. |
| Eklemelerden sonra aynı üretim paketi | `.venv/Scripts/python.exe -m pytest -q` | **222 geçti**, aynı Starlette/httpx deprecation uyarısı, 16,93 s. Yapısal üretim algoritması değişmedi. |
| Bu branch'te gerçek ANSYS smoke | `.venv/Scripts/python.exe services/ansys_bridge/scripts/real_static_smoke.py` | **Done**, yazılabilir Mechanical v261, 2 çekirdek sınırı; `.rst` 1.441.792 bayt, 4.464 düğüm/840 eleman, 253,5319357825563 Pa ve 7,250757351503458e-9 m. **Gerçek MSKU şasisi değil.** |

İlk başarısız sandbox koşusu fiziksel veya matematiksel başarısızlık değil; `asyncio.windows_events` socketpair oluşturamama nedeniyle API testinde takılmadır. Bu çevresel olayı gizlemek için test toleransı değiştirilmedi.

## Analitik karşılaştırma

Ortak örnek parametreler: `E=210 GPa`, `A=2e-4 m²`, `I=8e-9 m⁴`, `L=1,2 m`, `P=100 N`. Bunlar MSKU ölçümü değildir. Referans yöntemi: bağımsız 1B eksenel/burulma elemanları, iki düğümlü Euler–Bernoulli kiriş elemanı ve 2B çubuk kafes; SciPy lineer çözüm, NumPy montaj. Beklenenler kapalı formül/virtual work ile hesaplandı, üretim çözücüsünden türetilmedi.

Formül kaynak/varsayım ailesi: 1B Hooke yasası ve çubuk uzaması (`PL/EA`), Euler–Bernoulli kiriş teorisi (küçük eğim, kesme deformasyonu ihmal), Saint-Venant dairesel şaft burulması (`TL/GJ`, uniform izotropik kesit), ve lineer kafeste birim-yük/sanal iş ilkesi (`ΣN_i n_i L_i/(EA)`). Doğrudan yeniden üretilebilir denklemler ve model parametreleri `validation/benchmarks.json` ile `validation/test_reference_fem.py` içinde sabittir. Bu teoriler 3B ANSYS katı modeline veya gerçek kaynaklı şasiye otomatik eşitlik vermez.

| Test | Analitik beklenen | Referans FEM | Mutlak hata | Bağıl hata | Durum |
| --- | ---: | ---: | ---: | ---: | --- |
| Eksenel çubuk, `PL/EA` | 2,857142857142857e-6 m | 2,8571428571428573e-6 m | 4,24e-22 m | 1,48e-14 % | Geçti |
| Konsol uç kuvveti, `-PL³/3EI` | -0,03428571428571428 m | -0,03428571428571429 m | 6,94e-18 m | 2,02e-14 % | Geçti |
| Basit mesnet, merkez kuvveti, `-PL³/48EI` | -0,0021428571428571425 m | -0,0021428571428571417 m | 8,67e-19 m | 4,05e-14 % | Geçti |
| Dairesel mil, `TL/GJ`, `ν=0,3`, `r=12 mm`, `T=25 N·m` | 0,011403297289432535 rad | aynı | <1e-16 rad | <1e-12 % | Geçti |
| Üç çubuklu kafes, sanal iş | -6,25e-6 m | -6,25e-6 m | <1e-18 m | <1e-12 % | Geçti |

**Kabul kriteri:** Bu element-exact nodal lineer benchmarklar için bağıl hata `≤1e-10` (kesir, yüzde değil); bu yalnızca bağımsız kodun montaj/BC/işaret aritmetiği için makine hassasiyetine yakın kontrolüdür. ANSYS 3B katı mesh'i için aynı eşik uygun değildir; geometri, eleman tipi ve yerel çıktı konumu eşleştirilip ağ yakınsaması ayrıca belirlenmelidir. Tablodaki sıfıra yakın farklar *aynı yapısal modeli* doğrular, gerçek şasiyi değil.

## Sayısal güvenlik ve eksik karşılaştırmalar

- Reaksiyonlar konsol, basit mesnet ve kafeste `ΣF=0` olacak şekilde test edildi; konsol mesnet momenti `PL` ayrıca test edildi. Tekil/eksik mesnet, NaN giriş, sıfır/negatif rijitlik reddediliyor; eksenel sıfır-yük ve malzeme iki katına çıkınca deplasmanın yarılanması test edildi.
- Bu beş sentetik 1B/2B benchmark için **gerçek ANSYS katı-mesh karşılaştırması yapılmadı**. Eşdeğer CAD, kesit, yüzey yükü/mesnet ve prob noktaları hazırlanıp çözülmeden ANSYS hata yüzdesi yazılamaz. `validation/benchmarks.json` bu hazırlığın SI referans girdisidir.
- Önceki gerçek ANSYS örnek AGDB çalışması `docs/ANSYS_PHASE_6_RELEASE_READINESS_2026-10-22.md` içinde raporlanmıştır; örnek **şasi değil** ve bu branch'in benchmarklarının eşdeğer modeli değildir. 500/400/300 mm statik küresel gerilme dizisi `NOT_CONVERGED`; önceki sonuçlar yeni test gibi sunulmaz.
- Bu branch'te aynı resmi örnek CAD (SHA-256 `49756ab321a4736c5ba94a318e5bf38363a032c8a9c210a817ce1910c1a201f8`) yeniden çözüldü. `Done`, `.rst` ve sonlu SI değerleri doğrulandı; shape-check girdisi mevcut, sparse/direct işareti mevcut. MAPDL **2 uyarı** verdi; `MP/TB`/yüzey malzemesi uyarısı sürüyor. Tek mesh olduğundan mesh yakınsaması **değerlendirilmedi**. Ürün metni `Ansys Mechanical Enterprise` olsa da tek başına checkout edilen lisans özelliğinin kanıtı değildir; lisans atlatılmadı.
- 3B katı FEM stiffness, reaksiyon/moment dengesi, enerji normu, lokal gerilme yakınsaması, kontak, kaynak ve gerçek araç titreşim/korelasyonu **gerçekleştirilemedi / kanıt bekliyor**. Sebepler: gerçek şasi CAD'i, üretim malzeme verisi, yük/mesnet test fikstürü ve ölçüm verisi yok.

## ANSYS için tekrar üretilebilir karşılaştırma protokolü

Her benchmark için bağımsız CAD oluştur: eksenel çubuk ve konsol/basit mesnetli dikdörtgen prizma, dairesel mil, üç çubuklu kafes. Analitik modelin `L,A,I,J,E,ν,G` değerleriyle CAD kesitini ve malzemeyi eşleştir. Uç noktasal kuvveti tek düğüme bindirmek yerine yük yüzeyine uygun dağıtıp Saint-Venant bölgesinde prob kullan; ideal ankastre/pin/roller DOF'larını açıkça kaydet. 3 veya daha fazla h/ağ seviyesi ve her seviyenin eleman tipi, düğüm/eleman sayısı, kalite, `.rst`, `solve.out`, reaksiyon kuvvet/moment ve noktasal deplasmanını sakla. Sonuç `Done`, sonlu birimli değer, lisanslı iki çekirdek ve bağımsız denge kontrolü olmadan kabul etme. Gerilme tekilliği bölgesinde maksimumu analitik kiriş gerilmesiyle eşitleme. Modal için aynı geometri/mesnet üzerinde frekans-ağ yakınsaması ve mümkünse deneysel modal analiz gerekir.

**Kalan karar:** Yazılım benchmark düzeyinde ilerledi; gerçek şasi için `UNVERIFIED_PHYSICALLY / NOT_APPROVED_FOR_ENGINEERING_USE`.

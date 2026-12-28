# ☕ İşletme Karar Simülatörü

Bir işletmenin kararlarının sonuçlarını, **karar verilmeden önce** simüle eden bir uygulama.

Örnek işletme bir kafe. Kafe sahibi şu soruları sorabilir:

- Ürün fiyatlarını %10 artırırsam kârım ne olur?
- Bir çalışan daha alırsam maliyetim nasıl değişir, kaçırdığım müşteri azalır mı?
- Yeni şube açarsam tahmini kârım ne olur, açılış masrafı kaç ayda geri döner?

Uygulama her kararı **1000 olası ay** içinde dener ve sonuçları yan yana gösterir: ortalama kâr, kötü ve iyi ihtimaller, zarar olasılığı ve "hiçbir şey yapmamaktan daha kötü olma" olasılığı.

> **Farkı:** Geçmiş verileri raporlamak yerine alternatif gelecekleri karşılaştırır.

🔗 **Canlı demo:** _(Streamlit Cloud linkini buraya ekle)_

<!-- Ekran görüntüsünü images/ klasörüne ekledikten sonra aşağıdaki satırın başındaki ve sonundaki yorum işaretlerini sil -->
<!-- ![Uygulama ekran görüntüsü](images/ekran-goruntusu.png) -->

---

## Nasıl çalışır?

```
SQLite veritabanı  →  SQL sorguları  →  Talep modeli  →  Monte Carlo simülasyonu  →  Streamlit arayüzü
 (2 yıllık satış)     (sql/*.sql)      (scikit-learn)     (1000 olası ay)            (Plotly grafikleri)
```

1. **Veri:** `src/veri_olustur.py` 5 ürünlü bir kafe için 2 yıllık günlük satış verisi üretir (fiyat, satılan adet, hafta sonu mu). Ürün maliyetleri, kira, faturalar ve çalışan maliyetleri ayrı tablolarda durur. Veri sentetiktir, yani gerçeğe benzetilerek üretilmiştir.
2. **SQL:** Veriler `sql/sorgular.sql` içindeki kısa SQL sorgularıyla okunur (ürün özeti, aylık ciro vb.).
3. **Model:** Her ürün için bir doğrusal regresyon modeli eğitilir:
   `adet = sabit + a × fiyat + b × hafta_sonu`.
   Böylece "fiyat 1 TL artarsa günde kaç adet az satarız" sorusunun cevabı veriden öğrenilir.
4. **Simülasyon (Monte Carlo):** Her senaryo için 1000 olası ay üretilir. Her denemede şu belirsizlikler rastgele seçilir:
   - Günlük müşteri talebindeki dalgalanma (modelin geçmişteki hata payı kadar)
   - Ham madde maliyetlerindeki değişim (varsayılan ±%5)
   - Yeni şubenin ne kadar tutacağı (ana şubenin %30'u ile %100'ü arası)

   Çalışanların günlük bir kapasitesi vardır. Talep kapasiteyi aşarsa fazlası satılamaz ve "kaçan satış" olarak sayılır.
5. **Arayüz:** Kullanıcı kenar çubuğunda iki senaryo tanımlar (fiyat değişimi, çalışan sayısı, yeni şube). Uygulama bunları mevcut durumla karşılaştırır.

## Kullanılan teknolojiler

| Alan | Araç |
|------|------|
| Dil | Python |
| Veritabanı | SQLite + SQL |
| Veri işleme | Pandas, NumPy |
| Makine öğrenmesi | Scikit-learn (Linear Regression) |
| Simülasyon | Monte Carlo (NumPy) |
| Arayüz ve grafikler | Streamlit, Plotly |
| Test | Pytest |

## Proje yapısı

```
karar-simulatoru/
├── app.py                  # Streamlit arayüzü
├── requirements.txt        # Gerekli kütüphaneler
├── sql/
│   └── sorgular.sql        # Kullanılan SQL sorguları
├── src/
│   ├── veri_olustur.py     # Örnek veriyi üretir, SQLite'a yazar
│   ├── veri.py             # SQL sorgularını çalıştırır
│   ├── model.py            # Fiyat → talep modeli (scikit-learn)
│   └── simulasyon.py       # Monte Carlo senaryo simülasyonu
├── tests/
│   └── test_simulasyon.py  # Basit testler
├── data/                   # kafe.db burada otomatik oluşur
└── images/                 # README ekran görüntüleri
```

## Kurulum ve çalıştırma

```bash
# 1. Projeyi indir
git clone https://github.com/KULLANICI_ADIN/karar-simulatoru.git
cd karar-simulatoru

# 2. (İsteğe bağlı) Sanal ortam oluştur
python -m venv venv
# Windows:      venv\Scripts\activate
# Mac / Linux:  source venv/bin/activate

# 3. Kütüphaneleri kur
pip install -r requirements.txt

# 4. Uygulamayı başlat
streamlit run app.py
```

Tarayıcıda `http://localhost:8501` açılır. Veritabanı ilk açılışta otomatik oluşturulur. İstersen elle de oluşturabilirsin:

```bash
python -m src.veri_olustur
```

Testleri çalıştırmak için:

```bash
pip install pytest
pytest
```

## Canlı demo (Streamlit Community Cloud)

1. Projeyi GitHub'a yükle.
2. [share.streamlit.io](https://share.streamlit.io) adresine GitHub hesabınla giriş yap.
3. **Create app** → repoyu seç → ana dosya olarak `app.py` yaz → **Deploy**.
4. Birkaç dakika sonra çıkan linki bu README'deki "Canlı demo" satırına ekle.

## Örnek sonuçlar

Varsayılan ayarlarla (1000 deneme) uygulamanın verdiği sonuçlar:

| Senaryo | Ortalama aylık kâr | Yorum |
|---------|-------------------|-------|
| Mevcut durum | ~291.000 TL | Hafta sonları kapasite neredeyse dolu |
| Fiyatlar %10 artarsa | ~305.000 TL | Daha az satış ama daha yüksek kâr |
| Fiyatlar %15 düşer + 1 çalışan | ~193.000 TL | Satış artışı, indirimi ve ek maaşı karşılamıyor |
| Yeni şube | ~391.000 TL | Ortalama iyi ama belirsizlik çok yüksek, açılış masrafı ~25 ayda geri döner |

## Sınırlar ve geliştirme fikirleri

- Veri sentetiktir. Gerçek bir işletmenin satış verisiyle (CSV yükleme) çalışacak şekilde genişletilebilir.
- Model basit bir doğrusal regresyon. Mevsimsellik, hava durumu, tatil günleri gibi değişkenler eklenebilir.
- Ürünler birbirinden bağımsız varsayılıyor (ör. kahve fiyatı artınca tatlı satışının etkilenmesi hesaba katılmıyor).
- Senaryolar ürün bazında ayrı fiyat değişikliklerini destekleyecek şekilde genişletilebilir.

---

## English summary

**Business Decision Simulator** simulates the outcome of business decisions *before* they are made, using a café as an example: raising prices, hiring another employee, or opening a new branch. Historical sales (synthetic, stored in SQLite and queried with simple SQL) are used to train a per-product linear regression price→demand model (scikit-learn). Each scenario is then run through a Monte Carlo simulation of 1,000 possible months, including demand noise, ingredient cost uncertainty, staff capacity limits and new-branch demand uncertainty. The Streamlit + Plotly app compares scenarios side by side with expected profit, 5–95% ranges, probability of loss and probability of doing worse than the status quo.

**Run locally:** `pip install -r requirements.txt` then `streamlit run app.py`.

"""
Örnek (sentetik) kafe verisi üretir ve SQLite veritabanına kaydeder.

Gerçek bir kafenin verisi elimizde olmadığı için, gerçeğe benzeyen
2 yıllık günlük satış verisi üretiyoruz. Böylece proje herkesin
bilgisayarında aynı şekilde çalışır.

Çalıştırmak için:  python -m src.veri_olustur
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

# Veritabanı dosyasının yolu (data/kafe.db)
VERITABANI = Path(__file__).resolve().parent.parent / "data" / "kafe.db"

# Ürünler: temel fiyat (TL), birim maliyet (TL), hafta içi ortalama günlük satış,
# fiyat hassasiyeti (fiyat 1 TL artınca günde kaç adet az satılır)
URUNLER = [
    # urun,          fiyat, maliyet, gunluk_adet, hassasiyet
    ("Çay",            30,     8,       120,        4.3),
    ("Türk Kahvesi",   90,    25,        50,        0.60),
    ("Latte",         140,    45,        60,        0.50),
    ("Cheesecake",    160,    60,        25,        0.20),
    ("Sandviç",       150,    55,        30,        0.25),
]

# Aylık sabit giderler (TL)
SABIT_GIDERLER = [
    ("Kira", 80000),
    ("Elektrik, su, doğalgaz", 25000),
    ("Diğer giderler", 15000),
]

# Çalışan bilgileri
CALISAN_SAYISI = 3            # şu anki çalışan sayısı
CALISAN_MALIYETI = 45000      # bir çalışanın işverene aylık toplam maliyeti (TL)
CALISAN_KAPASITESI = 130      # bir çalışanın günde hazırlayabileceği ürün sayısı


def satis_verisi_uret(gun_sayisi=730, tohum=42):
    """Her gün ve her ürün için fiyat ve satılan adet üretir."""
    rng = np.random.default_rng(tohum)  # aynı tohum = her seferinde aynı veri
    tarihler = pd.date_range("2025-01-01", periods=gun_sayisi, freq="D")

    satirlar = []
    for urun, temel_fiyat, _, gunluk_adet, hassasiyet in URUNLER:
        # Fiyat her 60 günde bir değişsin (kampanya, zam gibi): temel fiyatın %80-120'si
        donem_sayisi = gun_sayisi // 60 + 1
        donem_fiyatlari = temel_fiyat * rng.uniform(0.8, 1.2, donem_sayisi)

        for i, tarih in enumerate(tarihler):
            fiyat = round(donem_fiyatlari[i // 60])
            hafta_sonu = 1 if tarih.dayofweek >= 5 else 0

            # Satış = ortalama satış - fiyat etkisi + hafta sonu etkisi + rastgele gürültü
            adet = (
                gunluk_adet
                - hassasiyet * (fiyat - temel_fiyat)
                + hafta_sonu * gunluk_adet * 0.30
                + rng.normal(0, gunluk_adet * 0.10)
            )
            adet = max(0, round(adet))
            satirlar.append((tarih.strftime("%Y-%m-%d"), urun, fiyat, adet, hafta_sonu))

    return pd.DataFrame(satirlar, columns=["tarih", "urun", "fiyat", "adet", "hafta_sonu"])


def veritabani_olustur(yol=VERITABANI):
    """Tabloları oluşturur ve verileri SQLite'a yazar."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(yol)

    # 1) Satışlar tablosu
    satis_verisi_uret().to_sql("satislar", baglanti, if_exists="replace", index=False)

    # 2) Ürünler tablosu (birim maliyetler)
    urunler = pd.DataFrame(
        [(u[0], u[1], u[2]) for u in URUNLER],
        columns=["urun", "temel_fiyat", "birim_maliyet"],
    )
    urunler.to_sql("urunler", baglanti, if_exists="replace", index=False)

    # 3) Sabit giderler tablosu
    giderler = pd.DataFrame(SABIT_GIDERLER, columns=["gider", "aylik_tutar"])
    giderler.to_sql("sabit_giderler", baglanti, if_exists="replace", index=False)

    # 4) Çalışanlar tablosu (tek satır)
    calisanlar = pd.DataFrame(
        [(CALISAN_SAYISI, CALISAN_MALIYETI, CALISAN_KAPASITESI)],
        columns=["calisan_sayisi", "aylik_maliyet", "gunluk_kapasite"],
    )
    calisanlar.to_sql("calisanlar", baglanti, if_exists="replace", index=False)

    baglanti.close()
    print(f"Veritabanı oluşturuldu: {yol}")


if __name__ == "__main__":
    veritabani_olustur()

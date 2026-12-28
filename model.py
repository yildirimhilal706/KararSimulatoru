"""
Talep modeli: "Fiyat değişirse günde kaç adet satarız?" sorusunu cevaplar.

Her ürün için ayrı bir doğrusal regresyon (Linear Regression) modeli eğitiyoruz:
    adet = sabit + (katsayı_1 x fiyat) + (katsayı_2 x hafta_sonu)

Fiyat katsayısı negatif çıkarsa: fiyat arttıkça satış azalıyor demektir.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score


def modelleri_egit(satislar):
    """Her ürün için bir model eğitir.

    Döndürdüğü sözlük: {urun: {"model": ..., "hata_std": ..., "r2": ...}}
    hata_std: modelin tahmin hatalarının standart sapması. Simülasyonda
    belirsizliği (gerçek satışın tahminden ne kadar sapabileceğini) bununla ekliyoruz.
    """
    modeller = {}
    for urun, veri in satislar.groupby("urun"):
        X = veri[["fiyat", "hafta_sonu"]]
        y = veri["adet"]

        model = LinearRegression()
        model.fit(X, y)

        tahmin = model.predict(X)
        modeller[urun] = {
            "model": model,
            "hata_std": float(np.std(y - tahmin)),
            "r2": float(r2_score(y, tahmin)),
        }
    return modeller


def talep_tahmin_et(modeller, urun, fiyat, hafta_sonu):
    """Bir ürünün belirli bir fiyatta günlük ortalama satışını tahmin eder."""
    X = pd.DataFrame({"fiyat": [fiyat], "hafta_sonu": [hafta_sonu]})
    tahmin = modeller[urun]["model"].predict(X)[0]
    return max(0.0, float(tahmin))  # satış negatif olamaz


def model_ozeti(modeller):
    """Modellerin katsayılarını ve başarısını tablo olarak verir (arayüzde göstermek için)."""
    satirlar = []
    for urun, m in modeller.items():
        satirlar.append({
            "Ürün": urun,
            "Fiyat 1 TL artınca günlük satış değişimi": round(m["model"].coef_[0], 2),
            "Hafta sonu ek satış": round(m["model"].coef_[1], 1),
            "R² (açıklama gücü)": round(m["r2"], 2),
        })
    return pd.DataFrame(satirlar)

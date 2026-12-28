"""
Monte Carlo simülasyonu: bir kararı 1000 farklı olası "gelecek ay" içinde dener.

Neden tek bir tahmin değil de 1000 deneme?
Çünkü gelecek belirsiz: müşteri sayısı her gün değişir, ham madde fiyatları
oynar, yeni şube beklenenden iyi ya da kötü gidebilir. Her denemede bu belirsiz
şeyleri rastgele seçip ayın kârını hesaplıyoruz. Sonunda "ortalama kâr",
"en kötü ihtimalle kâr" ve "zarar etme olasılığı" gibi sonuçlar çıkıyor.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.model import talep_tahmin_et

HAFTA_ICI_GUN = 22   # bir ayda yaklaşık hafta içi gün sayısı
HAFTA_SONU_GUN = 8   # bir ayda yaklaşık hafta sonu gün sayısı


@dataclass
class Senaryo:
    """Kullanıcının denemek istediği bir karar."""
    ad: str
    fiyat_degisimi: float = 0.0       # yüzde olarak, örn. 10 = fiyatlar %10 artar
    calisan_sayisi: int = 3
    yeni_sube: bool = False
    yeni_sube_calisan: int = 3
    yeni_sube_kira: float = 90000
    yeni_sube_diger_gider: float = 30000
    yeni_sube_acilis_maliyeti: float = 2500000  # tek seferlik (dekorasyon, makineler...)


def senaryo_simule_et(senaryo, modeller, urunler, sabit_giderler, calisanlar,
                      deneme_sayisi=1000, maliyet_belirsizligi=0.05, tohum=0):
    """Bir senaryoyu deneme_sayisi kadar simüle eder.

    Her satırı bir "olası ay" olan bir tablo döndürür.
    Tüm senaryolarda aynı tohum kullanılır, böylece senaryolar aynı
    "şans" koşullarında karşılaştırılır (adil karşılaştırma).
    """
    rng = np.random.default_rng(tohum)
    gun_sayisi = HAFTA_ICI_GUN + HAFTA_SONU_GUN
    hafta_sonu_mu = np.array([0] * HAFTA_ICI_GUN + [1] * HAFTA_SONU_GUN)

    kapasite_kisi_basi = calisanlar.loc[0, "gunluk_kapasite"]
    calisan_maliyeti = calisanlar.loc[0, "aylik_maliyet"]

    # 1) Her ürün için her denemede, her gün ne kadar talep olacağını üret
    talepler = []    # boyut: (ürün sayısı, deneme, gün)
    fiyatlar = []
    maliyetler = []
    for _, satir in urunler.iterrows():
        urun = satir["urun"]
        yeni_fiyat = satir["temel_fiyat"] * (1 + senaryo.fiyat_degisimi / 100)

        # Modelden ortalama talep: hafta içi ve hafta sonu için ayrı
        ort_hafta_ici = talep_tahmin_et(modeller, urun, yeni_fiyat, 0)
        ort_hafta_sonu = talep_tahmin_et(modeller, urun, yeni_fiyat, 1)
        ortalama = np.where(hafta_sonu_mu == 1, ort_hafta_sonu, ort_hafta_ici)

        # Belirsizlik: modelin geçmişteki hata payı kadar rastgele sapma ekle
        gurultu = rng.normal(0, modeller[urun]["hata_std"], size=(deneme_sayisi, gun_sayisi))
        talepler.append(np.clip(ortalama + gurultu, 0, None))

        fiyatlar.append(yeni_fiyat)
        maliyetler.append(satir["birim_maliyet"])

    talep = np.array(talepler)          # (ürün, deneme, gün)
    fiyatlar = np.array(fiyatlar)[:, None, None]
    maliyetler = np.array(maliyetler)[:, None, None]

    # Ham madde maliyeti belirsizliği: her denemede maliyetler biraz farklı olsun
    maliyet_carpani = 1 + rng.normal(0, maliyet_belirsizligi, size=(1, deneme_sayisi, 1))

    # 2) Ana şube
    sonuc = _sube_hesapla(talep, fiyatlar, maliyetler * maliyet_carpani,
                          senaryo.calisan_sayisi * kapasite_kisi_basi)
    sabit = sabit_giderler["aylik_tutar"].sum()
    personel = senaryo.calisan_sayisi * calisan_maliyeti

    # 3) Yeni şube (seçildiyse)
    if senaryo.yeni_sube:
        # Yeni şubenin talebi belirsiz: ana şubenin %30'u ile %100'ü arası
        sube_carpani = rng.uniform(0.3, 1.0, size=(1, deneme_sayisi, 1))
        sube = _sube_hesapla(talep * sube_carpani, fiyatlar, maliyetler * maliyet_carpani,
                             senaryo.yeni_sube_calisan * kapasite_kisi_basi)
        for anahtar in sonuc:
            sonuc[anahtar] = sonuc[anahtar] + sube[anahtar]
        sabit += senaryo.yeni_sube_kira + senaryo.yeni_sube_diger_gider
        personel += senaryo.yeni_sube_calisan * calisan_maliyeti

    # 4) Sonuç tablosu: her satır bir olası ay
    tablo = pd.DataFrame({
        "ciro": sonuc["ciro"],
        "urun_maliyeti": sonuc["urun_maliyeti"],
        "personel": personel,
        "sabit_gider": sabit,
        "kaybedilen_satis": sonuc["kaybedilen"],
    })
    tablo["kar"] = tablo["ciro"] - tablo["urun_maliyeti"] - tablo["personel"] - tablo["sabit_gider"]
    tablo["senaryo"] = senaryo.ad
    return tablo


def _sube_hesapla(talep, fiyatlar, maliyetler, gunluk_kapasite):
    """Bir şubenin aylık ciro, ürün maliyeti ve kaçan satışını hesaplar.

    Çalışanlar günde en fazla 'gunluk_kapasite' kadar ürün hazırlayabilir.
    Talep bundan fazlaysa fazlası satılamaz (müşteri bekleyemeyip gider).
    """
    gunluk_toplam_talep = talep.sum(axis=0)                     # (deneme, gün)
    oran = np.minimum(1, gunluk_kapasite / np.maximum(gunluk_toplam_talep, 1))
    satilan = talep * oran                                      # kapasiteye göre kısılmış satış

    return {
        "ciro": (satilan * fiyatlar).sum(axis=(0, 2)),
        "urun_maliyeti": (satilan * maliyetler).sum(axis=(0, 2)),
        "kaybedilen": (talep - satilan).sum(axis=(0, 2)),
    }


def ozet_cikar(tablo, mevcut=None, acilis_maliyeti=0):
    """Bir senaryonun simülasyon sonuçlarını birkaç sayıya özetler.

    mevcut: "Mevcut durum" senaryosunun simülasyon tablosu. Verilirse,
    bu senaryonun mevcut duruma göre ne kadar iyi olduğu da hesaplanır.
    """
    ozet = {
        "Senaryo": tablo["senaryo"].iloc[0],
        "Ortalama aylık kâr": tablo["kar"].mean(),
        "Kötü ihtimal (%5)": tablo["kar"].quantile(0.05),
        "İyi ihtimal (%95)": tablo["kar"].quantile(0.95),
        "Zarar olasılığı (%)": (tablo["kar"] < 0).mean() * 100,
        "Ortalama ciro": tablo["ciro"].mean(),
        "Kaçan satış (adet/ay)": tablo["kaybedilen_satis"].mean(),
    }
    if mevcut is not None:
        # Aynı tohumla üretildikleri için deneme deneme karşılaştırabiliriz
        ozet["Mevcuttan kötü olma olasılığı (%)"] = (
            (tablo["kar"].values < mevcut["kar"].values).mean() * 100
        )
        # Yeni şube için: açılış masrafı kaç ayda geri döner?
        if acilis_maliyeti:
            ek_kar = ozet["Ortalama aylık kâr"] - mevcut["kar"].mean()
            ozet["Geri dönüş süresi (ay)"] = acilis_maliyeti / ek_kar if ek_kar > 0 else np.inf
    return ozet

"""Basit testler. Çalıştırmak için:  pip install pytest  ve sonra  pytest"""

from src.model import modelleri_egit, talep_tahmin_et
from src.simulasyon import Senaryo, ozet_cikar, senaryo_simule_et
from src.veri import sorgu_calistir

SATISLAR = sorgu_calistir("tum_satislar")
URUNLER = sorgu_calistir("urunler")
GIDERLER = sorgu_calistir("sabit_giderler")
CALISANLAR = sorgu_calistir("calisanlar")
MODELLER = modelleri_egit(SATISLAR)


def simule_et(senaryo):
    return senaryo_simule_et(senaryo, MODELLER, URUNLER, GIDERLER, CALISANLAR, deneme_sayisi=200)


def test_fiyat_artinca_talep_azalir():
    ucuz = talep_tahmin_et(MODELLER, "Latte", 120, 0)
    pahali = talep_tahmin_et(MODELLER, "Latte", 160, 0)
    assert pahali < ucuz


def test_ayni_tohum_ayni_sonuc():
    a = simule_et(Senaryo("Mevcut"))
    b = simule_et(Senaryo("Mevcut"))
    assert a["kar"].equals(b["kar"])


def test_calisan_eklemek_personel_giderini_artirir():
    uc = simule_et(Senaryo("3 çalışan", calisan_sayisi=3))
    dort = simule_et(Senaryo("4 çalışan", calisan_sayisi=4))
    assert dort["personel"].iloc[0] > uc["personel"].iloc[0]


def test_ozet_mevcutla_karsilastirir():
    mevcut = simule_et(Senaryo("Mevcut"))
    zam = simule_et(Senaryo("Zam", fiyat_degisimi=10))
    ozet = ozet_cikar(zam, mevcut=mevcut)
    assert 0 <= ozet["Mevcuttan kötü olma olasılığı (%)"] <= 100

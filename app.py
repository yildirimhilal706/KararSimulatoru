"""
İşletme Karar Simülatörü - Streamlit arayüzü

Çalıştırmak için:  streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.model import model_ozeti, modelleri_egit
from src.simulasyon import Senaryo, ozet_cikar, senaryo_simule_et
from src.veri import SORGULAR, sorgu_calistir

st.set_page_config(page_title="İşletme Karar Simülatörü", page_icon="☕", layout="wide")


# ---------------------------------------------------------------
# 1) Verileri SQL ile oku ve modeli eğit (sonuç önbelleğe alınır,
#    sayfa her yenilendiğinde baştan yapılmaz)
# ---------------------------------------------------------------
@st.cache_data
def verileri_yukle():
    return {
        "satislar": sorgu_calistir("tum_satislar"),
        "urunler": sorgu_calistir("urunler"),
        "sabit_giderler": sorgu_calistir("sabit_giderler"),
        "calisanlar": sorgu_calistir("calisanlar"),
        "urun_ozeti": sorgu_calistir("urun_ozeti"),
        "aylik_ciro": sorgu_calistir("aylik_ciro"),
    }


@st.cache_resource
def modelleri_hazirla(satislar):
    return modelleri_egit(satislar)


veri = verileri_yukle()
modeller = modelleri_hazirla(veri["satislar"])
mevcut_calisan = int(veri["calisanlar"].loc[0, "calisan_sayisi"])


def tl(sayi):
    """Sayıyı '123.456 TL' biçiminde yazar."""
    return f"{sayi:,.0f} TL".replace(",", ".")


# ---------------------------------------------------------------
# 2) Kenar çubuğu: kullanıcı iki senaryo tanımlar
# ---------------------------------------------------------------
st.sidebar.title("☕ Senaryolar")
st.sidebar.caption("Mevcut durum her zaman karşılaştırmaya eklenir.")


def senaryo_formu(baslik, varsayilan_fiyat, varsayilan_calisan, varsayilan_sube):
    st.sidebar.subheader(baslik)
    ad = st.sidebar.text_input("Senaryo adı", baslik, key=f"ad_{baslik}")
    fiyat = st.sidebar.slider("Fiyat değişimi (%)", -30, 30, varsayilan_fiyat, key=f"fiyat_{baslik}")
    calisan = st.sidebar.slider("Çalışan sayısı", 1, 8, varsayilan_calisan, key=f"calisan_{baslik}")
    sube = st.sidebar.checkbox("Yeni şube aç", varsayilan_sube, key=f"sube_{baslik}")
    return Senaryo(ad=ad, fiyat_degisimi=fiyat, calisan_sayisi=calisan, yeni_sube=sube)


senaryo_a = senaryo_formu("Senaryo A", 10, mevcut_calisan, False)
senaryo_b = senaryo_formu("Senaryo B", -15, mevcut_calisan + 1, False)

st.sidebar.subheader("Simülasyon ayarları")
deneme_sayisi = st.sidebar.select_slider("Deneme sayısı", [200, 500, 1000, 2000], 1000)
maliyet_belirsizligi = st.sidebar.slider("Ham madde maliyeti belirsizliği (±%)", 0, 20, 5) / 100

# ---------------------------------------------------------------
# 3) Senaryoları simüle et
# ---------------------------------------------------------------
senaryolar = [Senaryo(ad="Mevcut durum", calisan_sayisi=mevcut_calisan), senaryo_a, senaryo_b]

tablolar = []
for s in senaryolar:
    tablolar.append(senaryo_simule_et(
        s, modeller, veri["urunler"], veri["sabit_giderler"], veri["calisanlar"],
        deneme_sayisi=deneme_sayisi, maliyet_belirsizligi=maliyet_belirsizligi,
    ))

mevcut_tablo = tablolar[0]
ozetler = [ozet_cikar(mevcut_tablo)]
for s, t in zip(senaryolar[1:], tablolar[1:]):
    acilis = s.yeni_sube_acilis_maliyeti if s.yeni_sube else 0
    ozetler.append(ozet_cikar(t, mevcut=mevcut_tablo, acilis_maliyeti=acilis))

tum_sonuclar = pd.concat(tablolar, ignore_index=True)
ozet_tablosu = pd.DataFrame(ozetler)

# ---------------------------------------------------------------
# 4) Sayfa içeriği
# ---------------------------------------------------------------
st.title("İşletme Karar Simülatörü")
st.write(
    "Bir kafe sahibi fiyatı değiştirirse, çalışan alırsa ya da yeni şube açarsa ne olur? "
    "Geçmiş veriyi raporlamak yerine **alternatif gelecekleri karşılaştırır**: "
    f"her senaryo {deneme_sayisi} olası ay için simüle edilir."
)

sekme1, sekme2, sekme3 = st.tabs(["📊 Senaryo karşılaştırma", "📈 Geçmiş veri (SQL)", "🧠 Model"])

with sekme1:
    # Üstte her senaryo için büyük sayılar
    kolonlar = st.columns(len(ozetler))
    for kolon, ozet in zip(kolonlar, ozetler):
        fark = ozet["Ortalama aylık kâr"] - ozetler[0]["Ortalama aylık kâr"]
        kolon.metric(
            ozet["Senaryo"],
            tl(ozet["Ortalama aylık kâr"]),
            delta=None if ozet is ozetler[0] else tl(fark),
        )
        kolon.caption(
            f"%90 ihtimalle {tl(ozet['Kötü ihtimal (%5)'])} ile {tl(ozet['İyi ihtimal (%95)'])} arası"
        )

    # Kâr dağılımı: her senaryoda 1000 olası ayın kârı
    st.subheader("Aylık kâr dağılımı")
    st.caption("Kutunun genişliği belirsizliği gösterir: kutu ne kadar genişse sonuç o kadar riskli.")
    grafik = px.box(tum_sonuclar, x="senaryo", y="kar", color="senaryo", points=False,
                    labels={"senaryo": "", "kar": "Aylık kâr (TL)"})
    grafik.add_hline(y=0, line_dash="dot", line_color="red")
    grafik.update_layout(showlegend=False)
    st.plotly_chart(grafik, width="stretch")

    # Gelir-gider kırılımı
    st.subheader("Ortalama gelir ve giderler")
    kirilim = tum_sonuclar.groupby("senaryo", sort=False)[
        ["ciro", "urun_maliyeti", "personel", "sabit_gider", "kar"]
    ].mean().reset_index()
    kirilim = kirilim.rename(columns={
        "ciro": "Ciro", "urun_maliyeti": "Ürün maliyeti", "personel": "Personel",
        "sabit_gider": "Sabit gider", "kar": "Kâr",
    })
    uzun = kirilim.melt(id_vars="senaryo", var_name="Kalem", value_name="TL")
    st.plotly_chart(
        px.bar(uzun, x="Kalem", y="TL", color="senaryo", barmode="group", labels={"senaryo": ""}),
        width="stretch",
    )

    st.subheader("Özet tablo")
    st.dataframe(ozet_tablosu.round(1), width="stretch", hide_index=True)

    st.info(
        "**Nasıl okunur?** 'Kaçan satış' çalışan sayısı yetmediği için hazırlanamayan ürün sayısıdır. "
        "'Mevcuttan kötü olma olasılığı' 1000 denemenin yüzde kaçında bu kararın "
        "hiçbir şey yapmamaktan daha az kâr getirdiğini gösterir."
    )

with sekme2:
    st.write("Bu tablolar `sql/sorgular.sql` dosyasındaki basit SQL sorgularıyla SQLite veritabanından okunuyor.")

    st.subheader("Aylık ciro")
    st.code(SORGULAR["aylik_ciro"].strip(), language="sql")
    st.plotly_chart(px.line(veri["aylik_ciro"], x="ay", y="ciro", markers=True,
                            labels={"ay": "Ay", "ciro": "Ciro (TL)"}),
                    width="stretch")

    st.subheader("Ürün özeti")
    st.code(SORGULAR["urun_ozeti"].strip(), language="sql")
    st.dataframe(veri["urun_ozeti"], width="stretch", hide_index=True)

    st.subheader("Fiyat ve satış ilişkisi")
    urun = st.selectbox("Ürün seç", veri["urunler"]["urun"])
    secili = veri["satislar"][veri["satislar"]["urun"] == urun]
    st.plotly_chart(
        px.scatter(secili, x="fiyat", y="adet", color=secili["hafta_sonu"].map({0: "Hafta içi", 1: "Hafta sonu"}),
                   opacity=0.5, labels={"fiyat": "Fiyat (TL)", "adet": "Günlük satış (adet)", "color": ""}),
        width="stretch",
    )

with sekme3:
    st.write(
        "Her ürün için ayrı bir **doğrusal regresyon** modeli (scikit-learn) eğitildi: "
        "`adet = sabit + a × fiyat + b × hafta_sonu`. "
        "Simülasyon bu modelle ortalama talebi bulur, modelin hata payı kadar da rastgele sapma ekler."
    )
    st.dataframe(model_ozeti(modeller), width="stretch", hide_index=True)
    st.caption("Veri sentetiktir: gerçek bir kafeye ait değildir, `src/veri_olustur.py` ile üretilir.")

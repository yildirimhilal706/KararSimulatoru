"""
Veritabanından veri okuma işleri.

SQL sorguları sql/sorgular.sql dosyasında duruyor. Bu dosya onları okuyup
pandas tablosu (DataFrame) olarak döndürüyor.
"""

import sqlite3
from pathlib import Path

import pandas as pd

from src.veri_olustur import VERITABANI, veritabani_olustur

SQL_DOSYASI = Path(__file__).resolve().parent.parent / "sql" / "sorgular.sql"


def sorgulari_oku(dosya=SQL_DOSYASI):
    """sorgular.sql dosyasını '-- name: ...' satırlarına göre parçalar.

    Sonuç: {"tum_satislar": "SELECT ...", "urun_ozeti": "SELECT ...", ...}
    """
    sorgular = {}
    ad = None
    for satir in dosya.read_text(encoding="utf-8").splitlines():
        if satir.startswith("-- name:"):
            ad = satir.replace("-- name:", "").strip()
            sorgular[ad] = ""
        elif ad and not satir.startswith("--"):
            sorgular[ad] += satir + "\n"
    return sorgular


SORGULAR = sorgulari_oku()


def sorgu_calistir(ad, yol=VERITABANI):
    """Adı verilen SQL sorgusunu çalıştırır ve sonucu DataFrame olarak döndürür."""
    if not yol.exists():
        # İlk çalıştırmada veritabanı yoksa otomatik oluştur
        veritabani_olustur(yol)
    with sqlite3.connect(yol) as baglanti:
        return pd.read_sql_query(SORGULAR[ad], baglanti)

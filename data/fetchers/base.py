#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AbstractFetcher — tüm veri çekici modüller bu arayüzü uygular.
Teknik borcu önlemek için veri kaynağı detayları bu katmanda gizlenir.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import date

import pandas as pd


def dedupe_dates(data, col: Optional[str] = "tarih"):
    """Ayni tarihi tasiyan satirlari/etiketleri tekillestir (sonuncusu kalir).

    TEFAS/KYD gibi kaynaklar ayni gun icin birden fazla satir dondurebilir;
    tekrarlanan etiketler pandas'ta reindex islemlerini
    ValueError("cannot reindex on an axis with duplicate labels") ile
    patlatir. Bu yardimci veri sinirinda ve reindex oncesinde cagrilir.
    DataFrame ve Series kabul eder.

    Parameters
    ----------
    data : pd.DataFrame | pd.Series
        Temizlenecek veri. ``col=None`` ise verinin kendi indeksi tekillestirilir.
    col : str | None
        Tarih tasiyan kolon adi (yalniz DataFrame icin); None ise indeks kullanilir.

    Returns
    -------
    pd.DataFrame | pd.Series
        Tekrarlanan tarihleri atilmis veri; bos/temiz girdide ayni nesne.
    """
    if data is None or getattr(data, "empty", True):
        return data

    if col is None or isinstance(data, pd.Series):
        if not data.index.has_duplicates:
            return data
        return data[~data.index.duplicated(keep="last")]

    if col not in data.columns or not data[col].duplicated().any():
        return data
    return data.drop_duplicates(subset=[col], keep="last")


class AbstractFetcher(ABC):
    """
    Fon, benchmark ve risk-free verileri için soyut temel sınıf.
    """

    @abstractmethod
    def get_historical_data(
        self,
        symbol: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> pd.DataFrame:
        """
        Belirtilen sembol için tarihsel fiyat verisini döndürür.

        Returns
        -------
        pd.DataFrame
            En az 'tarih' ve 'fiyat' sütunları içermeli.
        """
        ...

    @abstractmethod
    def search_symbols(self, query: str) -> List[Dict[str, Any]]:
        """
        Sembol/kod araması yapar.

        Returns
        -------
        List[Dict[str, Any]]
            [{'kod': ..., 'unvan': ..., 'tip': ...}, ...]
        """
        ...

    @abstractmethod
    def list_available_symbols(self) -> List[Dict[str, Any]]:
        """
        Kullanılabilir tüm sembolleri listeler.
        """
        ...

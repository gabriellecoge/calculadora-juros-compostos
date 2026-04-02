"""
Busca indicadores do Banco Central do Brasil (SGS):
  - CDI diario: serie 12  -> anualizado por 252 dias uteis
  - IPCA mensal: serie 433 -> acumulado 12 meses

API BCB: https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/{n}?formato=json
"""

import json
import os
from datetime import datetime, timedelta

import requests

BCB_CDI_URL = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados/ultimos/1?formato=json"
)
BCB_IPCA_URL = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/12?formato=json"
)
CACHE_FILE = os.path.join(os.path.dirname(__file__), ".cdi_cache.json")
IPCA_CACHE_FILE = os.path.join(os.path.dirname(__file__), ".ipca_cache.json")
CACHE_TTL_HOURS = 4


def _load_cache() -> dict | None:
    try:
        with open(CACHE_FILE, "r") as f:
            data = json.load(f)
        cached_at = datetime.fromisoformat(data["cached_at"])
        if datetime.now() - cached_at < timedelta(hours=CACHE_TTL_HOURS):
            return data
    except (FileNotFoundError, KeyError, ValueError):
        pass
    return None


def _save_cache(daily_rate: float, reference_date: str) -> None:
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(
                {
                    "daily_rate": daily_rate,
                    "reference_date": reference_date,
                    "cached_at": datetime.now().isoformat(),
                },
                f,
            )
    except OSError:
        pass  # Cache é opcional, não deve quebrar o fluxo


def fetch_cdi() -> dict:
    """
    Retorna dict com:
        - annual_rate  (float): taxa CDI anual em decimal, ex: 0.1375
        - daily_rate   (float): taxa diária em percentual, ex: 0.054266
        - reference_date (str): data de referência da BCB, ex: '31/03/2026'
        - from_cache   (bool): True se veio do cache local
        - error        (str | None): mensagem de erro, se houver

    Nunca levanta exceção — em caso de falha retorna error preenchido e rate None.
    """
    cached = _load_cache()
    if cached:
        daily = cached["daily_rate"]
        annual = (1 + daily / 100) ** 252 - 1
        return {
            "annual_rate": annual,
            "daily_rate": daily,
            "reference_date": cached["reference_date"],
            "from_cache": True,
            "error": None,
        }

    try:
        resp = requests.get(BCB_CDI_URL, timeout=5)
        resp.raise_for_status()
        payload = resp.json()
        daily = float(payload[0]["valor"])
        ref_date = payload[0]["data"]
        annual = (1 + daily / 100) ** 252 - 1
        _save_cache(daily, ref_date)
        return {
            "annual_rate": annual,
            "daily_rate": daily,
            "reference_date": ref_date,
            "from_cache": False,
            "error": None,
        }
    except requests.exceptions.ConnectionError:
        return {"annual_rate": None, "daily_rate": None,
                "reference_date": None, "from_cache": False,
                "error": "Sem conexão com a internet."}
    except requests.exceptions.Timeout:
        return {"annual_rate": None, "daily_rate": None,
                "reference_date": None, "from_cache": False,
                "error": "Timeout ao conectar ao Banco Central."}
    except Exception as e:
        return {"annual_rate": None, "daily_rate": None,
                "reference_date": None, "from_cache": False,
                "error": f"Erro inesperado: {e}"}


def fetch_ipca() -> dict:
    """
    Busca IPCA dos ultimos 12 meses e retorna a taxa anual acumulada.

    Retorna dict com:
        - annual_rate   (float): IPCA acumulado 12 meses em decimal, ex: 0.0487
        - reference_date (str): mes de referencia do ultimo dado
        - from_cache    (bool)
        - error         (str | None)
    """
    # Tenta cache
    try:
        with open(IPCA_CACHE_FILE, "r") as f:
            cached = json.load(f)
        cached_at = datetime.fromisoformat(cached["cached_at"])
        if datetime.now() - cached_at < timedelta(hours=CACHE_TTL_HOURS):
            return {
                "annual_rate": cached["annual_rate"],
                "reference_date": cached["reference_date"],
                "from_cache": True,
                "error": None,
            }
    except (FileNotFoundError, KeyError, ValueError):
        pass

    try:
        resp = requests.get(BCB_IPCA_URL, timeout=5)
        resp.raise_for_status()
        payload = resp.json()

        # Acumula os 12 meses: (1+m1)*(1+m2)*...*(1+m12) - 1
        accumulated = 1.0
        for entry in payload:
            accumulated *= (1 + float(entry["valor"]) / 100)
        annual_rate = accumulated - 1
        ref_date = payload[-1]["data"]

        try:
            with open(IPCA_CACHE_FILE, "w") as f:
                json.dump({
                    "annual_rate": annual_rate,
                    "reference_date": ref_date,
                    "cached_at": datetime.now().isoformat(),
                }, f)
        except OSError:
            pass

        return {
            "annual_rate": annual_rate,
            "reference_date": ref_date,
            "from_cache": False,
            "error": None,
        }
    except requests.exceptions.ConnectionError:
        return {"annual_rate": None, "reference_date": None,
                "from_cache": False, "error": "Sem conexao com a internet."}
    except requests.exceptions.Timeout:
        return {"annual_rate": None, "reference_date": None,
                "from_cache": False, "error": "Timeout ao conectar ao Banco Central."}
    except Exception as e:
        return {"annual_rate": None, "reference_date": None,
                "from_cache": False, "error": f"Erro inesperado: {e}"}

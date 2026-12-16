"""Lingue: testi dell'integrazione (notifiche, barra laterale, diagnosi) da lingue.json, generato da build.py.

Per aggiungere una lingua si traduce un file in lingue/ del repository (docs/TRANSLATIONS.md): qui non si tocca nulla.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DOMAIN


def disponibili(hass: HomeAssistant) -> dict[str, dict]:
    return hass.data.get(DOMAIN, {}).get("lingue", {})


def scegli(hass: HomeAssistant, opzioni: Mapping[str, Any], richiesta: str | None = None) -> str:
    """Lingua fissata nelle opzioni, altrimenti quella richiesta (utente) o quella di HA; inglese se non c'e'."""
    lingue = disponibili(hass)
    for lingua in (opzioni.get("lingua"), richiesta or hass.config.language):
        if lingua and (corta := lingua[:2].lower()) in lingue:
            return corta
    return "en"


def testo(hass: HomeAssistant, lingua: str, chiave: str, **valori: Any) -> str:
    lingue = disponibili(hass)
    t = lingue.get(lingua, {}).get(chiave) or lingue.get("en", {}).get(chiave) or chiave
    for k, v in valori.items():
        t = t.replace("{" + k + "}", str(v))
    return t


def nome_mese(hass: HomeAssistant, lingua: str, mese: int) -> str:
    lingue = disponibili(hass)
    mesi = lingue.get(lingua, {}).get("mesi") or lingue.get("en", {}).get("mesi") or []
    return mesi[mese - 1] if len(mesi) == 12 else str(mese)

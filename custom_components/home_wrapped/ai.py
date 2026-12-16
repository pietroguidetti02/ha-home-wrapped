"""Frasi spiritose scritte dall'agente AI di Home Assistant (servizio ai_task.generate_data). OPZIONALE, spento di base.

- Si accende da Configura > Aspetto ("Frasi scritte dall'AI"); si puo' scegliere quale entita' ai_task usare.
- All'AI arrivano SOLO i numeri gia' calcolati e i nomi che compaiono nelle storie (entita', stanze, persone):
  se l'agente e' un servizio cloud, quei dati escono di casa. Per questo e' spento di base e lo dice la descrizione.
- La generazione puo' durare decine di secondi: parte in background e il risultato resta salvato in
  .storage/home_wrapped.frasi (per periodo e lingua). Il Wrapped si apre subito; le frasi compaiono dalla volta dopo
  (il pannello le richiede di nuovo dopo ~40 s, quindi di solito arrivano gia' durante la prima visione).
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .lingue import disponibili

_LOGGER = logging.getLogger(__name__)
VALIDITA = 24 * 3600   # le frasi del periodo in corso si rifanno al massimo una volta al giorno
MAX_FRASE = 160


def _riassunto(valori: dict, limite: int = 5000) -> str:
    """Numeri e nomi delle pagine in forma compatta (niente liste lunghe: i grafici giornalieri restano fuori)."""

    def pulisci(v: Any, prof: int = 0) -> Any:
        if isinstance(v, (int, float, str)) or v is None:
            return v
        if isinstance(v, dict):
            return {k: pulisci(x, prof + 1) for k, x in v.items() if prof < 3 and not str(k).startswith("__")}
        if isinstance(v, list):
            if len(v) > 12:
                return None
            return [pulisci(x, prof + 1) for x in v[:5]]
        return None

    testo = json.dumps({pid: pulisci(v) for pid, v in valori.items() if v}, ensure_ascii=False, separators=(",", ":"))
    return testo[:limite]


class Frasi:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, 1, f"{DOMAIN}.frasi")
        self.dati: dict | None = None
        self.opzioni: dict = {}
        self._in_corso: set[str] = set()

    async def _carica(self) -> dict:
        if self.dati is None:
            self.dati = await self.store.async_load() or {}
        return self.dati

    async def async_frasi(self, chiave: str, attuale: bool, lang: str, valori: dict, pagine: list[str]) -> dict | None:
        """Frasi gia' pronte per questo periodo/lingua (o None). Se mancano o sono vecchie, ne chiede di nuove in background."""
        if not self.opzioni.get("ai_attiva"):
            return None
        dati = await self._carica()
        voce = dati.get(f"{chiave}-{lang}")
        vecchie = voce is None or (attuale and time.time() - voce.get("t", 0) > VALIDITA)
        if vecchie and f"{chiave}-{lang}" not in self._in_corso:
            self._in_corso.add(f"{chiave}-{lang}")
            self.hass.async_create_background_task(self._genera(chiave, lang, valori, pagine), f"{DOMAIN}_frasi")
        return voce.get("frasi") if voce else None

    async def _genera(self, chiave: str, lang: str, valori: dict, pagine: list[str]) -> None:
        try:
            lingua = disponibili(self.hass).get(lang, {}).get("nome_inglese", "English")
            istruzioni = (
                f"You write the captions of a 'Spotify Wrapped'-style year review of a smart home, in {lingua}. "
                "For each story id below write ONE short, witty, warm sentence (max 110 characters) about its numbers: "
                "playful comparisons are welcome, never mean, no hashtags, at most one emoji. "
                "Skip ids without interesting numbers. Answer ONLY with a JSON object {\"story_id\": \"sentence\"}.\n"
                f"Story ids: {', '.join(pagine)}\nNumbers: {_riassunto(valori)}"
            )
            dati_servizio: dict[str, Any] = {"task_name": "home wrapped captions", "instructions": istruzioni}
            if ent := self.opzioni.get("ai_entita"):
                dati_servizio["entity_id"] = ent
            risposta = await self.hass.services.async_call(
                "ai_task", "generate_data", dati_servizio, blocking=True, return_response=True)
            testo = (risposta or {}).get("data")
            if isinstance(testo, str):
                testo = testo.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                testo = json.loads(testo)
            if not isinstance(testo, dict):
                raise ValueError("risposta non in formato JSON")
            frasi = {pid: str(f).strip()[:MAX_FRASE] for pid, f in testo.items() if pid in pagine and isinstance(f, str) and f.strip()}
            dati = await self._carica()
            dati[f"{chiave}-{lang}"] = {"t": time.time(), "frasi": frasi}
            self.store.async_delay_save(lambda: self.dati, 5)
            _LOGGER.info("Home Wrapped: %s frasi scritte dall'AI per %s", len(frasi), chiave)
        except Exception as err:  # noqa: BLE001 - senza frasi il Wrapped funziona lo stesso
            _LOGGER.warning("Frasi AI non generate: %s", err)
        finally:
            self._in_corso.discard(f"{chiave}-{lang}")

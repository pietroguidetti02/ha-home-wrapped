"""Meteo storico da Open-Meteo (archive-api.open-meteo.com, gratuito, senza chiave, dati CC BY 4.0).

OPZIONALE, spento di base (Configura > Fonti dei dati > "Completa il meteo con Open-Meteo").
Serve quando le statistiche di Home Assistant non coprono tutto l'anno (installazione recente, database ricreato,
nessun pluviometro): riempie SOLO i giorni in cui Home Assistant non ha dati, per temperatura esterna, pioggia e raffiche.
Esce di casa solo la posizione, arrotondata a 2 decimali (circa 1 km). Risultato in cache 12 ore.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
import time

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
URL = "https://archive-api.open-meteo.com/v1/archive"
CACHE = 12 * 3600
# chiave "auto:" della pagina -> pseudo-statistica
PSEUDO = {"temp_esterna": "openmeteo:temperatura", "pioggia": "openmeteo:pioggia", "vento": "openmeteo:raffiche"}
META = {"openmeteo:temperatura": (0, {"has_sum": False}), "openmeteo:pioggia": (0, {"has_sum": True}),
        "openmeteo:raffiche": (0, {"has_sum": False})}
ATTRIBUZIONE = "Open-Meteo.com (CC BY 4.0)"


class OpenMeteo:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._cache: dict[tuple, tuple[float, dict]] = {}

    async def async_giorni(self, anno: int) -> dict[str, list[tuple[float, dict]]]:
        """{pseudo_id: [(timestamp inizio giorno, riga statistica)]} per l'anno (fino a ~5 giorni fa)."""
        lat, lon = round(self.hass.config.latitude, 2), round(self.hass.config.longitude, 2)
        chiave = (anno, lat, lon)
        if (c := self._cache.get(chiave)) and time.monotonic() - c[0] < CACHE:
            return c[1]
        oggi = dt_util.now().date()
        fine = min(date(anno, 12, 31), oggi - timedelta(days=1))
        if fine < date(anno, 1, 1):
            return {}
        parametri = {
            "latitude": lat, "longitude": lon, "start_date": f"{anno}-01-01", "end_date": fine.isoformat(),
            "daily": "temperature_2m_mean,temperature_2m_min,temperature_2m_max,precipitation_sum,wind_gusts_10m_max",
            "timezone": str(dt_util.get_default_time_zone()), "wind_speed_unit": "kmh",
        }
        try:
            sessione = async_get_clientsession(self.hass)
            async with sessione.get(URL, params=parametri, timeout=30) as r:
                r.raise_for_status()
                dati = (await r.json()).get("daily", {})
        except Exception as err:  # noqa: BLE001 - senza internet si usano solo i dati di casa
            _LOGGER.warning("Open-Meteo non raggiungibile: %s", err)
            return {}
        tz = dt_util.get_default_time_zone()
        out: dict[str, list] = {k: [] for k in META}
        for i, giorno in enumerate(dati.get("time", [])):
            ts = datetime.fromisoformat(giorno).replace(tzinfo=tz).timestamp()
            val = lambda campo: (dati.get(campo) or [None] * (i + 1))[i]  # noqa: E731
            if (m := val("temperature_2m_mean")) is not None:
                out["openmeteo:temperatura"].append((ts, {"start": ts, "mean": m, "min": val("temperature_2m_min"),
                                                          "max": val("temperature_2m_max")}))
            if (p := val("precipitation_sum")) is not None:
                out["openmeteo:pioggia"].append((ts, {"start": ts, "change": p, "max": p, "mean": p}))
            if (w := val("wind_gusts_10m_max")) is not None:
                out["openmeteo:raffiche"].append((ts, {"start": ts, "max": w, "mean": w}))
        self._cache[chiave] = (time.monotonic(), out)
        return out

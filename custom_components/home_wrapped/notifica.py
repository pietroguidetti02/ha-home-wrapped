"""La notifica "Il tuo Wrapped e' pronto", come quella di Spotify.

Si configura da Configura > Notifica: giorno (MM-GG, predefinito 12-01), ora, a quali servizi notify mandarla.
Toccandola nell'app Companion si apre /home-wrapped a schermo intero (clickAction su Android, url su iOS).
Parte una sola volta per anno (ricordato in .storage/home_wrapped.notifica); il servizio home_wrapped.invia_notifica
la manda subito (per provarla), senza segnare l'anno come fatto.
"""
from __future__ import annotations

from datetime import datetime
import logging

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, PANNELLO

_LOGGER = logging.getLogger(__name__)
PREDEFINITI = {"notifica_giorno": "12-01", "notifica_ora": "18:00"}


def testi(hass: HomeAssistant, opzioni: dict, anno: int) -> tuple[str, str]:
    it = (hass.config.language or "").startswith("it")
    titolo = opzioni.get("notifica_titolo") or (f"Il tuo {anno} in casa è pronto 🎁" if it else f"Your {anno} at home is ready 🎁")
    testo = opzioni.get("notifica_testo") or (
        "Tocca per vedere com'è andato l'anno della casa." if it else "Tap to see how your home's year went.")
    return titolo, testo


async def async_invia(hass: HomeAssistant, opzioni: dict, anno: int) -> int:
    """Manda la notifica a tutti i servizi scelti. Restituisce quanti invii sono riusciti."""
    titolo, testo = testi(hass, opzioni, anno)
    url = f"/{PANNELLO}?anno={anno}"
    riusciti = 0
    for servizio in opzioni.get("notifica_servizi", []):
        dominio, _, nome = servizio.partition(".")
        if dominio != "notify" or not hass.services.has_service("notify", nome):
            _LOGGER.warning("Servizio di notifica non trovato: %s", servizio)
            continue
        try:
            await hass.services.async_call("notify", nome, {
                "title": titolo, "message": testo,
                "data": {"clickAction": url, "url": url, "tag": f"home_wrapped_{anno}", "group": "home_wrapped"},
            }, blocking=True)
            riusciti += 1
        except Exception as err:  # noqa: BLE001 - un telefono spento non deve bloccare gli altri
            _LOGGER.warning("Notifica %s non inviata: %s", servizio, err)
    return riusciti


class Notifica:
    def __init__(self, hass: HomeAssistant, opzioni: dict) -> None:
        self.hass = hass
        self.opzioni = opzioni
        self.store: Store = Store(hass, 1, f"{DOMAIN}.notifica")
        self.inviate: list[int] = []
        self._annulla = None

    async def async_avvia(self) -> None:
        self.inviate = (await self.store.async_load() or {}).get("inviate", [])
        self.programma()

    @callback
    def programma(self) -> None:
        if self._annulla:
            self._annulla()
            self._annulla = None
        if not self.opzioni.get("notifica_attiva") or not self.opzioni.get("notifica_servizi"):
            return
        ora = self.opzioni.get("notifica_ora") or PREDEFINITI["notifica_ora"]
        try:
            h, m = (int(x) for x in ora.split(":")[:2])
        except ValueError:
            h, m = 18, 0
        self._annulla = async_track_time_change(self.hass, self._controlla, hour=h, minute=m, second=0)

    @callback
    def ferma(self) -> None:
        if self._annulla:
            self._annulla()
            self._annulla = None

    @callback
    def _controlla(self, ora: datetime) -> None:
        """Ogni giorno all'ora scelta: se e' il giorno giusto e quest'anno non e' ancora partita, la manda."""
        oggi = dt_util.as_local(ora)
        giorno = self.opzioni.get("notifica_giorno") or PREDEFINITI["notifica_giorno"]
        if f"{oggi.month:02d}-{oggi.day:02d}" != giorno.strip():
            return
        anno = oggi.year - 1 if oggi.month == 1 else oggi.year  # a gennaio si festeggia l'anno appena finito
        if anno in self.inviate:
            return
        self.inviate.append(anno)
        self.hass.async_create_task(self._invia(anno))

    async def _invia(self, anno: int) -> None:
        await self.store.async_save({"inviate": self.inviate})
        n = await async_invia(self.hass, self.opzioni, anno)
        _LOGGER.info("Notifica Home Wrapped %s inviata a %s servizi", anno, n)

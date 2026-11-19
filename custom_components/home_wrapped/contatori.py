"""Contatori dell'anno, accumulati in diretta.

Il recorder di Home Assistant tiene i singoli cambi di stato solo per pochi giorni (purge_keep_days, predefinito 10),
quindi "quante volte si e' accesa la luce in un anno" non si puo' chiedere al database a fine anno.
Home Wrapped tiene da se' dei contatori piccoli, salvati in .storage/home_wrapped.<anno>:

  e[entity_id] = {"n": {stato: volte}, "s": {stato: secondi}, "g": {"MMGG": volte entrato in uno stato attivo}}
  a[automation_id] = {"n": esecuzioni, "h": [24 ore], "g": {"MMGG": n}}
  v[tipo_evento] = {"n": volte, "g": {"MMGG": n}, "top": {campo: {valore: volte}}}

Tutto avviene in callback sul loop (solo somme in dizionari, niente I/O); il salvataggio e' ritardato (Store).
"""
from __future__ import annotations

from datetime import datetime
import logging

from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, DOMINI_CONTATI, MAX_VALORI_TOP, STATI_IGNORATI

_LOGGER = logging.getLogger(__name__)
SALVA_DOPO = 300  # secondi
STATI_ATTIVI = {"on", "open", "opening", "home", "playing", "heat", "cool", "heat_cool", "unlocked", "triggered",
                "cleaning", "mowing", "armed_home", "armed_away", "armed_night", "armed_vacation", "armed_custom_bypass"}


def _giorno(t: datetime) -> str:
    t = dt_util.as_local(t)
    return f"{t.month:02d}{t.day:02d}"


class Contatori:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.anno = dt_util.now().year
        self.store: Store | None = None
        self.dati: dict = {}
        self.eventi: set[str] = set()   # tipi di evento da contare (dichiarati dalle pagine)
        self.campi_top: dict[str, set[str]] = {}
        self._annulla: list = []

    def _vuoto(self) -> dict:
        return {"dal": dt_util.utcnow().isoformat(), "e": {}, "a": {}, "v": {}}

    async def async_avvia(self, eventi: set[str], campi_top: dict[str, set[str]]) -> None:
        self.eventi = set(eventi)
        self.campi_top = {k: set(v) for k, v in campi_top.items()}
        await self._carica_anno(self.anno)
        bus = self.hass.bus
        self._annulla.append(bus.async_listen(EVENT_STATE_CHANGED, self._stato, event_filter=self._filtro))
        self._annulla.append(bus.async_listen("automation_triggered", self._automazione))
        for tipo in self.eventi:
            self._annulla.append(bus.async_listen(tipo, self._evento))
        self._annulla.append(bus.async_listen_once(EVENT_HOMEASSISTANT_FINAL_WRITE, self._salva_subito))

    @callback
    def aggiungi_eventi(self, eventi: set[str], campi_top: dict[str, set[str]]) -> None:
        """Eventi chiesti da pagine nuove (file utente o YAML della card): da ora in poi si contano anche quelli."""
        for tipo, campi in campi_top.items():
            self.campi_top.setdefault(tipo, set()).update(campi)
        for tipo in eventi - self.eventi:
            self.eventi.add(tipo)
            self._annulla.append(self.hass.bus.async_listen(tipo, self._evento))

    async def _carica_anno(self, anno: int) -> None:
        if self.store is not None:
            await self.store.async_save(self.dati)
        self.anno = anno
        self.store = Store(self.hass, 1, f"{DOMAIN}.{anno}")
        self.dati = await self.store.async_load() or self._vuoto()

    async def async_ferma(self) -> None:
        for annulla in self._annulla:
            annulla()
        self._annulla.clear()
        if self.store is not None:
            await self.store.async_save(self.dati)

    async def async_anno(self, anno: int) -> dict:
        """Dati di un anno (quello in corso o uno passato, solo lettura)."""
        if anno == self.anno:
            return self.dati
        return await Store(self.hass, 1, f"{DOMAIN}.{anno}").async_load() or {}

    @callback
    def _salva_subito(self, _event: Event) -> None:
        if self.store is not None:
            self.store.async_delay_save(lambda: self.dati, 0)

    @callback
    def _cambio_anno(self, ora: datetime) -> bool:
        """Al primo evento del nuovo anno chiude il vecchio (salvataggio) e ne apre uno nuovo."""
        if dt_util.as_local(ora).year == self.anno:
            return False
        self.hass.async_create_task(self._carica_anno(dt_util.as_local(ora).year))
        return True

    @callback
    def _filtro(self, data) -> bool:
        return data["entity_id"].split(".", 1)[0] in DOMINI_CONTATI

    @callback
    def _stato(self, event: Event) -> None:
        nuovo, vecchio = event.data.get("new_state"), event.data.get("old_state")
        if nuovo is None or self._cambio_anno(nuovo.last_changed):
            return
        if vecchio is not None and vecchio.state == nuovo.state:
            return  # cambiano solo gli attributi
        e = self.dati["e"].setdefault(event.data["entity_id"], {"n": {}, "s": {}, "g": {}})
        if vecchio is not None and vecchio.state not in STATI_IGNORATI:
            inizio = max(vecchio.last_changed, dt_util.as_utc(datetime(self.anno, 1, 1, tzinfo=dt_util.get_default_time_zone())))
            secondi = (nuovo.last_changed - inizio).total_seconds()
            if secondi > 0:
                e["s"][vecchio.state] = round(e["s"].get(vecchio.state, 0) + secondi)
        if nuovo.state not in STATI_IGNORATI and vecchio is not None and vecchio.state not in STATI_IGNORATI:
            e["n"][nuovo.state] = e["n"].get(nuovo.state, 0) + 1
            if nuovo.state in STATI_ATTIVI:
                g = _giorno(nuovo.last_changed)
                e["g"][g] = e["g"].get(g, 0) + 1
        self.store.async_delay_save(lambda: self.dati, SALVA_DOPO)

    @callback
    def _automazione(self, event: Event) -> None:
        if self._cambio_anno(event.time_fired):
            return
        eid = event.data.get("entity_id")
        if not eid:
            return
        a = self.dati["a"].setdefault(eid, {"n": 0, "h": [0] * 24, "g": {}})
        a["n"] += 1
        a["h"][dt_util.as_local(event.time_fired).hour] += 1
        g = _giorno(event.time_fired)
        a["g"][g] = a["g"].get(g, 0) + 1
        self.store.async_delay_save(lambda: self.dati, SALVA_DOPO)

    @callback
    def _evento(self, event: Event) -> None:
        if self._cambio_anno(event.time_fired):
            return
        v = self.dati["v"].setdefault(event.event_type, {"n": 0, "g": {}, "top": {}})
        v["n"] += 1
        g = _giorno(event.time_fired)
        v["g"][g] = v["g"].get(g, 0) + 1
        for campo in self.campi_top.get(event.event_type, ()):
            valore = event.data.get(campo)
            if valore in (None, ""):
                continue
            top = v["top"].setdefault(campo, {})
            valore = str(valore)[:60]
            if valore in top or len(top) < MAX_VALORI_TOP:
                top[valore] = top.get(valore, 0) + 1
        self.store.async_delay_save(lambda: self.dati, SALVA_DOPO)

    def secondi_in_corso(self, entity_id: str, stato: str) -> float:
        """Tempo nello stato attuale non ancora registrato (l'entita' e' ancora in quello stato)."""
        st = self.hass.states.get(entity_id)
        if st is None or st.state != stato:
            return 0
        inizio = max(st.last_changed, dt_util.as_utc(datetime(self.anno, 1, 1, tzinfo=dt_util.get_default_time_zone())))
        return max(0, (dt_util.utcnow() - inizio).total_seconds())

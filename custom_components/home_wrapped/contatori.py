"""Contatori dell'anno, accumulati in diretta.

Il recorder di Home Assistant tiene i singoli cambi di stato solo per pochi giorni (purge_keep_days, predefinito 10),
quindi "quante volte si e' accesa la luce in un anno" non si puo' chiedere al database a fine anno.
Home Wrapped tiene da se' dei contatori piccoli, salvati in .storage/home_wrapped.<anno>:

  e[entity_id] = {"n": {stato: volte}, "s": {stato: secondi}, "g": {"MMGG": volte entrato in uno stato attivo},
                  "sm": {stato: [secondi per mese x12]}, "tardi": {"m": minuti dopo mezzanotte (+1440 se notte), "g": "MMGG"}}
  a[automation_id] = {"n": esecuzioni, "h": [24 ore], "g": {"MMGG": n}}
  v[tipo_evento] = {"n": volte, "g": {"MMGG": n}, "top": {campo: {valore: volte}}}
  u[user_id] = {dominio: volte}      azioni fatte A MANO da un utente (contesto del cambio di stato)

Al primo avvio dell'anno recupera dal recorder i giorni ancora presenti (async_recupera, nell'executor del recorder).
Tutto il resto avviene in callback sul loop (solo somme in dizionari, niente I/O); il salvataggio e' ritardato (Store).
"""
from __future__ import annotations

from datetime import datetime, timedelta
import json
import logging

from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, DOMINI_CONTATI, MAX_VALORI_TOP, STATI_IGNORATI

_LOGGER = logging.getLogger(__name__)
SALVA_OGNI = timedelta(minutes=5)   # salvataggio periodico dei contatori (se sono cambiati)
BLOCCO_RECUPERO = 100               # entita' per ogni lettura dal recorder durante il recupero
STATI_ATTIVI = {"on", "open", "opening", "home", "playing", "heat", "cool", "heat_cool", "unlocked", "triggered",
                "cleaning", "mowing", "armed_home", "armed_away", "armed_night", "armed_vacation", "armed_custom_bypass"}
DOMINI_AZIONI = {"light", "switch", "cover", "lock", "climate", "media_player", "fan", "alarm_control_panel"}


def _giorno(t: datetime) -> str:
    t = dt_util.as_local(t)
    return f"{t.month:02d}{t.day:02d}"


def _inizio_anno(anno: int) -> datetime:
    return dt_util.as_utc(datetime(anno, 1, 1, tzinfo=dt_util.get_default_time_zone()))


def _aggiungi_secondi(e: dict, stato: str, da: datetime, a: datetime) -> None:
    """Somma il tempo passato in uno stato, diviso anche per mese (per i riepiloghi mensili)."""
    secondi = (a - da).total_seconds()
    if secondi <= 0:
        return
    e["s"][stato] = round(e["s"].get(stato, 0) + secondi)
    sm = e.setdefault("sm", {}).setdefault(stato, [0] * 12)
    t = da
    while t < a:  # spezza sui confini di mese
        loc = dt_util.as_local(t)
        prossimo = dt_util.as_utc(datetime(loc.year + (loc.month == 12), loc.month % 12 + 1, 1, tzinfo=loc.tzinfo))
        fine = min(a, prossimo)
        sm[loc.month - 1] = round(sm[loc.month - 1] + (fine - t).total_seconds())
        t = fine


def unisci(dest: dict, parziale: dict) -> None:
    """Somma i contatori di "parziale" (recupero dal recorder) in "dest" (quelli in diretta)."""
    for eid, e in parziale.get("e", {}).items():
        d = dest["e"].setdefault(eid, {"n": {}, "s": {}, "g": {}})
        for campo in ("n", "s", "g"):
            for k, v in e.get(campo, {}).items():
                d[campo][k] = d[campo].get(k, 0) + v
        for stato, mesi in e.get("sm", {}).items():
            dm = d.setdefault("sm", {}).setdefault(stato, [0] * 12)
            for i, v in enumerate(mesi):
                dm[i] += v
        if (t := e.get("tardi")) and t["m"] > d.get("tardi", {}).get("m", 0):
            d["tardi"] = t
    for eid, a in parziale.get("a", {}).items():
        d = dest["a"].setdefault(eid, {"n": 0, "h": [0] * 24, "g": {}})
        d["n"] += a["n"]
        d["h"] = [x + y for x, y in zip(d["h"], a["h"])]
        for g, n in a["g"].items():
            d["g"][g] = d["g"].get(g, 0) + n
    for tipo, v in parziale.get("v", {}).items():
        d = dest["v"].setdefault(tipo, {"n": 0, "g": {}, "top": {}})
        d["n"] += v["n"]
        for g, n in v["g"].items():
            d["g"][g] = d["g"].get(g, 0) + n
        for campo, valori in v.get("top", {}).items():
            dt_ = d["top"].setdefault(campo, {})
            for k, n in valori.items():
                if k in dt_ or len(dt_) < MAX_VALORI_TOP:
                    dt_[k] = dt_.get(k, 0) + n


def conta_automazione(dati: dict, eid: str, quando: datetime) -> None:
    a = dati["a"].setdefault(eid, {"n": 0, "h": [0] * 24, "g": {}})
    a["n"] += 1
    a["h"][dt_util.as_local(quando).hour] += 1
    g = _giorno(quando)
    a["g"][g] = a["g"].get(g, 0) + 1


def conta_evento(dati: dict, tipo: str, quando: datetime, dati_evento: dict, campi: set[str]) -> None:
    v = dati["v"].setdefault(tipo, {"n": 0, "g": {}, "top": {}})
    v["n"] += 1
    g = _giorno(quando)
    v["g"][g] = v["g"].get(g, 0) + 1
    for campo in campi:
        valore = dati_evento.get(campo)
        if valore in (None, ""):
            continue
        top = v["top"].setdefault(campo, {})
        valore = str(valore)[:60]
        if valore in top or len(top) < MAX_VALORI_TOP:
            top[valore] = top.get(valore, 0) + 1


def registra(dati: dict, anno: int, eid: str, vecchio: str | None, vecchio_da: datetime | None,
             nuovo: str, quando: datetime, utente: str | None = None) -> None:
    """Un cambio di stato. Usata sia in diretta sia nel recupero dal recorder."""
    if vecchio == nuovo:
        return
    e = dati["e"].setdefault(eid, {"n": {}, "s": {}, "g": {}})
    if vecchio is not None and vecchio not in STATI_IGNORATI and vecchio_da is not None:
        _aggiungi_secondi(e, vecchio, max(vecchio_da, _inizio_anno(anno)), quando)
    if nuovo in STATI_IGNORATI or vecchio is None or vecchio in STATI_IGNORATI:
        return
    e["n"][nuovo] = e["n"].get(nuovo, 0) + 1
    if nuovo in STATI_ATTIVI:
        g = _giorno(quando)
        e["g"][g] = e["g"].get(g, 0) + 1
    dominio = eid.split(".", 1)[0]
    if dominio == "person" and nuovo == "home":
        loc = dt_util.as_local(quando)
        minuti = loc.hour * 60 + loc.minute + (1440 if loc.hour < 5 else 0)  # 01:30 conta come "piu' tardi" delle 23:00
        if minuti >= 20 * 60 and minuti > e.get("tardi", {}).get("m", 0):
            e["tardi"] = {"m": minuti, "g": _giorno(quando)}
    if utente and dominio in DOMINI_AZIONI and nuovo in STATI_ATTIVI:
        u = dati.setdefault("u", {}).setdefault(utente, {})
        u[dominio] = u.get(dominio, 0) + 1


class Contatori:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.anno = dt_util.now().year
        self.store: Store | None = None
        self.dati: dict = {}
        self.eventi: set[str] = set()   # tipi di evento da contare (dichiarati dalle pagine)
        self.campi_top: dict[str, set[str]] = {}
        self._annulla: list = []
        self._nuovo = False
        self._sporco = False

    def _vuoto(self) -> dict:
        ora = dt_util.utcnow().isoformat()
        # "dal" = da quando ci sono dati (si sposta indietro col recupero); "diretta_dal" = inizio del conteggio in diretta
        return {"dal": ora, "diretta_dal": ora, "e": {}, "a": {}, "v": {}, "u": {}}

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
        self._annulla.append(async_track_time_interval(self.hass, self._salva_periodico, SALVA_OGNI))
        if self._nuovo:
            self.hass.async_create_background_task(self.async_recupera(), f"{DOMAIN}_recupero")
        if not self.dati.get("recupero_eventi_fatto"):
            self.hass.async_create_background_task(self.async_recupera_eventi(), f"{DOMAIN}_recupero_eventi")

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
        caricati = await self.store.async_load()
        self._nuovo = caricati is None or not caricati.get("recupero_fatto")
        self.dati = caricati or self._vuoto()

    async def async_recupera(self) -> None:
        """Primo avvio dell'anno: rilegge dal recorder i cambi di stato ancora presenti (di solito gli ultimi 10 giorni,
        anche milioni di righe) e li somma ai contatori. Lettura E conteggio girano nell'executor del recorder, a blocchi
        di BLOCCO_RECUPERO entita'; sul loop resta solo la somma dei risultati (unisci). Gli eventi in diretta restano
        validi perche' il recupero si ferma all'istante in cui e' partito."""
        try:
            from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415
        except ImportError:
            return
        # fino a quando e' partito il conteggio in diretta: cosi' niente viene contato due volte
        fine = dt_util.parse_datetime(self.dati.get("diretta_dal") or self.dati.get("dal", "")) or dt_util.utcnow()
        inizio = _inizio_anno(self.anno)
        anno = self.anno
        ids = [s.entity_id for s in self.hass.states.async_all() if s.domain in DOMINI_CONTATI]

        def lavora(blocco: list[str]) -> tuple[dict, int, datetime]:
            storico = history.get_significant_states(self.hass, inizio, fine, blocco, significant_changes_only=False,
                                                     minimal_response=True, no_attributes=True)
            parziale: dict = {"e": {}, "u": {}}
            n, primo = 0, fine
            for eid, stati in storico.items():
                prec = None
                for st in stati:  # minimal_response: il primo e' uno State, gli altri dei dict
                    if isinstance(st, State):
                        stato, quando = st.state, st.last_changed
                    else:
                        stato = st.get("state")
                        quando = dt_util.parse_datetime(st.get("last_changed") or "") or None
                    if quando is None or stato is None:
                        continue
                    primo = min(primo, quando)
                    if prec is not None:
                        registra(parziale, anno, eid, prec[0], prec[1], stato, quando)
                        n += 1
                    prec = (stato, quando)
            return parziale, n, primo

        recuperati, primo = 0, fine
        istanza = get_instance(self.hass)
        for i in range(0, len(ids), BLOCCO_RECUPERO):
            try:
                parziale, n, p = await istanza.async_add_executor_job(lavora, ids[i:i + BLOCCO_RECUPERO])
            except Exception:  # noqa: BLE001 - il recupero e' un di piu': se fallisce si parte da oggi
                _LOGGER.exception("Recupero dal recorder non riuscito")
                return
            if anno != self.anno:
                return  # e' cambiato l'anno nel frattempo
            unisci(self.dati, parziale)
            recuperati += n
            primo = min(primo, p)
        if recuperati:
            self.dati["dal"] = min(dt_util.parse_datetime(self.dati["dal"]) or fine, primo).isoformat()
            self.dati["recuperati"] = recuperati
        self.dati["recupero_fatto"] = True
        self.store.async_delay_save(lambda: self.dati, 0)
        _LOGGER.info("Home Wrapped: recuperati %s cambi di stato dal recorder (dal %s)", recuperati, self.dati["dal"])

    async def async_recupera_eventi(self) -> None:
        """Primo avvio: esecuzioni delle automazioni (automation_triggered) e gli eventi chiesti dalle pagine
        (es. flightradar24_entry) ancora presenti nel recorder. Query SQL in sola lettura nell'executor del recorder,
        conteggio anche li'; sul loop solo la somma. Si ferma all'inizio del conteggio in diretta (niente doppi)."""
        try:
            from sqlalchemy import bindparam, text  # noqa: PLC0415

            from homeassistant.components.recorder import get_instance  # noqa: PLC0415
            from homeassistant.components.recorder.util import session_scope  # noqa: PLC0415
        except ImportError:
            return
        fine = dt_util.parse_datetime(self.dati.get("diretta_dal", ""))
        azzera = fine is None  # file di una versione vecchia: non si sa quando e' partita la diretta
        if azzera:             # -> si recupera fino ad ora e si buttano le esecuzioni contate in diretta finora
            fine = dt_util.utcnow()
        inizio, anno = _inizio_anno(self.anno), self.anno
        tipi = ["automation_triggered", *sorted(self.eventi)]
        campi = {k: set(v) for k, v in self.campi_top.items()}
        sql = text(
            "SELECT t.event_type, e.time_fired_ts, d.shared_data FROM events e "
            "JOIN event_types t ON e.event_type_id = t.event_type_id "
            "LEFT JOIN event_data d ON e.data_id = d.data_id "
            "WHERE t.event_type IN :tipi AND e.time_fired_ts >= :da AND e.time_fired_ts < :a"
        ).bindparams(bindparam("tipi", expanding=True))

        def lavora() -> tuple[dict, int]:
            parziale: dict = {"a": {}, "v": {}}
            n = 0
            with session_scope(hass=self.hass, read_only=True) as sessione:
                righe = sessione.execute(sql, {"tipi": tipi, "da": inizio.timestamp(), "a": fine.timestamp()})
                for tipo, ts, dati_json in righe:
                    try:
                        dati_evento = json.loads(dati_json) if dati_json else {}
                    except ValueError:
                        dati_evento = {}
                    quando = dt_util.utc_from_timestamp(ts)
                    if tipo == "automation_triggered":
                        if eid := dati_evento.get("entity_id"):
                            conta_automazione(parziale, eid, quando)
                            n += 1
                    else:
                        conta_evento(parziale, tipo, quando, dati_evento, campi.get(tipo, set()))
                        n += 1
            return parziale, n

        try:
            parziale, n = await get_instance(self.hass).async_add_executor_job(lavora)
        except Exception:  # noqa: BLE001 - il recupero e' un di piu': se fallisce si parte da oggi
            _LOGGER.exception("Recupero degli eventi dal recorder non riuscito")
            return
        if anno != self.anno:
            return
        if azzera:
            self.dati["a"] = {}
            for tipo in tipi[1:]:
                self.dati["v"].pop(tipo, None)
            self.dati["diretta_dal"] = fine.isoformat()
        unisci(self.dati, parziale)
        self.dati["recupero_eventi_fatto"] = True
        self.dati["eventi_recuperati"] = n
        self.store.async_delay_save(lambda: self.dati, 0)
        _LOGGER.info("Home Wrapped: recuperati %s eventi (automazioni e altri) dal recorder", n)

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
    def _salva_periodico(self, _ora: datetime) -> None:
        if self._sporco and self.store is not None:
            self._sporco = False
            self.store.async_delay_save(lambda: self.dati, 0)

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
        utente = nuovo.context.user_id if nuovo.context and not nuovo.context.parent_id else None
        registra(self.dati, self.anno, event.data["entity_id"], vecchio.state if vecchio else None,
                 vecchio.last_changed if vecchio else None, nuovo.state, nuovo.last_changed, utente)
        self._sporco = True

    @callback
    def _automazione(self, event: Event) -> None:
        if self._cambio_anno(event.time_fired):
            return
        eid = event.data.get("entity_id")
        if not eid:
            return
        conta_automazione(self.dati, eid, event.time_fired)
        self._sporco = True

    @callback
    def _evento(self, event: Event) -> None:
        if self._cambio_anno(event.time_fired):
            return
        conta_evento(self.dati, event.event_type, event.time_fired, event.data, self.campi_top.get(event.event_type, set()))
        self._sporco = True

    def secondi_in_corso(self, entity_id: str, stato: str) -> float:
        """Tempo nello stato attuale non ancora registrato (l'entita' e' ancora in quello stato)."""
        st = self.hass.states.get(entity_id)
        if st is None or st.state != stato:
            return 0
        inizio = max(st.last_changed, _inizio_anno(self.anno))
        return max(0, (dt_util.utcnow() - inizio).total_seconds())

"""Calcola i numeri di ogni pagina partendo dalla sua sezione "dati".

Tipi di dato (documentati anche in docs/PAGINE.md, che e' quello da dare a un'AI per creare pagine nuove):
  statistica     statistiche a lungo termine del recorder (restano per sempre): totale, mesi, max, min, media,
                 giorno_max, giorno_min, somma_max_giornalieri, giorni (serie giornaliera per i grafici),
                 fascia_giorni (min/media/max di ogni giorno, per le temperature)
  mesi_conteggio quante attivazioni per mese (12 valori), dai contatori
  conteggio      quante volte le entita' sono entrate in uno stato (contatori di Home Wrapped)
  ore            quante ore sono rimaste in uno stato
  giorno_record  il giorno con piu' ingressi in uno stato attivo
  classifica     le prime N entita' per conteggio o ore
  automazioni    esecuzioni totali, percentuale notturna, top N con descrizione
  eventi         quante volte e' arrivato un evento (es. flightradar24_entry), giorno record, valore piu' frequente
  persone        percentuale di tempo a casa per persona
  pianta         stanze (da NeonPlan 3D se c'e', altrimenti le Aree) con le ore di luce accesa
  stato          stato attuale o attributo di un'entita'
  giorno_strano  il giorno piu' "fuori dal normale" (attivita' totale rispetto alla media) e chi l'ha causato
  azioni_persone chi ha fatto piu' azioni A MANO (luci, tapparelle...) dall'app o dalla dashboard
  rientri        il rientro a casa piu' tardivo (dopo le 20) di ogni persona
  formula        conto tra altri valori, es. "(prodotti - immessa) / prodotti * 100" (solo numeri, + - * / e parentesi)
  personalita    sceglie una "personalita'" dalle regole, guardando i valori delle altre pagine

Periodo: anno intero, oppure un mese (mese=1..12) per il riepilogo mensile. In un mese i conteggi vengono dai
contatori giornalieri "g" (ingressi negli stati attivi) e le ore dai secondi per mese "sm".
Confronto: un dato con "confronto": true viene calcolato anche per l'anno (o mese) prima -> <dato>_prec e <dato>_var (%).

Le query al database girano nell'executor del recorder (mai sul loop) e il risultato resta in cache un'ora.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from fnmatch import fnmatch
import ast
import json
import operator
import logging
import time
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import get_metadata, statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .const import AUTO, CACHE_SECONDI
from .openmeteo import ATTRIBUZIONE, META as META_OM, PSEUDO as PSEUDO_OM, OpenMeteo
from .contatori import STATI_ATTIVI, Contatori

_LOGGER = logging.getLogger(__name__)


class Raccolta:
    def __init__(self, hass: HomeAssistant, contatori: Contatori) -> None:
        self.hass = hass
        self.contatori = contatori
        self.opzioni: dict = {}
        self._cache: dict[str, tuple[float, dict]] = {}
        self.openmeteo = OpenMeteo(hass)

    def svuota_cache(self) -> None:
        self._cache.clear()

    # ---------- selezione entita' ----------
    def _area(self, voce: er.RegistryEntry | None) -> str | None:
        if voce is None:
            return None
        if voce.area_id:
            return voce.area_id
        if voce.device_id and (dev := dr.async_get(self.hass).async_get(voce.device_id)):
            return dev.area_id
        return None

    def risolvi(self, fonte: Any) -> list[str]:
        """fonte: "light.x" | ["a", "b"] | "auto:pioggia" | {dominio, device_class, integrazione, chiave, parole, area, escludi}."""
        if not fonte:
            return []
        if isinstance(fonte, list):
            out: list[str] = []
            for f in fonte:
                out += [e for e in self.risolvi(f) if e not in out]
            return out
        if isinstance(fonte, str):
            if fonte.startswith("auto:"):
                chiave = fonte[5:]
                scelta = self.opzioni.get("fonti", {}).get(chiave)
                if scelta:
                    return [scelta] if isinstance(scelta, str) else list(scelta)
                for regola in AUTO.get(chiave, []):
                    if trovate := self.risolvi(regola):
                        return trovate[:1]
                return []
            if fonte.startswith("energia:"):
                return [fonte]  # espansa in _calcola con le statistiche del pannello Energia
            return [fonte] if self.hass.states.get(fonte) else []
        reg = er.async_get(self.hass)
        parole = [p.lower() for p in fonte.get("parole", [])]
        escludi = [p.lower() for p in fonte.get("escludi", [])]
        out = []
        for st in self.hass.states.async_all(fonte.get("dominio")):
            eid, nome = st.entity_id, (st.name or "").lower()
            if (dc := fonte.get("device_class")) and st.attributes.get("device_class") not in ([dc] if isinstance(dc, str) else dc):
                continue
            if parole and not any(p in eid or p in nome for p in parole):
                continue
            if escludi and any(p in eid or p in nome for p in escludi):
                continue
            if (c := fonte.get("contiene")) and c not in eid:
                continue
            voce = reg.async_get(eid)
            if (integ := fonte.get("integrazione")) and (voce is None or voce.platform != integ):
                continue
            if (chiave := fonte.get("chiave")) and (voce is None or not (
                    voce.translation_key == chiave or (voce.unique_id or "").endswith(chiave))):
                continue
            if (area := fonte.get("area")) and self._area(voce) != area:
                continue
            out.append(eid)
        return out

    # ---------- statistiche a lungo termine ----------
    async def _statistiche(self, ids: set[str], inizio: datetime, fine: datetime, orarie: set[str] | None = None):
        if not ids:
            return {}, {}, {}, {}

        def leggi():
            meta = get_metadata(self.hass, statistic_ids=ids)
            tipi = {"change", "max", "min", "mean"}
            mesi = statistics_during_period(self.hass, inizio, fine, ids, "month", None, tipi)
            giorni = statistics_during_period(self.hass, inizio, fine, ids, "day", None, tipi)
            ore = statistics_during_period(self.hass, inizio, fine, orarie, "hour", None, {"mean", "max"}) if orarie else {}
            return meta, mesi, giorni, ore

        return await get_instance(self.hass).async_add_executor_job(leggi)

    @staticmethod
    def _ha_somma(meta: dict, sid: str) -> bool:
        m = meta.get(sid)
        return bool(m and m[1].get("has_sum"))

    def _statistica(self, d: dict, ids: list[str], meta, mesi, giorni, ore, inizio: datetime, mese: int | None) -> Any:
        calcolo = d.get("calcolo", "totale")
        ids = [i for i in ids if i in meta]
        if not ids:
            return None
        somma = all(self._ha_somma(meta, i) for i in ids)
        if calcolo == "cicli":
            return self._cicli(ids, ore, float(d.get("soglia", 100)))
        if calcolo == "mesi" and mese:
            return None
        if calcolo in ("totale", "mesi"):
            per_mese = [0.0] * 12
            trovato = False
            for sid in ids:
                for r in mesi.get(sid, []):
                    v = r.get("change") if somma else r.get("mean")
                    if v is None:
                        continue
                    mese = dt_util.as_local(dt_util.utc_from_timestamp(r["start"])).month - 1
                    per_mese[mese] += v
                    trovato = True
            if not trovato:
                return None
            if calcolo == "mesi":
                return [round(v, 1) for v in per_mese]
            return round(sum(per_mese), 1) if somma else None
        righe = [(r["start"], r) for sid in ids for r in giorni.get(sid, [])]
        if not righe:
            return None
        if calcolo in ("giorni", "fascia_giorni"):
            if mese:
                lunghezza = ((inizio.replace(year=inizio.year + 1, month=1) if mese == 12 else inizio.replace(month=mese + 1)) - inizio).days
            else:
                lunghezza = 366
            return self._serie(righe, somma, calcolo == "fascia_giorni", inizio.date(), lunghezza)
        if calcolo == "somma_max_giornalieri":
            return round(sum(r.get("max") or 0 for _, r in righe))
        if calcolo == "media":
            valori = [r["mean"] for _, r in righe if r.get("mean") is not None]
            return round(sum(valori) / len(valori), 1) if valori else None
        campo = "change" if somma else ("max" if calcolo in ("max", "giorno_max") else "min")
        validi = [(t, r[campo]) for t, r in righe if r.get(campo) is not None]
        if not validi:
            return None
        scelta = (max if calcolo in ("max", "giorno_max") else min)(validi, key=lambda x: x[1])
        if calcolo in ("max", "min"):
            return round(scelta[1], 1)
        giorno = dt_util.as_local(dt_util.utc_from_timestamp(scelta[0]))
        return {"valore": round(scelta[1], 1), "giorno": f"{giorno.month:02d}{giorno.day:02d}"}

    @staticmethod
    def _cicli(ids: list[str], ore: dict, soglia: float) -> int | None:
        """Cicli di un elettrodomestico da un sensore di potenza (W): conta le ore sopra soglia che arrivano
        dopo un'ora sotto soglia (gli inizi dei lavaggi)."""
        cicli, trovato = 0, False
        for sid in ids:
            prima = False
            for r in ore.get(sid, []):
                v = r.get("max") if r.get("max") is not None else r.get("mean")
                if v is None:
                    continue
                trovato = True
                sopra = v >= soglia
                if sopra and not prima:
                    cicli += 1
                prima = sopra
        return cicli if trovato and cicli else None

    @staticmethod
    def _serie(righe, somma: bool, fascia: bool, primo_giorno, n: int):
        """Un valore per giorno del periodo (indice 0 = primo giorno), None dove manca il dato.
        Contatori (energia): somma dei 'change' di tutte le fonti. Misure (temperature): media, o min/media/max."""
        tot, minimi, massimi, conta = [None] * n, [None] * n, [None] * n, [0] * n
        for t, r in righe:
            g = (dt_util.as_local(dt_util.utc_from_timestamp(t)).date() - primo_giorno).days
            if not 0 <= g < n:
                continue
            v = r.get("change") if somma else r.get("mean")
            if v is None:
                continue
            tot[g] = (tot[g] or 0) + v
            conta[g] += 1
            if fascia:
                lo, hi = r.get("min", v), r.get("max", v)
                minimi[g] = lo if minimi[g] is None else min(minimi[g], lo)
                massimi[g] = hi if massimi[g] is None else max(massimi[g], hi)
        if not somma:
            tot = [None if v is None else v / conta[i] for i, v in enumerate(tot)]
        arrotonda = lambda lista: [None if v is None else round(v, 1) for v in lista]  # noqa: E731
        while tot and tot[-1] is None:  # niente coda vuota dopo oggi
            tot.pop()
        if not any(v is not None for v in tot):
            return None
        if fascia:
            return {"media": arrotonda(tot), "min": arrotonda(minimi[:len(tot)]), "max": arrotonda(massimi[:len(tot)])}
        return arrotonda(tot)

    # ---------- contatori ----------
    @staticmethod
    def _ok(valore: str, stato) -> bool:
        return any(fnmatch(valore, s) for s in (stato if isinstance(stato, list) else [stato]))

    def _conta(self, c: dict, eid: str, stato, misura: str, mese: int | None = None) -> float:
        e = c.get("e", {}).get(eid)
        tot = 0.0
        if misura == "conteggio":
            if e and mese:  # in un mese: ingressi negli stati attivi giorno per giorno
                tot = sum(n for g, n in e["g"].items() if int(g[:2]) == mese)
            elif e:
                tot = sum(v for k, v in e["n"].items() if self._ok(k, stato))
            return tot
        if e and mese:
            tot = sum(v[mese - 1] for k, v in e.get("sm", {}).items() if self._ok(k, stato))
        elif e:
            tot = sum(v for k, v in e["s"].items() if self._ok(k, stato))
        st = self.hass.states.get(eid)
        ora = dt_util.now()
        if st is not None and self._ok(st.state, stato) and c is self.contatori.dati and (not mese or mese == ora.month):
            in_corso = self.contatori.secondi_in_corso(eid, st.state)
            if mese:
                in_corso = min(in_corso, (ora - ora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)).total_seconds())
            tot += in_corso
        return tot / 3600

    @staticmethod
    def _giorni(c: dict, eid: str, mese: int | None) -> dict[str, int]:
        g = c.get("e", {}).get(eid, {}).get("g", {})
        return {k: v for k, v in g.items() if not mese or int(k[:2]) == mese}

    @staticmethod
    def _per_mese(c: dict, ids: list[str]) -> list[int]:
        """Attivazioni (ingressi in uno stato attivo: on, open, home...) per mese, dai contatori giornalieri."""
        mesi = [0] * 12
        for e in ids:
            for g, n in c.get("e", {}).get(e, {}).get("g", {}).items():
                mesi[int(g[:2]) - 1] += n
        return mesi

    def _nome(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return st.name if st and st.name else eid

    # ---------- valutazione di una pagina ----------
    async def async_calcola(self, anno: int, pagine: list[dict], mese: int | None = None) -> dict:
        chiave = json.dumps([anno, mese, [p.get("id") for p in pagine], [p.get("dati") for p in pagine]], sort_keys=True, default=str)
        if (c := self._cache.get(chiave)) and time.monotonic() - c[0] < CACHE_SECONDI:
            return c[1]
        risultato = await self._calcola(anno, pagine, mese)
        await self._confronto(anno, mese, pagine, risultato["valori"])
        self._cache[chiave] = (time.monotonic(), risultato)
        return risultato

    async def _confronto(self, anno: int, mese: int | None, pagine: list[dict], valori: dict) -> None:
        """Ricalcola i dati con "confronto": true per il periodo precedente e aggiunge <dato>_prec e <dato>_var (%)."""
        prec = []
        for p in pagine:
            dati = {k: d for k, d in (p.get("dati") or {}).items()
                    if d.get("confronto") and d.get("tipo") not in ("formula", "personalita")}
            if dati:
                prec.append({"id": p["id"], "dati": dati})
        if not prec:
            return
        if not mese:
            a, m = anno - 1, None
        else:
            a, m = (anno, mese - 1) if mese > 1 else (anno - 1, 12)
        # periodo in corso: si confronta lo STESSO tratto (es. 1 gen - 19 nov) del periodo prima, non quello intero
        ora = dt_util.now()
        taglio = None
        if anno == ora.year and (not mese or mese == ora.month):
            if not mese:
                taglio = ora.replace(year=a, day=28) if (ora.month, ora.day) == (2, 29) else ora.replace(year=a)
            else:  # stessi giorni dall'inizio del mese prima
                inizio_ora = ora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                taglio = inizio_ora.replace(year=a, month=m) + (ora - inizio_ora)
        try:
            vecchi = (await self._calcola(a, prec, m, taglio))["valori"]
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Confronto con il periodo precedente non riuscito")
            return
        for pid, dati in vecchi.items():
            for k, v0 in dati.items():
                v1 = valori.get(pid, {}).get(k)
                if isinstance(v0, (int, float)) and isinstance(v1, (int, float)) and v0:
                    valori[pid][f"{k}_prec"] = v0
                    valori[pid][f"{k}_var"] = round((v1 - v0) / abs(v0) * 100)

    async def _calcola(self, anno: int, pagine: list[dict], mese: int | None = None, taglio: datetime | None = None) -> dict:
        tz = dt_util.get_default_time_zone()
        inizio = datetime(anno, mese or 1, 1, tzinfo=tz)
        if not mese or mese == 12:
            fine_periodo = datetime(anno + 1, 1, 1, tzinfo=tz)
        else:
            fine_periodo = datetime(anno, mese + 1, 1, tzinfo=tz)
        fine = min(fine_periodo, dt_util.now(), taglio or fine_periodo)
        c = await self.contatori.async_anno(anno)
        energia = await self._energia()
        fonti: dict[tuple[str, str], list[str]] = {}
        stat_ids: set[str] = set()
        orarie: set[str] = set()
        for p in pagine:
            for k, d in (p.get("dati") or {}).items():
                ids: list[str] = []
                for i in self.risolvi(d.get("fonte")):
                    ids += energia.get(i[8:], []) if i.startswith("energia:") else [i]
                fonti[(p["id"], k)] = ids
                if d.get("tipo") == "statistica":
                    stat_ids.update(ids)
                    if d.get("calcolo") == "cicli":
                        orarie.update(ids)
        try:
            meta, mesi, giorni, ore = await self._statistiche(stat_ids, inizio, fine, orarie)
        except Exception:  # noqa: BLE001 - un errore del recorder non deve rompere tutto il Wrapped
            _LOGGER.exception("Lettura statistiche fallita")
            meta, mesi, giorni, ore = {}, {}, {}, {}
        usa_om: set[str] = set()
        if self.opzioni.get("meteo_storico"):
            await self._aggiungi_openmeteo(pagine, fonti, meta, mesi, giorni, anno, mese, usa_om, fine)

        valori: dict[str, dict] = {}
        regole_personalita: list[tuple[str, str, dict]] = []
        formule: list[tuple[str, str, dict]] = []
        for p in pagine:
            v = valori.setdefault(p["id"], {})
            for k, d in (p.get("dati") or {}).items():
                ids, tipo = fonti[(p["id"], k)], d.get("tipo")
                try:
                    if tipo == "personalita":
                        regole_personalita.append((p["id"], k, d))
                        continue
                    if tipo == "formula":
                        formule.append((p["id"], k, d))
                        continue
                    v[k] = await self._dato(tipo, d, ids, c, (meta, mesi, giorni, ore), anno, mese, inizio)
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Pagina %s, dato %s", p.get("id"), k)
                    v[k] = None
        for pid, k, d in formule:   # in ordine: una formula puo' usare quelle scritte prima
            try:
                valori[pid][k] = _formula(d.get("espressione", ""), valori[pid], valori)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Formula %s.%s non valida: %s", pid, k, err)
                valori[pid][k] = None
        for pid, k, d in regole_personalita:
            valori[pid][k] = self._personalita(d, valori)
        for pid in usa_om:
            valori.setdefault(pid, {})["fonte_meteo"] = ATTRIBUZIONE
        diagnosi = {}
        for p in pagine:
            diagnosi[p["id"]] = {
                "mancano": [k for k, x in valori.get(p["id"], {}).items() if x in (None, [], {}, 0)],
                "fonti": {k: len(fonti.get((p["id"], k), [])) for k in (p.get("dati") or {})},
            }
        return {"anno": anno, "mese": mese, "dal": c.get("dal"), "recuperati": c.get("recuperati"),
                "valori": valori, "diagnosi": diagnosi}

    async def _aggiungi_openmeteo(self, pagine, fonti, meta, mesi, giorni, anno, mese, usa_om: set[str], fine) -> None:
        """Per i dati "auto:temp_esterna / pioggia / vento" aggiunge una pseudo-statistica Open-Meteo che copre
        SOLO i giorni senza dati di Home Assistant (anche le righe mensili, ricavate dai giorni)."""
        serve = [(p["id"], k, PSEUDO_OM[d["fonte"][5:]]) for p in pagine for k, d in (p.get("dati") or {}).items()
                 if d.get("tipo") == "statistica" and isinstance(d.get("fonte"), str) and d["fonte"][5:] in PSEUDO_OM
                 and d["fonte"].startswith("auto:")]
        if not serve:
            return
        om = await self.openmeteo.async_giorni(anno)
        if not om:
            return
        tz = dt_util.get_default_time_zone()
        for pid, k, pseudo in serve:
            veri = [i for i in fonti[(pid, k)] if i in meta]
            coperti = {dt_util.as_local(dt_util.utc_from_timestamp(r["start"])).date() for i in veri for r in giorni.get(i, [])}
            righe = []
            for ts, r in om.get(pseudo, []):
                g = datetime.fromtimestamp(ts, tz).date()
                if g in coperti or (mese and g.month != mese) or ts >= fine.timestamp():
                    continue
                righe.append(r)
            if not righe:
                continue
            nome = f"{pseudo}:{pid}:{k}"  # una pseudo-statistica per dato (i giorni scoperti cambiano da dato a dato)
            meta[nome] = META_OM[pseudo]
            giorni[nome] = righe
            per_mese: dict[int, dict] = {}
            for r in righe:
                m = datetime.fromtimestamp(r["start"], tz).month
                x = per_mese.setdefault(m, {"start": datetime(anno, m, 1, tzinfo=tz).timestamp(), "change": 0.0, "_s": 0.0, "_n": 0})
                x["change"] += r.get("change") or 0
                x["_s"] += r.get("mean") or 0
                x["_n"] += 1
            mesi[nome] = [{"start": x["start"], "change": x["change"], "mean": x["_s"] / x["_n"]} for x in per_mese.values()]
            fonti[(pid, k)] = veri + [nome]
            usa_om.add(pid)

    async def _energia(self) -> dict[str, list[str]]:
        """Statistiche scelte nel pannello Energia: energia:rete, energia:solare, energia:immessa."""
        out: dict[str, list[str]] = {"rete": [], "solare": [], "immessa": [], "gas": [], "acqua": []}
        try:
            from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415
            dati = (await async_get_manager(self.hass)).data or {}
        except Exception:  # noqa: BLE001 - energia non configurata
            return out
        for s in dati.get("energy_sources", []):
            tipo = s.get("type")
            if tipo == "grid":
                out["rete"] += [f["stat_energy_from"] for f in s.get("flow_from", []) if f.get("stat_energy_from")]
                out["immessa"] += [f["stat_energy_to"] for f in s.get("flow_to", []) if f.get("stat_energy_to")]
                if s.get("stat_energy_from"):
                    out["rete"].append(s["stat_energy_from"])
                if s.get("stat_energy_to"):
                    out["immessa"].append(s["stat_energy_to"])
            elif tipo == "solar" and s.get("stat_energy_from"):
                out["solare"].append(s["stat_energy_from"])
            elif tipo == "gas" and s.get("stat_energy_from"):
                out["gas"].append(s["stat_energy_from"])
            elif tipo == "water" and s.get("stat_energy_from"):
                out["acqua"].append(s["stat_energy_from"])
        return out

    async def _dato(self, tipo, d, ids, c, stat, anno, mese, inizio) -> Any:
        stato = d.get("stato", "on")
        if tipo == "statistica":
            return self._statistica(d, ids, *stat, inizio, mese)
        if tipo in ("conteggio", "ore"):
            if not ids:
                return None
            tot = sum(self._conta(c, e, stato, tipo, mese) for e in ids)
            return round(tot, 1) if tipo == "ore" else int(tot)
        if tipo == "giorno_strano":
            return self._giorno_strano(c, mese)
        if tipo == "azioni_persone":
            return self._azioni_persone(c, d.get("domini") or ["light"])
        if tipo == "rientri":
            return self._rientri(c)
        if tipo == "giorno_record":
            giorni_n: dict[str, int] = {}
            for e in ids:
                for g, n in self._giorni(c, e, mese).items():
                    giorni_n[g] = giorni_n.get(g, 0) + n
            if not giorni_n:
                return None
            g = max(giorni_n, key=giorni_n.get)
            return {"giorno": g, "valore": giorni_n[g]}
        if tipo == "classifica":
            misura, n = d.get("misura", "conteggio"), int(d.get("n", 5))
            righe = [(e, self._conta(c, e, stato, misura, mese)) for e in ids]
            righe = sorted((r for r in righe if r[1] > 0), key=lambda r: -r[1])[:n]
            areg = ar.async_get(self.hass)
            out = []
            for e, val in righe:
                area = self._area(er.async_get(self.hass).async_get(e))
                voce_area = areg.async_get_area(area) if area else None
                riga = {"nome": self._nome(e), "valore": round(val, 1) if misura == "ore" else int(val),
                        "area": voce_area.name if voce_area else None}
                per_mese = self._per_mese(c, [e])
                if any(per_mese) and not mese:
                    riga["mese"] = per_mese.index(max(per_mese))  # 0 = gennaio
                out.append(riga)
            return out or None
        if tipo == "mesi_conteggio":
            per_mese = self._per_mese(c, ids)
            return per_mese if any(per_mese) and not mese else None
        if tipo == "automazioni":
            return self._automazioni(c, int(d.get("n", 5)), d.get("notte", [23, 5]), mese)
        if tipo == "eventi":
            v = c.get("v", {}).get(d.get("evento", ""))
            if not v or not v.get("n"):
                return None
            gg = {k: n for k, n in v.get("g", {}).items() if not mese or int(k[:2]) == mese}
            totale = sum(gg.values()) if mese else v["n"]
            if not totale:
                return None
            g = max(gg, key=gg.get) if gg else None
            out = {"totale": totale, "giorno": g, "giorno_valore": gg.get(g) if g else None}
            for campo, conteggi in v.get("top", {}).items():
                if conteggi and not mese:
                    out[f"top_{campo}"] = max(conteggi, key=conteggi.get)
            return out
        if tipo == "persone":
            tz = dt_util.get_default_time_zone()
            if not mese or mese == 12:
                fine_p = datetime(anno + 1, 1, 1, tzinfo=tz)
            else:
                fine_p = datetime(anno, mese + 1, 1, tzinfo=tz)
            dal = dt_util.parse_datetime(c["dal"]) if c.get("dal") else dt_util.now()
            ore_anno = max(1.0, (min(dt_util.now(), fine_p) - max(dal, inizio)).total_seconds() / 3600)
            out = []
            for e in self.risolvi(d.get("fonte") or {"dominio": "person"}):
                casa = self._conta(c, e, "home", "ore", mese)
                fuori = self._conta(c, e, "*", "ore", mese) - casa
                out.append({"nome": self._nome(e), "pct_casa": round(min(100, casa / ore_anno * 100)),
                            "ore_fuori": round(max(0, fuori))})
            out.sort(key=lambda r: -r["pct_casa"])
            return out or None
        if tipo == "pianta":
            return await self._pianta(c, d)
        if tipo == "stato":
            if not ids:
                return None
            st = self.hass.states.get(ids[0])
            if st is None:
                return None
            return st.attributes.get(d["attributo"]) if d.get("attributo") else st.state
        _LOGGER.warning("Tipo di dato sconosciuto: %s", tipo)
        return None

    def _tecniche(self, a: dict) -> set[str]:
        """Automazioni "di servizio": in media piu' di 100 esecuzioni al giorno (keepalive, registra movimento,
        foto ogni minuto...). Non sono "vita di casa": fuori da totale e classifica se l'opzione e' accesa (predefinito)."""
        if not self.opzioni.get("escludi_tecniche", True):
            return set()
        return {eid for eid, x in a.items() if x.get("g") and x["n"] / max(1, len(x["g"])) > 100}

    def _automazioni(self, c: dict, n: int, notte: list[int], mese: int | None = None) -> dict | None:
        a = c.get("a", {})
        fuori = set(self.opzioni.get("automazioni_escluse", [])) | self._tecniche(a)
        escluse = len([eid for eid in fuori if eid in a])
        a = {eid: x for eid, x in a.items() if eid not in fuori}
        if mese:  # nel mese: esecuzioni dai contatori giornalieri, niente percentuale notturna (e' solo annuale)
            a = {k: {"n": sum(v for g, v in x.get("g", {}).items() if int(g[:2]) == mese), "h": [0] * 24} for k, x in a.items()}
            a = {k: x for k, x in a.items() if x["n"]}
        if not a:
            return None
        totale = sum(x["n"] for x in a.values())
        da, fino = notte
        ore_notte = set(range(da, 24)) | set(range(0, fino)) if da > fino else set(range(da, fino))
        di_notte = sum(sum(x["h"][h] for h in ore_notte) for x in a.values())
        top = []
        for eid, x in sorted(a.items(), key=lambda kv: -kv[1]["n"])[:n]:
            top.append({"nome": self._nome(eid), "valore": x["n"], "descrizione": self._descrizione(eid)})
        notte_pct = (round(di_notte / totale * 100) if totale else 0) if not mese else None
        return {"totale": totale, "quante": len(self.hass.states.async_entity_ids("automation")),
                "notte_pct": notte_pct, "top": top, "escluse": escluse or None}

    def _giorno_strano(self, c: dict, mese: int | None) -> dict | None:
        """Il giorno con l'attivita' piu' lontana dalla media (somma degli ingressi negli stati attivi di tutte
        le entita'), e le 3 entita' che quel giorno hanno fatto piu' del solito."""
        per_giorno: dict[str, int] = {}
        for e in c.get("e", {}).values():
            for g, n in e.get("g", {}).items():
                if not mese or int(g[:2]) == mese:
                    per_giorno[g] = per_giorno.get(g, 0) + n
        if len(per_giorno) < 7:
            return None
        media = sum(per_giorno.values()) / len(per_giorno)
        g = max(per_giorno, key=per_giorno.get)
        if per_giorno[g] < media * 1.5:
            return None
        colpevoli = []
        for eid, e in c.get("e", {}).items():
            gg = e.get("g", {})
            if g in gg and len(gg) > 1:
                solito = (sum(gg.values()) - gg[g]) / (len(gg) - 1)
                if gg[g] > solito:
                    colpevoli.append((gg[g] - solito, eid, gg[g]))
        colpevoli.sort(reverse=True)
        return {"giorno": g, "valore": per_giorno[g], "media": round(media), "volte": round(per_giorno[g] / media, 1),
                "colpevoli": [{"nome": self._nome(eid), "valore": n} for _, eid, n in colpevoli[:3]]}

    def _utenti_persone(self) -> dict[str, str]:
        """user_id -> nome della persona (attributo user_id delle entita' person)."""
        return {st.attributes["user_id"]: st.name for st in self.hass.states.async_all("person") if st.attributes.get("user_id")}

    def _azioni_persone(self, c: dict, domini: list[str]) -> list | None:
        nomi = self._utenti_persone()
        righe = []
        for uid, conteggi in c.get("u", {}).items():
            n = sum(conteggi.get(dom, 0) for dom in domini)
            if n and uid in nomi:
                righe.append({"nome": nomi[uid], "valore": n})
        righe.sort(key=lambda r: -r["valore"])
        return righe or None

    def _rientri(self, c: dict) -> list | None:
        righe = []
        for eid, e in c.get("e", {}).items():
            if eid.startswith("person.") and (t := e.get("tardi")):
                m = t["m"] % 1440
                righe.append({"nome": self._nome(eid), "ora": f"{m // 60:02d}:{m % 60:02d}", "giorno": t["g"], "m": t["m"]})
        righe.sort(key=lambda r: -r["m"])
        return righe or None

    def _descrizione(self, eid: str) -> str | None:
        """La descrizione scritta dall'utente nell'automazione (campo "description")."""
        try:
            from homeassistant.components.automation import DATA_COMPONENT  # noqa: PLC0415
            ent = self.hass.data[DATA_COMPONENT].get_entity(eid)
            return ((getattr(ent, "raw_config", None) or {}).get("description") or "").strip()[:160] or None
        except Exception:  # noqa: BLE001 - API interna: se cambia, semplicemente niente descrizione
            return None

    async def _pianta(self, c: dict, d: dict) -> dict | None:
        """Ore di luce per area + la forma delle stanze (NeonPlan 3D) se disponibile."""
        reg, areg = er.async_get(self.hass), ar.async_get(self.hass)
        ore: dict[str, float] = {}
        for e in self.risolvi(d.get("fonte") or {"dominio": "light"}):
            if area := self._area(reg.async_get(e)):
                ore[area] = ore.get(area, 0) + self._conta(c, e, "on", "ore")
        if not ore:
            return None
        aree = [{"id": a.id, "nome": a.name, "ore": round(ore.get(a.id, 0))} for a in areg.async_list_areas()]
        stanze = await self.hass.async_add_executor_job(self._leggi_neonplan)
        return {"aree": aree, "stanze": stanze}

    def _leggi_neonplan(self) -> list | None:
        percorso = self.hass.config.path(".storage", "neonplan3d.building")
        try:
            with open(percorso, encoding="utf-8") as f:
                edificio = json.load(f)["data"]["building"]
        except (OSError, ValueError, KeyError):
            return None
        out = []
        for piano in edificio.get("floors", []):
            for stanza in piano.get("rooms", []):
                if stanza.get("hidden") or not stanza.get("points"):
                    continue
                out.append({"area": stanza.get("area_id"), "z": piano.get("elevation", 0),
                            "punti": [[round(x, 2), round(y, 2)] for x, y in stanza["points"]]})
        return out or None

    @staticmethod
    def _cerca(valori: dict, percorso: str) -> Any:
        v: Any = valori
        for parte in percorso.split("."):
            if isinstance(v, dict):
                v = v.get(parte)
            elif isinstance(v, list) and parte.isdigit() and int(parte) < len(v):
                v = v[int(parte)]
            else:
                return None
        return v

    def _personalita(self, d: dict, valori: dict) -> dict | None:
        """regole: [{"id": "nottambulo", "valore": "automazioni.auto.notte_pct", "soglia": 30}, ...]
        punteggio = valore / soglia; vince il piu' alto >= 1. I "tratti" sono le altre regole superate."""
        punti = []
        for r in d.get("regole", []):
            v = self._cerca(valori, r.get("valore", ""))
            if isinstance(v, (int, float)) and r.get("soglia"):
                punti.append((v / r["soglia"], r["id"]))
        punti.sort(reverse=True)
        superate = [i for p, i in punti if p >= 1]
        if not superate:
            return {"id": d.get("predefinita", "equilibrato"), "tratti": []}
        return {"id": superate[0], "tratti": superate[1:4]}


_OPERATORI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _formula(espressione: str, locali: dict, globali: dict) -> float | None:
    """Valuta un conto semplice SENZA eval: solo numeri, nomi di valori (anche pagina.valore), + - * / e parentesi.
    Se manca un valore o si divide per zero il risultato e' None (la pagina o il blocco allora non si mostrano)."""

    def nome(n: ast.AST) -> str:
        if isinstance(n, ast.Name):
            return n.id
        if isinstance(n, ast.Attribute):
            return f"{nome(n.value)}.{n.attr}"
        raise ValueError("espressione non ammessa")

    def valuta(n: ast.AST):
        if isinstance(n, ast.Expression):
            return valuta(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            v = valuta(n.operand)
            return None if v is None else -v
        if isinstance(n, ast.BinOp) and type(n.op) in _OPERATORI:
            a, b = valuta(n.left), valuta(n.right)
            if a is None or b is None or (isinstance(n.op, ast.Div) and b == 0):
                return None
            return _OPERATORI[type(n.op)](a, b)
        if isinstance(n, (ast.Name, ast.Attribute)):
            percorso = nome(n)
            v = Raccolta._cerca(locali, percorso)
            if v is None:
                v = Raccolta._cerca(globali, percorso)
            return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        raise ValueError("espressione non ammessa")

    if len(espressione) > 300:
        raise ValueError("espressione troppo lunga")
    v = valuta(ast.parse(espressione, mode="eval"))
    return None if v is None else round(v, 1)

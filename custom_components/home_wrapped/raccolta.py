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
  formula        conto tra altri valori, es. "(prodotti - immessa) / prodotti * 100" (solo numeri, + - * / e parentesi)
  personalita    sceglie una "personalita'" dalle regole, guardando i valori delle altre pagine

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
from .contatori import STATI_ATTIVI, Contatori

_LOGGER = logging.getLogger(__name__)


class Raccolta:
    def __init__(self, hass: HomeAssistant, contatori: Contatori) -> None:
        self.hass = hass
        self.contatori = contatori
        self.opzioni: dict = {}
        self._cache: dict[str, tuple[float, dict]] = {}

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
    async def _statistiche(self, ids: set[str], inizio: datetime, fine: datetime) -> tuple[dict, dict, dict]:
        if not ids:
            return {}, {}, {}

        def leggi():
            meta = get_metadata(self.hass, statistic_ids=ids)
            tipi = {"change", "max", "min", "mean"}
            mesi = statistics_during_period(self.hass, inizio, fine, ids, "month", None, tipi)
            giorni = statistics_during_period(self.hass, inizio, fine, ids, "day", None, tipi)
            return meta, mesi, giorni

        return await get_instance(self.hass).async_add_executor_job(leggi)

    @staticmethod
    def _ha_somma(meta: dict, sid: str) -> bool:
        m = meta.get(sid)
        return bool(m and m[1].get("has_sum"))

    def _statistica(self, d: dict, ids: list[str], meta, mesi, giorni) -> Any:
        calcolo = d.get("calcolo", "totale")
        ids = [i for i in ids if i in meta]
        if not ids:
            return None
        somma = all(self._ha_somma(meta, i) for i in ids)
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
            return self._serie(righe, somma, calcolo == "fascia_giorni", len(ids))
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
    def _serie(righe, somma: bool, fascia: bool, quanti: int):
        """Un valore per giorno dell'anno (indice 0 = 1 gennaio), None dove manca il dato.
        Contatori (energia): somma dei 'change' di tutte le fonti. Misure (temperature): media, o min/media/max."""
        n = 366
        tot, minimi, massimi, conta = [None] * n, [None] * n, [None] * n, [0] * n
        for t, r in righe:
            g = dt_util.as_local(dt_util.utc_from_timestamp(t)).timetuple().tm_yday - 1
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
    def _conta(self, c: dict, eid: str, stato: str, misura: str) -> float:
        e = c.get("e", {}).get(eid)
        tot = 0.0
        if misura == "conteggio":
            if e:
                tot = sum(v for k, v in e["n"].items() if fnmatch(k, stato))
            return tot
        if e:
            tot = sum(v for k, v in e["s"].items() if fnmatch(k, stato))
        st = self.hass.states.get(eid)
        if st is not None and fnmatch(st.state, stato) and c is self.contatori.dati:
            tot += self.contatori.secondi_in_corso(eid, st.state)
        return tot / 3600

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
    async def async_calcola(self, anno: int, pagine: list[dict]) -> dict:
        chiave = json.dumps([anno, [p.get("id") for p in pagine], [p.get("dati") for p in pagine]], sort_keys=True, default=str)
        if (c := self._cache.get(chiave)) and time.monotonic() - c[0] < CACHE_SECONDI:
            return c[1]
        risultato = await self._calcola(anno, pagine)
        self._cache[chiave] = (time.monotonic(), risultato)
        return risultato

    async def _calcola(self, anno: int, pagine: list[dict]) -> dict:
        tz = dt_util.get_default_time_zone()
        inizio = datetime(anno, 1, 1, tzinfo=tz)
        fine = min(datetime(anno + 1, 1, 1, tzinfo=tz), dt_util.now())
        c = await self.contatori.async_anno(anno)
        energia = await self._energia()
        fonti: dict[tuple[str, str], list[str]] = {}
        stat_ids: set[str] = set()
        for p in pagine:
            for k, d in (p.get("dati") or {}).items():
                ids: list[str] = []
                for i in self.risolvi(d.get("fonte")):
                    ids += energia.get(i[8:], []) if i.startswith("energia:") else [i]
                fonti[(p["id"], k)] = ids
                if d.get("tipo") == "statistica":
                    stat_ids.update(ids)
        try:
            meta, mesi, giorni = await self._statistiche(stat_ids, inizio, fine)
        except Exception:  # noqa: BLE001 - un errore del recorder non deve rompere tutto il Wrapped
            _LOGGER.exception("Lettura statistiche fallita")
            meta, mesi, giorni = {}, {}, {}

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
                    v[k] = await self._dato(tipo, d, ids, c, meta, mesi, giorni, anno)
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
        return {"anno": anno, "dal": c.get("dal"), "valori": valori}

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

    async def _dato(self, tipo, d, ids, c, meta, mesi, giorni, anno) -> Any:
        stato = d.get("stato", "on")
        if tipo == "statistica":
            return self._statistica(d, ids, meta, mesi, giorni)
        if tipo in ("conteggio", "ore"):
            if not ids:
                return None
            tot = sum(self._conta(c, e, stato, tipo) for e in ids)
            return round(tot, 1) if tipo == "ore" else int(tot)
        if tipo == "giorno_record":
            giorni_n: dict[str, int] = {}
            for e in ids:
                for g, n in c.get("e", {}).get(e, {}).get("g", {}).items():
                    giorni_n[g] = giorni_n.get(g, 0) + n
            if not giorni_n:
                return None
            g = max(giorni_n, key=giorni_n.get)
            return {"giorno": g, "valore": giorni_n[g]}
        if tipo == "classifica":
            misura, n = d.get("misura", "conteggio"), int(d.get("n", 5))
            righe = [(e, self._conta(c, e, stato, misura)) for e in ids]
            righe = sorted((r for r in righe if r[1] > 0), key=lambda r: -r[1])[:n]
            areg = ar.async_get(self.hass)
            out = []
            for e, val in righe:
                area = self._area(er.async_get(self.hass).async_get(e))
                voce_area = areg.async_get_area(area) if area else None
                riga = {"nome": self._nome(e), "valore": round(val, 1) if misura == "ore" else int(val),
                        "area": voce_area.name if voce_area else None}
                per_mese = self._per_mese(c, [e])
                if any(per_mese):
                    riga["mese"] = per_mese.index(max(per_mese))  # 0 = gennaio
                out.append(riga)
            return out or None
        if tipo == "mesi_conteggio":
            per_mese = self._per_mese(c, ids)
            return per_mese if any(per_mese) else None
        if tipo == "automazioni":
            return self._automazioni(c, int(d.get("n", 5)), d.get("notte", [23, 5]))
        if tipo == "eventi":
            v = c.get("v", {}).get(d.get("evento", ""))
            if not v or not v.get("n"):
                return None
            g = max(v["g"], key=v["g"].get) if v.get("g") else None
            out = {"totale": v["n"], "giorno": g, "giorno_valore": v["g"].get(g) if g else None}
            for campo, conteggi in v.get("top", {}).items():
                if conteggi:
                    out[f"top_{campo}"] = max(conteggi, key=conteggi.get)
            return out
        if tipo == "persone":
            ore_anno = max(1.0, (min(dt_util.now(), datetime(anno + 1, 1, 1, tzinfo=dt_util.get_default_time_zone()))
                                 - max(dt_util.parse_datetime(c["dal"]) if c.get("dal") else dt_util.now(),
                                       datetime(anno, 1, 1, tzinfo=dt_util.get_default_time_zone()))).total_seconds() / 3600)
            out = []
            for e in self.risolvi(d.get("fonte") or {"dominio": "person"}):
                casa = self._conta(c, e, "home", "ore")
                fuori = self._conta(c, e, "*", "ore") - casa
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

    def _automazioni(self, c: dict, n: int, notte: list[int]) -> dict | None:
        a = c.get("a", {})
        if not a:
            return None
        totale = sum(x["n"] for x in a.values())
        da, fino = notte
        ore_notte = set(range(da, 24)) | set(range(0, fino)) if da > fino else set(range(da, fino))
        di_notte = sum(sum(x["h"][h] for h in ore_notte) for x in a.values())
        top = []
        for eid, x in sorted(a.items(), key=lambda kv: -kv[1]["n"])[:n]:
            top.append({"nome": self._nome(eid), "valore": x["n"], "descrizione": self._descrizione(eid)})
        return {"totale": totale, "quante": len(self.hass.states.async_entity_ids("automation")),
                "notte_pct": round(di_notte / totale * 100) if totale else 0, "top": top}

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

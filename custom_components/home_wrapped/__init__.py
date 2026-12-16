"""Home Wrapped: il riassunto dell'anno della casa, a storie animate.

L'integrazione:
- conta in diretta cambi di stato, automazioni ed eventi dell'anno (contatori.py), perche' il recorder li cancella dopo pochi giorni;
- legge le statistiche a lungo termine (energia, temperature, pioggia...) quando qualcuno apre il Wrapped (raccolta.py);
- serve lo script della card su /home_wrapped/ e lo carica in ogni pagina (niente risorsa Lovelace da aggiungere a mano).
  Lo script e' pubblico ma NON contiene dati: i numeri arrivano solo dal comando websocket home_wrapped/dati,
  che richiede un utente autenticato;
- registra il pannello /home-wrapped (schermo intero, anche per TV: ?ciclo=1) e la notifica annuale (notifica.py);
- carica le pagine: quelle incluse (pagine.json, generato da build.py) + quelle dell'utente in
  <config>/home_wrapped/pagine/*.json + quelle scritte nello YAML della card.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.frontend import async_remove_panel
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import CARTELLA_UTENTE, DOMAIN, PANNELLO, URL_BASE
from .lingue import scegli, testo
from .ai import Frasi
from .contatori import Contatori
from .notifica import Notifica, async_invia
from .raccolta import Raccolta

_LOGGER = logging.getLogger(__name__)
CARTELLA = Path(__file__).parent
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
MAX_PAGINE_EXTRA = 30


def _leggi_json(percorso: Path) -> Any:
    return json.loads(percorso.read_text(encoding="utf-8"))


def _leggi_pagine_utente(cartella: Path) -> list[dict]:
    """Pagine personalizzate: un file .json per pagina (o una lista di pagine) in <config>/home_wrapped/pagine/."""
    if not cartella.is_dir():
        return []
    out = []
    for f in sorted(cartella.glob("*.json")):
        try:
            dati = _leggi_json(f)
        except (OSError, ValueError) as err:
            _LOGGER.warning("Pagina personalizzata %s non valida: %s", f.name, err)
            continue
        for p in dati if isinstance(dati, list) else [dati]:
            if isinstance(p, dict) and p.get("id"):
                p.setdefault("ordine", 500)
                p["origine"] = "utente"
                out.append(p)
    return out


def _senza_descrizioni(valori: dict) -> dict:
    """Copia dei valori senza le descrizioni delle automazioni (la config delle automazioni e' roba da admin)."""
    out = {}
    for pid, v in valori.items():
        if isinstance(v, dict) and any(isinstance(x, dict) and "top" in x for x in v.values()):
            v = {k: ({**x, "top": [{**t, "descrizione": None} for t in x["top"]]} if isinstance(x, dict) and isinstance(x.get("top"), list) else x)
                 for k, x in v.items()}
        out[pid] = v
    return out


def _eventi_delle_pagine(pagine: list[dict]) -> tuple[set[str], dict[str, set[str]]]:
    eventi, campi = set(), {}
    for p in pagine:
        for d in (p.get("dati") or {}).values():
            if d.get("tipo") == "eventi" and d.get("evento"):
                eventi.add(d["evento"])
                for campo in d.get("top", []):
                    campi.setdefault(d["evento"], set()).add(campo)
    return eventi, campi


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    dati = hass.data.setdefault(DOMAIN, {})
    if not dati.get("registrato"):  # percorsi, script e comandi si registrano una sola volta per avvio
        manifest = await hass.async_add_executor_job(_leggi_json, CARTELLA / "manifest.json")
        await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, str(CARTELLA / "www"), False)])
        dati["js"] = f"{URL_BASE}/home-wrapped.js?v={manifest['version']}"
        add_extra_js_url(hass, dati["js"])
        websocket_api.async_register_command(hass, ws_dati)
        hass.services.async_register(DOMAIN, "ricalcola", _ricalcola)
        hass.services.async_register(DOMAIN, "invia_notifica", _invia_notifica)
        dati["registrato"] = True

    incluse = await hass.async_add_executor_job(_leggi_json, CARTELLA / "pagine.json")
    dati["lingue"] = await hass.async_add_executor_job(_leggi_json, CARTELLA / "lingue.json")
    utente = await hass.async_add_executor_job(_leggi_pagine_utente, Path(hass.config.path(CARTELLA_UTENTE, "pagine")))
    contatori = Contatori(hass)
    eventi, campi = _eventi_delle_pagine(incluse + utente)
    await contatori.async_avvia(eventi, campi)
    raccolta = Raccolta(hass, contatori)
    raccolta.opzioni = dict(entry.options)
    notifica = Notifica(hass, dict(entry.options))
    await notifica.async_avvia()
    frasi = Frasi(hass)
    frasi.opzioni = dict(entry.options)
    dati.update(contatori=contatori, raccolta=raccolta, notifica=notifica, frasi=frasi, incluse=incluse,
                opzioni=dict(entry.options))
    await _pannello(hass, entry.options)
    entry.async_on_unload(entry.add_update_listener(_opzioni_cambiate))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    dati = hass.data[DOMAIN]
    if c := dati.pop("contatori", None):
        await c.async_ferma()
    dati.pop("raccolta", None)
    dati.pop("frasi", None)
    if n := dati.pop("notifica", None):
        n.ferma()
    async_remove_panel(hass, PANNELLO)
    return True


async def _pannello(hass: HomeAssistant, opzioni) -> None:
    """Pagina a schermo intero. Visibile a tutti gli utenti (anche non admin); in barra laterale solo se scelto."""
    async_remove_panel(hass, PANNELLO, warn_if_unknown=False)
    barra = opzioni.get("barra_laterale", True)
    await panel_custom.async_register_panel(
        hass, frontend_url_path=PANNELLO, webcomponent_name="home-wrapped-panel",
        sidebar_title=testo(hass, scegli(hass, opzioni), "barra") if barra else None,
        sidebar_icon="mdi:gift-outline" if barra else None,
        module_url=hass.data[DOMAIN]["js"], embed_iframe=False, require_admin=False,
        config={"lingua": opzioni.get("lingua") or "auto"},  # la leggono card e pannello (hass.panels)
    )


async def _opzioni_cambiate(hass: HomeAssistant, entry: ConfigEntry) -> None:
    dati = hass.data[DOMAIN]
    dati["opzioni"] = dict(entry.options)
    if r := dati.get("raccolta"):
        r.opzioni = dict(entry.options)
        r.svuota_cache()
    if n := dati.get("notifica"):
        n.opzioni = dict(entry.options)
        n.programma()
    if f := dati.get("frasi"):
        f.opzioni = dict(entry.options)
    await _pannello(hass, entry.options)


async def _ricalcola(call: ServiceCall) -> None:
    """Svuota la cache: alla prossima apertura i numeri si ricalcolano subito."""
    if r := call.hass.data.get(DOMAIN, {}).get("raccolta"):
        r.svuota_cache()


async def _invia_notifica(call: ServiceCall) -> None:
    """Manda subito la notifica (prova). Non conta come quella annuale."""
    dati = call.hass.data.get(DOMAIN, {})
    oggi = dt_util.now()
    await async_invia(call.hass, dati.get("opzioni", {}), oggi.year - 1 if oggi.month == 1 else oggi.year)


@websocket_api.websocket_command({
    vol.Required("type"): "home_wrapped/dati",
    vol.Optional("anno"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)),
    vol.Optional("mese"): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
    vol.Optional("lingua", default="en"): vol.All(str, vol.Length(max=10)),
    vol.Optional("pagine_extra", default=[]): vol.All(cv.ensure_list, [dict], vol.Length(max=MAX_PAGINE_EXTRA)),
})
@websocket_api.async_response
async def ws_dati(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Pagine + numeri dell'anno. Il websocket accetta solo utenti autenticati (anche non admin, es. un tablet)."""
    dati = hass.data.get(DOMAIN, {})
    raccolta: Raccolta | None = dati.get("raccolta")
    if raccolta is None:
        connection.send_error(msg["id"], "not_loaded", "Home Wrapped is not set up")
        return
    utente = await hass.async_add_executor_job(_leggi_pagine_utente, Path(hass.config.path(CARTELLA_UTENTE, "pagine")))
    admin = connection.user.is_admin
    # pagine_extra (dalla card): solo per gli admin, e mai dati "eventi" (ascoltatori sul bus): quelli solo dalle
    # pagine incluse e dai file messi dall'admin in /config/home_wrapped/pagine/
    extra = [dict(p, origine="card", ordine=p.get("ordine", 600),
                  dati={k: d for k, d in (p.get("dati") or {}).items() if not (isinstance(d, dict) and d.get("tipo") == "eventi")})
             for p in (msg["pagine_extra"] if admin else []) if p.get("id")]
    opzioni = dati.get("opzioni", {})
    spente = set(opzioni.get("pagine_spente", []))
    per_id: dict[str, dict] = {}
    for p in dati["incluse"] + utente + extra:   # stesso id = la pagina dopo sostituisce quella prima
        per_id[p["id"]] = p
    privacy = not opzioni.get("classifiche_persone", True)  # pagine con "privacy": true (chi fa cosa in famiglia)
    pagine = sorted((p for p in per_id.values() if p["id"] not in spente and not (privacy and p.get("privacy"))),
                    key=lambda p: p.get("ordine", 500))
    mese = msg.get("mese")
    if mese:  # nel riepilogo mensile restano fuori le pagine solo annuali
        pagine = [p for p in pagine if not p.get("solo_anno")]
    eventi, campi = _eventi_delle_pagine(pagine)
    dati["contatori"].aggiungi_eventi(eventi, campi)
    ora = dt_util.now()
    anno = msg.get("anno") or ora.year
    risultato = await raccolta.async_calcola(anno, pagine, mese)
    lang = scegli(hass, opzioni, msg["lingua"])
    attuale = anno == ora.year and (not mese or mese == ora.month)
    mostrate = [pid for pid, d in risultato["diagnosi"].items()
                if len(d["mancano"]) < len(d["fonti"]) or not d["fonti"]]
    if not (admin or opzioni.get("descrizioni_per_tutti")):
        risultato = {**risultato, "valori": _senza_descrizioni(risultato["valori"])}
    frasi = await dati["frasi"].async_frasi(f"{anno}-{mese or 0}", attuale, lang, risultato["valori"], mostrate)
    connection.send_result(msg["id"], {
        "pagine": pagine, **risultato, "frasi": frasi or {},
        "frasi_attese": bool(opzioni.get("ai_attiva")) and not frasi,
        "musica": opzioni.get("musica", "sintetizzata"),
    })


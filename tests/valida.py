"""Controlla le pagine (incluse e personalizzate). Usato da build.py, dai test e utile a chi scrive pagine nuove:

    python tests/valida.py                      -> controlla pagine/
    python tests/valida.py mia_pagina.json ...  -> controlla dei file a parte
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
TIPI_DATO = {"statistica", "conteggio", "ore", "giorno_record", "classifica", "automazioni", "eventi", "persone",
             "pianta", "stato", "formula", "personalita", "mesi_conteggio", "giorno_strano", "azioni_persone", "rientri"}
CALCOLI = {"totale", "mesi", "max", "min", "media", "giorno_max", "giorno_min", "somma_max_giornalieri", "giorni", "fascia_giorni", "cicli"}
MOVIMENTI = {"rise", "fall", "glow"}
COLORE = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def blocchi_js() -> set[str]:
    """Tipi di blocco che il motore JS sa disegnare (letti da src/core.js, cosi' le due liste non divergono)."""
    js = (RADICE / "src" / "core.js").read_text(encoding="utf-8")
    corpo = js.split("const BLOCCHI = {", 1)[1].split("\n  };", 1)[0]
    return set(re.findall(r"^    (\w+): ", corpo, re.M))


def icone_js() -> set[str]:
    js = (RADICE / "src" / "core.js").read_text(encoding="utf-8")
    corpo = js.split("const IC = {", 1)[1].split("\n  };", 1)[0]
    return set(re.findall(r"^    (\w+): ", corpo, re.M))


def _testo_ok(v) -> bool:
    return isinstance(v, str) or (isinstance(v, dict) and v and all(isinstance(x, str) for x in v.values()))


def controlla(p: dict, blocchi: set[str], icone: set[str]) -> list[str]:
    err = []
    pid = p.get("id")
    if not isinstance(pid, str) or not re.fullmatch(r"[a-z0-9_]+", pid or ""):
        err.append(f"id mancante o non valido (solo a-z 0-9 _): {pid!r}")
    pal = p.get("palette")
    if pal is not None and (len(pal) != 5 or not all(isinstance(c, str) and COLORE.match(c) for c in pal)):
        err.append("palette: servono 5 colori #esadecimali")
    for i in p.get("icone", []):
        if i not in icone and i not in MOVIMENTI:
            err.append(f"icona sconosciuta: {i}")
    for k, d in (p.get("dati") or {}).items():
        tipo = d.get("tipo")
        if tipo not in TIPI_DATO:
            err.append(f"dato {k}: tipo sconosciuto {tipo!r}")
        if tipo == "statistica" and d.get("calcolo", "totale") not in CALCOLI:
            err.append(f"dato {k}: calcolo sconosciuto {d.get('calcolo')!r}")
        if tipo == "eventi" and not d.get("evento"):
            err.append(f"dato {k}: manca 'evento'")
        if tipo == "formula" and not d.get("espressione"):
            err.append(f"dato {k}: manca 'espressione'")
    if not p.get("blocchi"):
        err.append("nessun blocco")
    for i, b in enumerate(p.get("blocchi", [])):
        if b.get("tipo") not in blocchi:
            err.append(f"blocco {i}: tipo sconosciuto {b.get('tipo')!r} (validi: {', '.join(sorted(blocchi))})")
        for campo in ("testo", "unita", "etichetta"):
            if campo in b and not _testo_ok(b[campo]):
                err.append(f"blocco {i}: '{campo}' deve essere testo o {{\"it\": ..., \"en\": ...}}")
    return [f"{pid}: {e}" for e in err]


def leggi_pagine(cartella: Path) -> list[dict]:
    pagine = []
    for f in sorted(cartella.glob("*/pagina.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("id") != f.parent.name:
            raise SystemExit(f"{f}: l'id deve essere uguale al nome della cartella ({f.parent.name})")
        pagine.append(p)
    return sorted(pagine, key=lambda p: p.get("ordine", 500))


# ---------- lingue (lingue/*.json) ----------
def leggi_lingue(cartella: Path) -> dict[str, dict]:
    """it e en per prime, poi le altre in ordine alfabetico."""
    nomi = sorted((f.stem for f in cartella.glob("*.json")), key=lambda n: (n not in ("it", "en"), n))
    return {n: json.loads((cartella / f"{n}.json").read_text(encoding="utf-8")) for n in nomi}


def traduci(o, lingue: dict[str, dict]):
    """Copia della pagina: a ogni testo {it, en} aggiunge le altre lingue (cercate per testo inglese)."""
    if isinstance(o, list):
        return [traduci(x, lingue) for x in o]
    if not isinstance(o, dict):
        return o
    if isinstance(o.get("en"), str) and "it" in o:
        altre = {k: t for k, v in lingue.items() if k not in o and (t := v.get("pagine", {}).get(o["en"]))}
        return {**o, **altre}
    return {k: traduci(v, lingue) for k, v in o.items()}


def _testi_inglesi(o) -> set[str]:
    if isinstance(o, list):
        return set().union(*map(_testi_inglesi, o))
    if not isinstance(o, dict):
        return set()
    if isinstance(o.get("en"), str) and "it" in o:
        return {o["en"]}
    return set().union(*map(_testi_inglesi, o.values()))


def _segni(t: str) -> tuple:
    """Cio' che una traduzione deve conservare: {segnaposto} e numero di **grassetti**."""
    return sorted(re.findall(r"\{[^}]*\}", t)), t.count("**")


def controlla_lingue(lingue: dict[str, dict], pagine: list[dict]) -> tuple[list[str], list[str]]:
    """(errori, avvisi). Un testo non tradotto e' solo un avviso: al suo posto si vede l'inglese."""
    err, avvisi, testi, en = [], [], _testi_inglesi(pagine), lingue["en"]
    for k, v in lingue.items():
        if not re.fullmatch(r"[a-z]{2}", k):
            err.append(f"lingue/{k}.json: il nome del file deve essere il codice di 2 lettere")
        if len(v.get("mesi", [])) != 12 or not v.get("nome") or not v.get("nome_inglese"):
            err.append(f"lingue/{k}.json: servono nome, nome_inglese e 12 mesi")
        coppie = [(f"{s}.{c}", t, v.get(s, {}).get(c)) for s in ("ui", "integrazione") for c, t in en[s].items()]
        if k not in ("it", "en"):
            coppie += [(t, t, v.get("pagine", {}).get(t)) for t in sorted(testi)]
            err += [f"lingue/{k}.json: testo che non esiste piu': {t!r}" for t in v.get("pagine", {}) if t not in testi]
        for dove, originale, tradotto in coppie:
            if not tradotto:
                avvisi.append(f"lingue/{k}.json: manca {dove!r}")
            elif _segni(originale) != _segni(tradotto):
                err.append(f"lingue/{k}.json: segnaposto o grassetti diversi in {dove!r}")
    return err, avvisi


def main(argv: list[str]) -> int:
    blocchi, icone = blocchi_js(), icone_js()
    if argv:
        pagine = []
        for a in argv:
            d = json.loads(Path(a).read_text(encoding="utf-8"))
            pagine += d if isinstance(d, list) else [d]
    else:
        pagine = leggi_pagine(RADICE / "pagine")
    errori_lingue, avvisi = ([], []) if argv else controlla_lingue(leggi_lingue(RADICE / "lingue"), pagine)
    for a in avvisi:
        print("avviso", a)
    errori = errori_lingue + [e for p in pagine for e in controlla(p, blocchi, icone)]
    ids = [p.get("id") for p in pagine]
    errori += [f"id ripetuto: {i}" for i in {i for i in ids if ids.count(i) > 1}]
    for e in errori:
        print("ERRORE", e)
    print(f"{len(pagine)} pagine, {len(errori)} errori")
    return 1 if errori else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

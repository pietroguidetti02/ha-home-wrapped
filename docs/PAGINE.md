# Custom pages

Every story in Home Wrapped is a **page**: one small JSON file that says *which numbers to compute* (`dati`)
and *how to show them* (`blocchi`). The built-in pages in [`pagine/`](../pagine) use exactly the same format,
so they are good examples to copy.

There are two ways to add your own:

1. **A file** in `<config>/home_wrapped/pagine/` (e.g. `/config/home_wrapped/pagine/doorbell.json`).
2. **The card YAML**, under `pagine:` (same structure, written as YAML). Handy for one dashboard only.
   Card pages are used only when an **admin** is viewing, and they cannot use `eventi` data (that needs a file, point 1).
2. **The card YAML**, under `pagine:` (same structure, written as YAML). Handy for one dashboard only.

A page with the same `id` as a built-in one replaces it. Pages are shown by `ordine` (built-in: 10–99).
A page disappears on its own when the values listed in `richiede` are missing, so a page about a device you
don't have never shows up empty.

> **Easiest way: ask an AI.** Copy the prompt at the bottom of this file into ChatGPT, Claude, Gemini or the
> Assist agent, describe the page you want, and paste the answer into a `.json` file.
> Check it with `python tests/valida.py your_page.json` if you have the repository.

## Structure

```json
{
  "id": "doorbell",
  "ordine": 72,
  "nome": {"it": "Campanello", "en": "Doorbell"},
  "palette": ["#3d0b3a", "#1e0b40", "#ff3fa4", "#8a2be2", "#ffb3e6"],
  "icone": ["bell", "glow"],
  "durata": 7,
  "richiede": ["suonate"],
  "dati": {
    "suonate": {"tipo": "conteggio", "fonte": "binary_sensor.doorbell"},
    "record": {"tipo": "giorno_record", "fonte": "binary_sensor.doorbell"}
  },
  "blocchi": [
    {"tipo": "etichetta", "testo": {"it": "Campanello", "en": "Doorbell"}},
    {"tipo": "numero", "valore": "suonate", "unita": {"it": "volte che ha suonato", "en": "rings"}},
    {"tipo": "testo", "testo": {"it": "Record il **{record.giorno|data}**: {record.valore} volte.", "en": "Record on **{record.giorno|data}**: {record.valore} times."}}
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | lowercase letters, digits, `_` |
| `ordine` | position (lower = earlier) |
| `nome` | name shown in *Configure → Pages* |
| `palette` | exactly 5 hex colors: background A, background B, three moving color blobs |
| `icone` | icons floating in the background, plus how they move: `rise`, `fall` or `glow` |
| `durata` | seconds on screen (default 7) |
| `richiede` | values that must ALL exist, otherwise the page is skipped |
| `richiede_uno` | at least ONE of these values must exist (pages with optional parts) |
| `privacy` | `true` = per-person story, hidden when the user turns off per-person stories |
| `solo_anno` | `true` = not shown in the monthly recap |
| `coriandoli` | `true` = confetti when the page opens |

Texts can be a plain string or `{"it": "...", "en": "..."}` (any language code works, English is the fallback).

## Data (`dati`)

`fonte` (source) can be:
- an entity: `"light.kitchen"`, or a list of entities;
- a filter: `{"dominio": "binary_sensor", "device_class": ["door", "window"], "integrazione": "frigate",
  "chiave": "ads_blocked", "parole": ["outdoor"], "escludi": ["test"], "contiene": "_person_", "area": "kitchen"}`
  (all optional, all must match; `integrazione` is the integration domain, `chiave` the entity translation key);
- `"auto:<name>"`: found automatically (`pioggia`, `temp_esterna`, `vento`, `pihole_bloccati`, `pihole_percento`,
  `velocita_download`, `velocita_upload`), or chosen by the user in *Configure → Data sources*;
- `"energia:<name>"`: what is set in the Energy dashboard (`rete`, `solare`, `immessa`, `gas`, `acqua`).

| `tipo` | Result | Options |
|---|---|---|
| `statistica` | from long-term statistics (kept forever) | `calcolo`: `totale` (sum over the year, for meters), `mesi` (12 values), `giorni` (one value per day, for charts), `fascia_giorni` (`{min, media, max}` per day, for temperatures), `max`, `min`, `media`, `giorno_max` / `giorno_min` (`{valore, giorno}`), `somma_max_giornalieri` (for counters that reset every day), `cicli` (appliance cycles from a power sensor, option `soglia` in W, default 100) |
| `conteggio` | how many times the entities **entered** a state | `stato` (default `on`, wildcards allowed: `armed*`) |
| `ore` | hours spent in a state | `stato` |
| `giorno_record` | `{giorno, valore}`: the day with most activations | |
| `classifica` | top list `[{nome, valore, area, mese}]` (`mese` = month with most activations, 0 = January) | `misura`: `conteggio` or `ore`; `stato`; `n` |
| `mesi_conteggio` | 12 values: activations per month | `fonte` |
| `automazioni` | `{totale, quante, notte_pct, top: [{nome, valore, descrizione}]}` | `n`, `notte` (`[23, 5]`) |
| `eventi` | `{totale, giorno, giorno_valore, top_<field>}` for an event type | `evento` (e.g. `flightradar24_entry`), `top`: event fields to find the most frequent value of |
| `persone` | `[{nome, pct_casa, ore_fuori}]` | `fonte` (default: all `person`) |
| `pianta` | rooms and light hours per area (areas stacked by floor) | `fonte` |
| `stato` | current state or `attributo` | |
| `giorno_strano` | `{giorno, valore, media, volte, colpevoli: [{nome, valore}]}`: the most unusual day | |
| `azioni_persone` | `[{nome, valore}]`: who did most things BY HAND (app/dashboard) | `domini` (default `["light"]`) |
| `rientri` | `[{nome, ora, giorno}]`: latest homecoming (after 8 pm) per person | |
| `formula` | arithmetic on other values: `"(prodotti - immessa) / prodotti * 100"` | `espressione` (numbers, names, `+ - * /`, brackets) |
| `personalita` | `{id, tratti}` from rules | `regole`: `[{id, valore: "page.value", soglia}]`, `predefinita` |

> Counts (`conteggio`, `ore`, `giorno_record`, `classifica`, `automazioni`, `eventi`, `persone`) are collected live
> by Home Wrapped from the day it is installed, because Home Assistant deletes single state changes after a few days.
> `statistica` reads long-term statistics, which cover the whole year from day one.

## Blocks (`blocchi`)

Values are referenced by name: `"valore": "suonate"`, or `"other_page.value.field"`, or list items `top.0.nome`.
In texts use `{name}`, with optional filters: `{x|data}` (day like "14 June"), `{x|0}` / `{x|1}` (decimals),
`{x|x0.25}` (multiply), and `**bold**`. Global values: `{anno}`, `{periodo}` ("2026" or "October 2026"), `{nel_periodo}` ("in 2026").

Any dato can have `"confronto": true`: it is also computed for the previous year (or month) and you get
`<name>_prec` and `<name>_var` (percent change) to use in texts or in a `variazione` block. A text whose values are missing is not shown.

| Block | Fields |
|---|---|
| `etichetta` | small uppercase label: `testo` |
| `titolo`, `titolone` | animated heading (word by word): `testo` |
| `testo` | paragraph: `testo`, `ritardo` (seconds) |
| `numero` | big counting number: `valore`, `unita`, `decimali`, `moltiplica` |
| `tiles` | grid of small boxes: `voci: [{valore, etichetta, decimali, prefisso, suffisso} or {testo, etichetta}]` |
| `classifica` | ranked list: `valore` (list), `unita`, `n`, `campo` (default `valore`), `mese: true` (shows "mostly in July") |
| `automazioni` | cards with name, description and count: `valore`, `n` |
| `mesi` | bar chart of 12 months: `valore` |
| `andamento` | line chart of the year that draws itself: `valore` (daily list or `{min, media, max}` band), `unita`, `media_mobile` (days, default 7), `minimo` (also mark the lowest day), `etichetta_max`, `etichetta_min`, `decimali` |
| `anello` | animated ring 0-100: `valore`, `etichetta` |
| `barra` | horizontal bar: `valore`, `massimo` |
| `aereo` | a plane flying along a dotted path |
| `pianta` | rotating neon 3D house: `valore`, `poco`, `tanto` |
| `personalita` | `valore`, `personalita: {id: {nome, tratto, descrizione}}` |
| `riepilogo` | summary card: `voci: [{etichetta, testo, largo}]` |
| `variazione` | ▲/▼ chip vs the previous year (or month): `valore` (a dato with `"confronto": true`), `meglio`: `meno` or `piu` (green/red) |
| `condividi` | button that makes a 1080×1920 image of the summary to share or save: `testo` |
| `riguarda` | replay button: `testo` |
| `spazio` | flexible empty space |

Icons: `bulb flame snow sun drop plane bolt door bell gear tv user fan leaf moon wind cast water shield eye cam globe star heart car paw`.

On a TV or PC (landscape) the layout switches to two columns by itself: text on the left, charts and lists on the right.

## Prompt for an AI

```text
You write pages for "Home Wrapped", a Spotify-Wrapped-style year review for Home Assistant.
Answer ONLY with one JSON object, no comments. Follow this specification exactly:
<paste the whole content of docs/PAGINE.md here>

My Home Assistant entities involved (entity_id, device_class, integration): <list them>
The page I want: <describe it, e.g. "how many times the doorbell rang, the busiest day, and a fun comparison">
Languages: Italian and English. Keep texts short and playful. Use "richiede" so the page hides itself without data.
```

# Home Wrapped – il "Wrapped" di Spotify per Home Assistant

Contesto per chi (persona o agente AI) lavora su questo progetto. Lingua di lavoro: italiano. Struttura copiata da
`Desktop/seasonal-glass` (gia' accettato in HACS il 09/11/2026).

## Obiettivo
Integrazione HACS generica (per chiunque) che a fine anno mostra la casa a **storie animate** come Spotify Wrapped:
numeri che contano, sfondi a macchie di colore, icone in dissolvenza, casa al neon 3D, personalita' domotica, riepilogo.
Si apre a schermo intero (`/home-wrapped`, barra laterale, notifica annuale) e su TV/PC in orizzontale a 2 colonne.
Pagine aggiungibili senza codice (JSON), anche scritte da un'AI.

## Struttura
```
home-wrapped/
  PROGETTO.md · README.md (inglese, HACS) · CHANGELOG.md · hacs.json · LICENSE
  build.py                genera www/home-wrapped.js, pagine.json, anteprima.html (+ --ha copia in C:/DockerConfig/HA)
  src/core.js             motore storie + card custom:home-wrapped-card + pannello home-wrapped-panel
  pagine/<id>/pagina.json le 18 pagine incluse (stesso formato delle pagine utente)
  dati/esempio.json       numeri finti per anteprima.html (casa di esempio, NON la piantina vera)
  docs/PAGINE.md          formato delle pagine + prompt per l'AI (e' il file da dare a un'AI)
  docs/prototipo.html     primo prototipo statico (storico)
  tests/valida.py         controlla le pagine (tipi di blocco letti da core.js)
  custom_components/home_wrapped/
    __init__.py   setup, file statici, pannello, websocket home_wrapped/dati, servizi ricalcola / invia_notifica
    contatori.py  contatori annuali in diretta (.storage/home_wrapped.<anno>)
    raccolta.py   calcola i "dati" delle pagine (statistiche LTS, contatori, formula sicura, personalita')
    notifica.py   notifica annuale (.storage/home_wrapped.notifica = anni gia' inviati)
    config_flow.py  Configura: Notifica annuale · Aspetto · Fonti dei dati · Pagine da nascondere
    www/, pagine.json  GENERATI da build.py
```

## Scelte importanti
- **Il recorder cancella i cambi di stato dopo 10 giorni** (anche qui: `recorder:` senza purge_keep_days).
  Quindi conteggi/ore/automazioni/eventi li tiene l'integrazione da quando e' installata; la pagina intro lo dice
  (`dal_parziale`). Le statistiche a lungo termine (energia, temperature, pioggia, Pi-hole, Speedtest) invece
  coprono tutto l'anno da subito. Idea futura: recuperare dal recorder i pochi giorni ancora presenti al primo avvio.
- `sensor.flightradar24*` e' ESCLUSO dal recorder qui: per gli aerei si contano gli eventi `flightradar24_entry`.
- Piantina 3D: un blocco per Area, impilati per livello del piano (registro dei piani di HA). Niente lettura dello storage di altre integrazioni (richiesta HACS).
  anteprima.html usa una casa finta (la piantina vera non va pubblicata).

## Lezioni dalla revisione HACS di Seasonal Glass (Frenck, 02/11/2026) – gia' applicate
1. Niente `requires_auth = False`: i dati passano SOLO dal websocket autenticato (`home_wrapped/dati`);
   il JS servito come file statico non contiene dati.
2. Escape di ogni valore in innerHTML (`esc()` in core.js; testi delle pagine: escape e poi solo `**grassetto**`;
   colori solo `#hex`; icone solo dall'elenco; nomi sulla piantina con `fillText`).
3. Callback del loop sempre `@callback` (contatori, notifica); niente lambda passate a `async_track_time_change`.
4. Lavoro pesante fuori dal loop: statistiche con `get_instance(hass).async_add_executor_job`, file con
   `hass.async_add_executor_job`, risultati in cache 1 ora (`CACHE_SECONDI`), servizio `ricalcola` per svuotarla.
5. README: prima la ricerca in HACS, il repository personalizzato solo come alternativa.
Inoltre: `CONFIG_SCHEMA = config_entry_only_config_schema`, `single_config_entry`, icone in `brand/`,
traduzioni it/en per config, opzioni e servizi, `formula` valutata con ast (MAI eval).

## Verifiche fatte (19/11/2026)
- `python build.py`: 18 pagine, 0 errori; `node --check` sul JS generato.
- Import dei moduli dentro il container HA 2026.11.2 (copia in /tmp, poi rimossa): ok; formula ok, `__import__` bloccato,
  divisione per zero -> None.
- anteprima.html in Edge headless, verticale 480x860 e orizzontale 1280x720 (solare, luci, casa al neon, riepilogo).
- NON ancora provato installato in una HA vera (config flow, contatori, pannello, notifica).

## Aggiunte del 19/11/2026 (sera)
- Immagine da condividere (blocco `condividi`, canvas 1080x1920; navigator.share se c'e', altrimenti foglio con immagine + Scarica).
- Frasi AI (`ai.py`): `ai_task.generate_data`, spente di base, in background, salvate in .storage/home_wrapped.frasi (24 h);
  il lettore le richiede dopo 40 s (`frasi_attese`). Qui l'entita' e' ai_task.google_ai_task (Gemini, cloud).
- Confronto: dato con `"confronto": true` -> `_prec`/`_var`, blocco `variazione`. Mese: `?mese=N`, card `mese: precedente`,
  notifica mensile il 1 del mese; i conteggi del mese vengono da "g" (ingressi in stati attivi) e "sm" (secondi per mese).
- Contatori: `registra()` comune a diretta e recupero dal recorder (history.get_significant_states, solo al primo avvio
  dell'anno), user_id del contesto per "chi fa cosa", rientro piu' tardi per persona, dominio weather.
- Musica: WebAudio (Am F C G, arpeggio + eco), solo dopo il tocco su ♪. Diagnosi: ⓘ nel lettore e passo "Cosa ho trovato" in Configura.
- Provati nel container: tempo diviso per mese a cavallo di mezzanotte, rientro alle 03:12, azioni utente, cicli lavatrice
  (3 su dati finti), serie giornaliera, giorno strano, formula; import di tutti i moduli. Anteprima: luci con ▼8% e frase AI,
  giorno strano, famiglia in orizzontale, immagine da condividere.

## Prossimi passi
- [ ] Provare installata nella HA di casa (`python build.py --ha`, riavvio, aggiungere l'integrazione) e
      controllare log, pannello, card, notifica di prova.
- [ ] Repo GitHub `pietroguidetti02/ha-home-wrapped`, release 0.1.0, GIF nel README, poi PR su hacs/default.
- [ ] Pagine extra di casa nostra in `/config/home_wrapped/pagine/` (screensaver/kiosk, campanello, irrigazione).
- [ ] Recupero dei giorni gia' presenti nel recorder al primo avvio.

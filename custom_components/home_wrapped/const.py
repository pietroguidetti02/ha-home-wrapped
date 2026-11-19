"""Costanti di Home Wrapped."""
from __future__ import annotations

DOMAIN = "home_wrapped"
PANNELLO = "home-wrapped"         # pagina a schermo intero: /home-wrapped (barra laterale, link della notifica, TV)
URL_BASE = "/home_wrapped"          # file JS statici (nessun dato personale qui)
CARTELLA_UTENTE = "home_wrapped"    # <config>/home_wrapped/pagine/*.json = pagine personalizzate
CACHE_SECONDI = 3600                # i risultati si ricalcolano al massimo una volta l'ora

# Domini dei cui cambi di stato teniamo il conto (quante volte, quanto tempo, quale giorno).
DOMINI_CONTATI = {
    "light", "switch", "fan", "binary_sensor", "person", "device_tracker", "media_player",
    "alarm_control_panel", "lock", "cover", "climate", "input_boolean", "vacuum", "lawn_mower",
    "water_heater", "humidifier", "siren", "weather",
}
STATI_IGNORATI = {"unavailable", "unknown", ""}
MAX_VALORI_TOP = 300                # tetto delle chiavi diverse per i "top" degli eventi (es. compagnie aeree)

# Fonti "auto:<chiave>": come trovarle da sole in qualsiasi casa.
# Ogni regola: dominio, device_class, integrazione (platform del registro), chiave (translation_key o fine unique_id),
# parole (nell'entity_id o nel nome, una qualsiasi). L'utente puo' sceglierle a mano da "Configura" > "Fonti".
AUTO = {
    "pioggia": [{"dominio": "sensor", "device_class": "precipitation"}],
    "temp_esterna": [
        {"dominio": "sensor", "device_class": "temperature", "parole": ["outdoor", "outside", "esterna", "esterno", "fuori", "aussen", "exterieur"]},
    ],
    "vento": [{"dominio": "sensor", "device_class": "wind_speed"}],
    "meteo": [{"dominio": "weather"}],
    "pihole_bloccati": [{"dominio": "sensor", "integrazione": "pi_hole", "chiave": "ads_blocked"}],
    "pihole_percento": [{"dominio": "sensor", "integrazione": "pi_hole", "chiave": "ads_percentage_blocked"}],
    "velocita_download": [{"dominio": "sensor", "integrazione": "speedtestdotnet", "chiave": "download"},
                          {"dominio": "sensor", "integrazione": "fastdotcom"}],
    "velocita_upload": [{"dominio": "sensor", "integrazione": "speedtestdotnet", "chiave": "upload"}],
}
FONTI_CONFIGURABILI = list(AUTO)

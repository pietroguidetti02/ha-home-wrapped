"""Genera i file da distribuire a partire da src/ e pagine/.

Uso:  python build.py         -> costruisce
      python build.py --ha    -> costruisce e copia l'integrazione in <config HA> (HA_CONFIG, predefinito C:/DockerConfig/HA)

Genera (NON modificarli a mano):
  custom_components/home_wrapped/www/home-wrapped.js   motore + card + pannello
  custom_components/home_wrapped/pagine.json           le pagine incluse
  anteprima.html                                       prova nel browser, senza Home Assistant, con dati/esempio.json
Aggiungere una pagina inclusa = creare pagine/<id>/pagina.json e rilanciare.
"""
import json
import os
import shutil
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent
sys.path.insert(0, str(RADICE / "tests"))
import valida  # noqa: E402

COMP = RADICE / "custom_components" / "home_wrapped"
HA_CONFIG = Path(os.environ.get("HA_CONFIG", "C:/DockerConfig/HA"))


def scrivi(percorso: Path, testo: str) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    vecchio = percorso.read_text(encoding="utf-8") if percorso.exists() else None
    if vecchio != testo:
        percorso.write_text(testo, encoding="utf-8", newline="\n")
        print("  scritto", percorso.relative_to(RADICE))


def main() -> None:
    versione = json.loads((COMP / "manifest.json").read_text(encoding="utf-8"))["version"]
    pagine = valida.leggi_pagine(RADICE / "pagine")
    if valida.main([]) != 0:
        raise SystemExit("Pagine non valide: correggile e rilancia.")
    lingue = valida.leggi_lingue(RADICE / "lingue")
    pagine = [valida.traduci(p, lingue) for p in pagine]
    ui = json.dumps({k: v["ui"] for k, v in lingue.items()}, ensure_ascii=False)
    js = (RADICE / "src" / "core.js").read_text(encoding="utf-8").replace("__VERSIONE__", versione).replace("__LINGUE__", ui)
    scrivi(COMP / "lingue.json", json.dumps({k: {"nome": v["nome"], "nome_inglese": v["nome_inglese"], "mesi": v["mesi"], **v["integrazione"]}
                                             for k, v in lingue.items()}, ensure_ascii=False, indent=1) + "\n")
    scrivi(COMP / "www" / "home-wrapped.js", js)
    scrivi(COMP / "pagine.json", json.dumps(pagine, ensure_ascii=False, indent=1) + "\n")

    esempio = json.loads((RADICE / "dati" / "esempio.json").read_text(encoding="utf-8"))
    dati = json.dumps({"pagine": pagine, **esempio}, ensure_ascii=False).replace("</", "<\\/")
    scrivi(RADICE / "anteprima.html", f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Home Wrapped – anteprima</title><style>html,body{{margin:0;height:100%;background:#05060a}}</style></head>
<body>
<!-- GENERATO da build.py. Parametri: ?lang=en  ?p=5 (parte dalla pagina 5)  ?ciclo=1  ?mese=10  ?condividi=1 (prova immagine) -->
<script>window.HOME_WRAPPED_FONTS = "custom_components/home_wrapped/www/fonts/";</script>
<script>{js}</script>
<script>
const D = {dati};
const q = new URLSearchParams(location.search);
const lang = window.homeWrapped.linguaDi({{ language: q.get("lang") || navigator.language }});
const p = document.createElement("home-wrapped-player");
document.body.appendChild(p);
p.apri({{ pagine: D.pagine, valori: D.valori, anno: D.anno, dal: D.dal, frasi: lang === "it" ? D.frasi : {{}}, mese: +q.get("mese") || null, lang,
  chiudibile: false, ciclo: q.get("ciclo") === "1", nota: "Anteprima · dati di esempio / Preview · sample data" }});
if (+q.get("p")) p.vai(+q.get("p"));
if (q.get("condividi")) setTimeout(() => p.condividi(), 300);
</script>
</body></html>
""")
    if "--ha" in sys.argv:
        dest = HA_CONFIG / "custom_components" / "home_wrapped"
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(COMP, dest, ignore=shutil.ignore_patterns("__pycache__"))
        print("  copiato in", dest, "-> riavviare Home Assistant")


if __name__ == "__main__":
    main()

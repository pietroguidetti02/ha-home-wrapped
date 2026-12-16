/* Home Wrapped – motore delle storie + card Lovelace.
   GENERATO in custom_components/home_wrapped/www/home-wrapped.js da build.py (le pagine incluse arrivano dal backend).
   Sicurezza: ogni testo o valore (nomi di entita', aree, testi delle pagine utente) passa da esc() prima di finire
   in innerHTML; i colori sono accettati solo se sono #hex; le icone solo dall'elenco IC. */
(() => {
  if (customElements.get("home-wrapped-card")) return;

  // ---------- utilita' ----------
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const COLORE = /^#[0-9a-f]{3,8}$/i;
  const PAL_BASE = ["#121a3a", "#2a0f55", "#1db0ff", "#7a2cff", "#00e0a4"];
  const RM = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  const IC = {
    bulb: "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z",
    flame: "M12 3c1 4 5 5.5 5 10a5 5 0 0 1-10 0c0-3 2-4 2-7 1.5 1 2 2 2 3 0-2.5.5-4.5 1-6z",
    snow: "M12 2v20M3.5 7l17 10M20.5 7l-17 10M9 3.5l3 2 3-2M9 20.5l3-2 3 2",
    sun: "M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1",
    drop: "M12 3c3 4.5 6 7.5 6 11a6 6 0 0 1-12 0c0-3.5 3-6.5 6-11z",
    plane: "M10.5 21l1.5-5 7-1v-2l-7-1-1.5-8h-2l1 8-4 1-1.5-2H2l1 4-1 4h2l1.5-2 4 1-1 8z",
    bolt: "M13 2L4 14h7l-1 8 9-12h-7z",
    door: "M6 3h12v18H6zM14.5 12h.5",
    bell: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4",
    gear: "M12 8.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2",
    tv: "M3 6h18v12H3zM8 21h8M12 18v3",
    user: "M12 12a4 4 0 1 0 0-8a4 4 0 1 0 0 8zM4 21a8 8 0 0 1 16 0",
    fan: "M12 12c0-5 2-8 5-8s3 4-5 8zM12 12c5 0 8 2 8 5s-4 3-8-5zM12 12c0 5-2 8-5 8s-3-4 5-8zM12 12c-5 0-8-2-8-5s4-3 8 5z",
    leaf: "M5 19C5 9 11 4 20 4c0 9-5 15-15 15zM5 19l8-8",
    moon: "M20 14A8 8 0 0 1 10 4a8 8 0 1 0 10 10z",
    wind: "M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8",
    cast: "M3 7V5h18v14h-6M3 11a8 8 0 0 1 8 8M3 15a4 4 0 0 1 4 4M3 19h.5",
    water: "M4 14c2-2 4-2 6 0s4 2 6 0 4-2 4-2M4 18c2-2 4-2 6 0s4 2 6 0 4-2 4-2M12 3v7",
    shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4",
    eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z",
    cam: "M3 7h4l2-2h6l2 2h4v12H3zM12 10a3 3 0 1 0 0 6a3 3 0 1 0 0-6z",
    globe: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z",
    heart: "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",
    car: "M3 13l2-5h14l2 5v5h-3v-2H6v2H3zM7 13h.5M16.5 13h.5",
    paw: "M8 10a2 2 0 1 0 0-4a2 2 0 1 0 0 4zM16 10a2 2 0 1 0 0-4a2 2 0 1 0 0 4zM5 14a2 2 0 1 0 0-4a2 2 0 1 0 0 4zM19 14a2 2 0 1 0 0-4a2 2 0 1 0 0 4zM12 13c3 0 5 3 5 5s-2 2-5 2-5 0-5-2 2-5 5-5z",
  };
  const svg = (k, cls = "") => (IC[k] ? `<svg viewBox="0 0 24 24" class="${cls}"><path d="${IC[k]}"/></svg>` : "");

  // ---------- testi e valori ----------
  const LINGUE = {"en": {"pochi_dati": "Not enough data yet: come back in a few days.", "chiudi": "Close", "nessuna_entita": "no matching entities found", "entita_senza_dati": "{n} entities found, no data yet", "conteggi_dal": "Counts since {data}.", "trovato": "What I found", "storie_mostrate": "{n} stories shown.", "nascoste": "Hidden stories (no data):", "cambia_fonti": "Change sources in Settings → Home Wrapped → Configure.", "mio_anno": "My year at home with Home Assistant", "salva_img": "Long-press (or right-click) the image to save it.", "scarica": "Download", "titolo_anno": "Your {anno} at home", "titolo_mese": "Your {mese} at home", "tocca": "Tap to watch the stories", "errore_dati": "Could not load data: {errore}", "non_disponibile": "Home Wrapped unavailable: {errore}", "fin_qui": "So far, updated today {data}", "completo": "The full year", "guarda": "Watch your {anno}", "nota_dal": "Lights, doors, automations and planes are counted since **{data}** (when you installed Home Wrapped). Energy, temperatures and weather cover the whole year.", "mensili": "Monthly recaps", "in_corso": "so far", "solo_energia": "energy & weather only", "altri_anni": "Other years", "suggerimento": "Tip: on a TV or tablet open **/home-wrapped?ciclo=1** to play it in a loop.", "soprattutto": "mostly in {mese}", "rispetto_mese": "vs last month", "rispetto_anno": "vs {anno}", "nel_anno": "in {periodo}", "nel_mese": "in {periodo}"}, "it": {"pochi_dati": "Ancora pochi dati: torna tra qualche giorno.", "chiudi": "Chiudi", "nessuna_entita": "nessuna entità adatta trovata", "entita_senza_dati": "{n} entità trovate, ancora senza dati", "conteggi_dal": "Conteggi dal {data}.", "trovato": "Cosa ho trovato", "storie_mostrate": "{n} storie mostrate.", "nascoste": "Storie nascoste (mancano i dati):", "cambia_fonti": "Le fonti si cambiano in Impostazioni → Home Wrapped → Configura.", "mio_anno": "Il mio anno in casa con Home Assistant", "salva_img": "Tieni premuto sull'immagine (o tasto destro) per salvarla.", "scarica": "Scarica", "titolo_anno": "Il tuo {anno} in casa", "titolo_mese": "Il tuo {mese} in casa", "tocca": "Tocca per vedere le storie", "errore_dati": "Non riesco a leggere i dati: {errore}", "non_disponibile": "Home Wrapped non disponibile: {errore}", "fin_qui": "Fin qui, aggiornato a oggi {data}", "completo": "L'anno completo", "guarda": "Guarda il tuo {anno}", "nota_dal": "Luci, porte, automazioni e aerei si contano dal **{data}** (quando hai installato Home Wrapped). Energia, temperature e meteo coprono tutto l'anno.", "mensili": "Riepiloghi mensili", "in_corso": "in corso", "solo_energia": "solo energia e meteo", "altri_anni": "Altri anni", "suggerimento": "Suggerimento: su TV o tablet apri **/home-wrapped?ciclo=1** per farlo girare da solo.", "soprattutto": "soprattutto a {mese}", "rispetto_mese": "rispetto al mese prima", "rispetto_anno": "rispetto al {anno}", "nel_anno": "nel {periodo}", "nel_mese": "a {periodo}"}, "de": {"pochi_dati": "Noch nicht genug Daten: Schau in ein paar Tagen wieder vorbei.", "chiudi": "Schließen", "nessuna_entita": "keine passenden Entitäten gefunden", "entita_senza_dati": "{n} Entitäten gefunden, noch keine Daten", "conteggi_dal": "Gezählt seit {data}.", "trovato": "Was ich gefunden habe", "storie_mostrate": "{n} Storys angezeigt.", "nascoste": "Ausgeblendete Storys (keine Daten):", "cambia_fonti": "Quellen änderst du unter Einstellungen → Home Wrapped → Konfigurieren.", "mio_anno": "Mein Jahr zuhause mit Home Assistant", "salva_img": "Bild gedrückt halten (oder Rechtsklick), um es zu speichern.", "scarica": "Herunterladen", "titolo_anno": "Dein {anno} zuhause", "titolo_mese": "Dein {mese} zuhause", "tocca": "Tippen, um die Storys anzusehen", "errore_dati": "Daten konnten nicht geladen werden: {errore}", "non_disponibile": "Home Wrapped nicht verfügbar: {errore}", "fin_qui": "Bisher, Stand heute, {data}", "completo": "Das ganze Jahr", "guarda": "Sieh dir dein {anno} an", "nota_dal": "Lichter, Türen, Automationen und Flugzeuge werden seit dem **{data}** gezählt (als du Home Wrapped installiert hast). Energie, Temperaturen und Wetter decken das ganze Jahr ab.", "mensili": "Monatsrückblicke", "in_corso": "läuft noch", "solo_energia": "nur Energie & Wetter", "altri_anni": "Andere Jahre", "suggerimento": "Tipp: Öffne auf einem TV oder Tablet **/home-wrapped?ciclo=1** für die Endlosschleife.", "soprattutto": "vor allem im {mese}", "rispetto_mese": "ggü. Vormonat", "rispetto_anno": "ggü. {anno}", "nel_anno": "im Jahr {periodo}", "nel_mese": "im {periodo}"}, "es": {"pochi_dati": "Aún hay pocos datos: vuelve en unos días.", "chiudi": "Cerrar", "nessuna_entita": "no se encontraron entidades adecuadas", "entita_senza_dati": "{n} entidades encontradas, aún sin datos", "conteggi_dal": "Recuento desde el {data}.", "trovato": "Lo que he encontrado", "storie_mostrate": "{n} historias mostradas.", "nascoste": "Historias ocultas (sin datos):", "cambia_fonti": "Cambia las fuentes en Ajustes → Home Wrapped → Configurar.", "mio_anno": "Mi año en casa con Home Assistant", "salva_img": "Mantén pulsada la imagen (o clic derecho) para guardarla.", "scarica": "Descargar", "titolo_anno": "Tu {anno} en casa", "titolo_mese": "Tu {mese} en casa", "tocca": "Toca para ver las historias", "errore_dati": "No se pudieron cargar los datos: {errore}", "non_disponibile": "Home Wrapped no disponible: {errore}", "fin_qui": "Hasta ahora, actualizado a hoy, {data}", "completo": "El año completo", "guarda": "Mira tu {anno}", "nota_dal": "Luces, puertas, automatizaciones y aviones se cuentan desde el **{data}** (cuando instalaste Home Wrapped). Energía, temperaturas y tiempo cubren todo el año.", "mensili": "Resúmenes mensuales", "in_corso": "en curso", "solo_energia": "solo energía y tiempo", "altri_anni": "Otros años", "suggerimento": "Consejo: en una TV o tableta abre **/home-wrapped?ciclo=1** para reproducirlo en bucle.", "soprattutto": "sobre todo en {mese}", "rispetto_mese": "frente al mes anterior", "rispetto_anno": "frente a {anno}", "nel_anno": "en {periodo}", "nel_mese": "en {periodo}"}, "fr": {"pochi_dati": "Pas encore assez de données : revenez dans quelques jours.", "chiudi": "Fermer", "nessuna_entita": "aucune entité adaptée trouvée", "entita_senza_dati": "{n} entités trouvées, pas encore de données", "conteggi_dal": "Comptage depuis le {data}.", "trovato": "Ce que j'ai trouvé", "storie_mostrate": "{n} stories affichées.", "nascoste": "Stories masquées (pas de données) :", "cambia_fonti": "Modifiez les sources dans Paramètres → Home Wrapped → Configurer.", "mio_anno": "Mon année à la maison avec Home Assistant", "salva_img": "Appui long (ou clic droit) sur l'image pour l'enregistrer.", "scarica": "Télécharger", "titolo_anno": "Votre année {anno} à la maison", "titolo_mese": "À la maison en {mese}", "tocca": "Touchez pour voir les stories", "errore_dati": "Impossible de charger les données : {errore}", "non_disponibile": "Home Wrapped indisponible : {errore}", "fin_qui": "Jusqu'ici, à jour au {data}", "completo": "L'année complète", "guarda": "Voir votre année {anno}", "nota_dal": "Les lumières, portes, automatisations et avions sont comptés depuis le **{data}** (quand vous avez installé Home Wrapped). L'énergie, les températures et la météo couvrent toute l'année.", "mensili": "Bilans mensuels", "in_corso": "en cours", "solo_energia": "énergie et météo seulement", "altri_anni": "Autres années", "suggerimento": "Astuce : sur une TV ou une tablette, ouvrez **/home-wrapped?ciclo=1** pour une lecture en boucle.", "soprattutto": "surtout en {mese}", "rispetto_mese": "par rapport au mois précédent", "rispetto_anno": "par rapport à {anno}", "nel_anno": "en {periodo}", "nel_mese": "en {periodo}"}, "nl": {"pochi_dati": "Nog niet genoeg gegevens: kom over een paar dagen terug.", "chiudi": "Sluiten", "nessuna_entita": "geen geschikte entiteiten gevonden", "entita_senza_dati": "{n} entiteiten gevonden, nog geen gegevens", "conteggi_dal": "Geteld sinds {data}.", "trovato": "Wat ik heb gevonden", "storie_mostrate": "{n} verhalen getoond.", "nascoste": "Verborgen verhalen (geen gegevens):", "cambia_fonti": "Wijzig de bronnen via Instellingen → Home Wrapped → Configureren.", "mio_anno": "Mijn jaar thuis met Home Assistant", "salva_img": "Houd de afbeelding ingedrukt (of klik rechts) om op te slaan.", "scarica": "Downloaden", "titolo_anno": "Jouw {anno} thuis", "titolo_mese": "Jouw {mese} thuis", "tocca": "Tik om de verhalen te bekijken", "errore_dati": "Gegevens laden mislukt: {errore}", "non_disponibile": "Home Wrapped niet beschikbaar: {errore}", "fin_qui": "Tot nu toe, bijgewerkt vandaag, {data}", "completo": "Het hele jaar", "guarda": "Bekijk jouw {anno}", "nota_dal": "Lampen, deuren, automatiseringen en vliegtuigen worden geteld sinds **{data}** (toen je Home Wrapped installeerde). Energie, temperaturen en weer beslaan het hele jaar.", "mensili": "Maandoverzichten", "in_corso": "loopt nog", "solo_energia": "alleen energie en weer", "altri_anni": "Andere jaren", "suggerimento": "Tip: open op een tv of tablet **/home-wrapped?ciclo=1** om het in een lus af te spelen.", "soprattutto": "vooral in {mese}", "rispetto_mese": "t.o.v. vorige maand", "rispetto_anno": "t.o.v. {anno}", "nel_anno": "in {periodo}", "nel_mese": "in {periodo}"}}; // da lingue/*.json (build.py): per una lingua nuova basta tradurre un file
  // lingua fissata nelle opzioni (arriva con la configurazione del pannello), se no quella dell'utente, se no inglese
  function linguaDi(hass) {
    const fissa = hass?.panels?.["home-wrapped"]?.config?.lingua;
    const l = [fissa, hass?.locale?.language || hass?.language || navigator.language].map((x) => String(x || "").slice(0, 2).toLowerCase());
    return l.find((x) => LINGUE[x]) || "en";
  }
  // testo dell'interfaccia; U = testo semplice (da proteggere con esc), UH = gia' pronto per innerHTML (**grassetto**)
  const U = (lang, k, v = {}) => Object.entries(v).reduce((t, [a, b]) => t.split(`{${a}}`).join(String(b)), LINGUE[lang]?.[k] || LINGUE.en[k] || k);
  const UH = (lang, k, v) => esc(U(lang, k, v)).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  function T(v, lang) { // testo semplice o {it, en, ...}
    if (v == null) return "";
    if (typeof v === "object") return v[lang] ?? v.en ?? Object.values(v)[0] ?? "";
    return String(v);
  }
  function cerca(ctx, percorso) {
    const parti = String(percorso).split(".");
    const da = (obj) => parti.reduce((o, p) => (o == null ? undefined : o[p]), obj);
    let v = da(ctx.locali);
    if (v === undefined) v = da(ctx.globali);
    return v;
  }
  function fmt(n, lang, dec) {
    if (typeof n !== "number" || !isFinite(n)) return String(n ?? "");
    const d = dec ?? (Math.abs(n) < 100 && n % 1 ? 1 : 0);
    return n.toLocaleString(lang, { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function data(mmgg, lang) {
    const s = String(mmgg ?? "");
    if (!/^\d{4}$/.test(s)) return s;
    const d = new Date(2001, +s.slice(0, 2) - 1, +s.slice(2));
    return d.toLocaleDateString(lang, { day: "numeric", month: "long" });
  }
  // "{percorso}" "{percorso|data}" "{percorso|1}" (decimali) "{percorso|x0.25}" (moltiplica) "{percorso|x0.25|0}"
  function valoreFiltrato(ctx, espr) {
    const [percorso, ...filtri] = espr.split("|").map((x) => x.trim());
    let v = cerca(ctx, percorso), dec;
    if (v === undefined || v === null || v === "") return undefined;
    for (const f of filtri) {
      if (f === "data") return data(v, ctx.lang);
      if (f === "mese") return new Date(2001, +v, 1).toLocaleDateString(ctx.lang, { month: "long" });
      if (/^x[\d.]+$/.test(f)) v = Number(v) * parseFloat(f.slice(1));
      else if (/^\d$/.test(f)) dec = +f;
    }
    if (typeof v === "object") return undefined;
    return typeof v === "number" ? fmt(v, ctx.lang, dec) : String(v);
  }
  // restituisce HTML sicuro, oppure null se manca un valore (il blocco allora non si mostra)
  function testo(ctx, t) {
    let manca = false;
    const out = esc(T(t, ctx.lang)).replace(/\{([^{}]+)\}/g, (_, e) => {
      const v = valoreFiltrato(ctx, e);
      if (v === undefined) { manca = true; return ""; }
      return esc(v);
    });
    return manca ? null : out.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  }
  function testoSemplice(ctx, t) {
    let manca = false;
    const out = T(t, ctx.lang).replace(/\{([^{}]+)\}/g, (_, e) => { const v = valoreFiltrato(ctx, e); if (v === undefined) { manca = true; return ""; } return v; });
    return manca ? null : out.replace(/\*\*(.+?)\*\*/g, "$1");
  }
  const parole = (html) => html.split(/(\s+|<strong>.*?<\/strong>)/).filter((x) => x && x.trim()).map((w, i) =>
    `<span class="w" style="animation-delay:${(0.15 + i * 0.07).toFixed(2)}s">${w}</span>`).join(" ");
  const ritardo = (i, base = 0.4, passo = 0.12) => `style="animation-delay:${(base + i * passo).toFixed(2)}s"`;
  const numeroHTML = (v, dec, cls = "big") => {
    const n = Number(v); if (!isFinite(n)) return "";
    const L = String(Math.round(Math.abs(n))).length;
    const fs = L >= 7 ? "font-size:clamp(34px,13cqw,72px)" : L >= 6 ? "font-size:clamp(42px,16cqw,88px)" : "";
    return `<div class="${cls}" style="${fs}" data-to="${n}" data-dec="${dec ?? (n % 1 ? 1 : 0)}">0</div>`;
  };

  // ---------- blocchi ----------
  const BLOCCHI = {
    etichetta: (b, ctx) => { const t = testo(ctx, b.testo); return t == null ? "" : `<div class="eyebrow">${t}</div>`; },
    titolo: (b, ctx) => { const t = testo(ctx, b.testo); return t == null ? "" : `<h2>${parole(t)}</h2>`; },
    titolone: (b, ctx) => { const t = testo(ctx, b.testo); return t == null ? "" : `<h1>${parole(t)}</h1>`; },
    testo: (b, ctx) => { const t = testo(ctx, b.testo); return t == null ? "" : `<p class="pop" ${ritardo(0, b.ritardo ?? 0.6)}>${t}</p>`; },
    numero: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (typeof v !== "number") return "";
      const u = b.unita ? testo(ctx, b.unita) : "";
      return numeroHTML(b.moltiplica ? v * b.moltiplica : v, b.decimali) + (u ? `<div class="unit">${u}</div>` : "");
    },
    tiles: (b, ctx) => {
      const voci = (b.voci || []).map((x, i) => {
        const l = testo(ctx, x.etichetta); if (l == null) return "";
        if (x.testo) { const t = testo(ctx, x.testo); return t == null ? "" : `<div class="tile pop" ${ritardo(i, 0.5, 0.15)}><span class="t">${t}</span><span class="l">${l}</span></div>`; }
        let v = cerca(ctx, x.valore); if (typeof v !== "number") return "";
        if (x.moltiplica) v *= x.moltiplica;
        return `<div class="tile pop" ${ritardo(i, 0.5, 0.15)}><span class="t">${esc(x.prefisso || "")}<span data-to="${v}" data-dec="${x.decimali ?? (v % 1 ? 1 : 0)}">0</span>${esc(x.suffisso || "")}</span><span class="l">${l}</span></div>`;
      }).filter(Boolean);
      return voci.length ? `<div class="grid2">${voci.join("")}</div>` : "";
    },
    classifica: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (!Array.isArray(v) || !v.length) return "";
      const u = esc(b.unita || "");
      const mese = (m) => (b.mese && Number.isInteger(m) ? `<small>${esc(U(ctx.lang, "soprattutto", { mese: new Date(2001, m, 1).toLocaleDateString(ctx.lang, { month: "long" }) }))}</small>` : "");
      return `<ol class="rank">${v.slice(0, b.n || 5).map((r, i) => `<li class="in" ${ritardo(i, b.ritardo ?? 0.5)}><span class="n">${i + 1}</span><span class="name">${esc(r.nome)}${mese(r.mese)}</span><span class="v">${esc(fmt(r[b.campo || "valore"], ctx.lang))}${u ? " " + u : ""}</span></li>`).join("")}</ol>`;
    },
    automazioni: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (!Array.isArray(v) || !v.length) return "";
      const icone = ["moon", "fan", "bulb", "door", "water", "bolt", "shield"];
      return `<div class="autos">${v.slice(0, b.n || 5).map((x, i) => `<div class="auto in" ${ritardo(i, 0.4, 0.25)}><div class="ic">${svg(icone[i % icone.length])}</div><div><div class="nm">${esc(x.nome)}</div>${x.descrizione ? `<div class="ds">${esc(x.descrizione)}</div>` : ""}</div><div class="ct">${esc(fmt(x.valore, ctx.lang))}</div></div>`).join("")}</div>`;
    },
    mesi: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (!Array.isArray(v) || v.length !== 12) return "";
      const mx = Math.max(...v.map(Number)) || 1, picco = v.indexOf(Math.max(...v));
      const lett = Array.from({ length: 12 }, (_, i) => new Date(2001, i, 1).toLocaleDateString(ctx.lang, { month: "narrow" }));
      return `<div class="months">${v.map((m, i) => `<div class="${i === picco ? "hi" : ""}" style="height:${Math.max(2, (m / mx) * 100)}%;animation-delay:${(0.3 + i * 0.05).toFixed(2)}s"></div>`).join("")}</div><div class="mlab">${lett.map((m) => `<span>${esc(m)}</span>`).join("")}</div>`;
    },
    // grafico a linea dell'anno: valore = lista giornaliera (indice 0 = 1 gennaio) oppure {min, media, max} (temperature)
    andamento: (b, ctx) => {
      const v = cerca(ctx, b.valore);
      const fascia = v && !Array.isArray(v) && Array.isArray(v.media);
      const serie = fascia ? v.media : v;
      if (!Array.isArray(serie) || serie.filter((x) => x != null).length < 7) return "";
      const liscia = (a, k) => a.map((_, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - k + 1); j <= i; j++) if (a[j] != null) { s += a[j]; n++; } return a[i] == null ? null : s / n; });
      const k = b.media_mobile ?? 7, med = liscia(serie, k), lo = fascia ? liscia(v.min, k) : null, hi = fascia ? liscia(v.max, k) : null;
      const tutti = [...med, ...(lo || []), ...(hi || [])].filter((x) => x != null);
      let mn = Math.min(...tutti), mx = Math.max(...tutti);
      if (!fascia && mn > 0) mn = 0;
      const pad = (mx - mn) * 0.08 || 1; mn -= fascia ? pad : 0; mx += pad;
      const mese = ctx.globali.mese, giorniP = mese ? serie.length : 365;
      const W = 300, H = 120, X = (i) => (i / Math.max(1, giorniP - (mese ? 1 : 0))) * W, Y = (y) => H - ((y - mn) / (mx - mn)) * H;
      const linea = (a) => a.map((y, i) => (y == null ? "" : `${a[i - 1] == null ? "M" : "L"}${X(i).toFixed(1)},${Y(y).toFixed(1)}`)).join("");
      const ultimo = med.reduce((u, y, i) => (y != null ? i : u), 0);
      const area = `${linea(med)}L${X(ultimo).toFixed(1)},${H}L${X(med.findIndex((y) => y != null)).toFixed(1)},${H}Z`;
      let banda = "";
      if (fascia) {
        const idx = hi.map((y, i) => (y != null && lo[i] != null ? i : -1)).filter((i) => i >= 0);
        banda = `<path class="banda" d="M${idx.map((i) => `${X(i).toFixed(1)},${Y(hi[i]).toFixed(1)}`).join("L")}L${idx.reverse().map((i) => `${X(i).toFixed(1)},${Y(lo[i]).toFixed(1)}`).join("L")}Z"/>`;
      }
      // punti notevoli sui dati originali (non lisciati): massimo e, se chiesto, minimo
      const orig = fascia ? { max: v.max, min: v.min } : { max: serie, min: serie };
      const estremo = (a, f) => a.reduce((m, y, i) => (y != null && (m < 0 || f(y, a[m])) ? i : m), -1);
      const segna = (i, a, cls, et) => {
        if (i < 0) return "";
        const y = a[i], d = mese ? new Date(2001, mese - 1, 1 + i) : new Date(2001, 0, 1 + i), quando = d.toLocaleDateString(ctx.lang, { day: "numeric", month: "short" });
        const sul = cls === "min" && lo ? lo : cls === "max" && hi ? hi : med;  // il pallino sta sulla linea disegnata
        const sx = (X(i) / W) * 100, sy = (Y(sul[i] ?? a[i]) / H) * 100;
        return `<i class="dot ${cls}" style="left:${sx}%;top:${sy}%"></i><span class="lab ${cls}" style="left:${Math.min(80, Math.max(2, sx - 10))}%;top:${cls === "min" ? `calc(${sy}% + 12px)` : `calc(${sy}% - 30px)`}">${esc(et ? T(et, ctx.lang) + " " : "")}${esc(fmt(y, ctx.lang, b.decimali ?? 1))}${esc(b.unita || "")} · ${esc(quando)}</span>`;
      };
      const iMax = estremo(orig.max, (a, c) => a > c), iMin = b.minimo ? estremo(orig.min, (a, c) => a < c) : -1;
      const mesi = mese ? [1, 8, 15, 22, giorniP] : Array.from({ length: 12 }, (_, i) => new Date(2001, i, 1).toLocaleDateString(ctx.lang, { month: "narrow" }));
      return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
        <defs><linearGradient id="g${b.valore.replace(/\W/g, "")}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
        ${[0.25, 0.5, 0.75].map((f) => `<line class="griglia" x1="0" x2="${W}" y1="${H * f}" y2="${H * f}"/>`).join("")}
        <g class="rivela">${banda}${fascia ? "" : `<path class="area" d="${area}" fill="url(#g${b.valore.replace(/\W/g, "")})"/>`}
        <path class="linea" d="${linea(med)}"/></g></svg>
        ${segna(iMax, orig.max, "max", b.etichetta_max)}${segna(iMin, orig.min, "min", b.etichetta_min)}</div>
        <div class="mlab">${mesi.map((m) => `<span>${esc(m)}</span>`).join("")}</div>`;
    },
    anello: (b, ctx) => {
      let v = cerca(ctx, b.valore); if (typeof v !== "number") return "";
      v = Math.max(0, Math.min(100, v));
      return `<div class="ring"><svg viewBox="0 0 100 100"><circle class="bg" cx="50" cy="50" r="45"/><circle class="fg" cx="50" cy="50" r="45" style="--o:${(283 * (1 - v / 100)).toFixed(1)}"/></svg><div>${numeroHTML(v, 0, "big small")}<div class="unit">% ${testo(ctx, b.etichetta) || ""}</div></div></div>`;
    },
    barra: (b, ctx) => { const v = cerca(ctx, b.valore); return typeof v === "number" ? `<div class="hbar" style="--s:${Math.max(0, Math.min(1, v / (b.massimo || 100)))}"></div>` : ""; },
    aereo: () => `<div class="sky"><svg class="path" viewBox="0 0 340 90" preserveAspectRatio="none"><path d="M -20 80 Q 160 -20 360 60" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="2" stroke-dasharray="4 8"/></svg><div class="plane"><svg viewBox="0 0 24 24"><path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z" transform="rotate(90 12 12)"/></svg></div></div>`,
    pianta: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (!v || !v.aree) return "";
      ctx.pianta = v;
      return `<canvas class="plan"></canvas><div class="legend pop" ${ritardo(0, 1)}><span>${testo(ctx, b.poco) ?? ""}</span><i></i><span>${testo(ctx, b.tanto) ?? ""}</span></div>`;
    },
    personalita: (b, ctx) => {
      const v = cerca(ctx, b.valore); if (!v || !v.id) return "";
      const p = (b.personalita || {})[v.id]; if (!p) return "";
      ctx.locali.__persona = T(p.nome, ctx.lang);
      const tratti = (v.tratti || []).map((t) => (b.personalita[t] ? T(b.personalita[t].tratto || b.personalita[t].nome, ctx.lang) : null)).filter(Boolean);
      const d = testo(ctx, p.descrizione);
      return `<div class="persona pop" ${ritardo(0, 0.3)}>${esc(T(p.nome, ctx.lang))}</div>${d ? `<p class="pop" ${ritardo(0, 0.9)}>${d}</p>` : ""}${tratti.length ? `<div class="traits">${tratti.map((x, i) => `<span class="pop" ${ritardo(i, 1.3, 0.15)}>${esc(x)}</span>`).join("")}</div>` : ""}`;
    },
    riepilogo: (b, ctx) => {
      ctx.globali.__riepilogo = (b.voci || []).map((x) => [testoSemplice(ctx, x.etichetta), testoSemplice(ctx, x.testo), !!x.largo]).filter((x) => x[0] != null && x[1] != null);
      const voci = (b.voci || []).map((x) => { const l = testo(ctx, x.etichetta), t = testo(ctx, x.testo); return l == null || t == null ? "" : `<div class="${x.largo ? "full" : ""}"><div class="k">${l}</div><div class="val">${t}</div></div>`; }).filter(Boolean);
      return voci.length ? `<div class="summary pop" ${ritardo(0, 0.4)}>${voci.join("")}</div>` : "";
    },
    // confronto col periodo prima: legge <valore>_var e <valore>_prec (dati con "confronto": true)
    variazione: (b, ctx) => {
      const v = cerca(ctx, b.valore + "_var"); if (typeof v !== "number") return "";
      const meglio = b.meglio === "meno" ? v < 0 : b.meglio === "piu" ? v > 0 : null;
      const prima = U(ctx.lang, ctx.globali.mese ? "rispetto_mese" : "rispetto_anno", { anno: ctx.globali.anno - 1 });
      const cls = meglio === null ? "" : meglio ? "su" : "giu";
      return `<div class="var ${cls} pop" ${ritardo(0, 1)}>${v >= 0 ? "▲" : "▼"} ${esc(fmt(Math.abs(v), ctx.lang, 0))}% <span>${esc(prima)}</span></div>`;
    },
    condividi: (b, ctx) => `<button class="cta chiaro pop" data-azione="condividi" type="button" ${ritardo(0, 1.1)}>⤴ ${testo(ctx, b.testo) ?? "Share"}</button>`,
    riguarda: (b, ctx) => `<button class="cta pop" data-azione="riguarda" type="button" ${ritardo(0, 0.9)}>↺ ${testo(ctx, b.testo) ?? "↺"}</button>`,
    spazio: () => `<div style="flex:1"></div>`,
  };

  // in orizzontale (TV, PC) questi blocchi vanno nella colonna di destra, il testo a sinistra
  const DESTRA = new Set(["andamento", "tiles", "classifica", "automazioni", "mesi", "anello", "aereo", "pianta", "riepilogo"]);

  // ---------- stile ----------
  const CSS = `
:host{all:initial;position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;background:rgba(5,6,10,.92);
  font-family:"Inter",system-ui,"Segoe UI",sans-serif;color:#fff;--ink:#fff;--dim:rgba(255,255,255,.74);--chip:rgba(255,255,255,.14);--bar:rgba(255,255,255,.28);
  --display:"Unbounded","Arial Black",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
*{box-sizing:border-box}
.story{position:relative;height:min(100%,880px);aspect-ratio:9/16;max-width:100%;overflow:hidden;container-type:size;border-radius:22px;
  background:linear-gradient(160deg,var(--bgA),var(--bgB));box-shadow:0 30px 80px rgba(0,0,0,.6);user-select:none;-webkit-user-select:none;touch-action:manipulation}
@media (max-width:600px){.story{height:100%;border-radius:0}}
.blob{position:absolute;width:70%;aspect-ratio:1;border-radius:50%;filter:blur(40px);opacity:.7;mix-blend-mode:screen;transition:background 1s}
.b1{background:var(--c1);top:-15%;left:-20%;animation:d1 14s ease-in-out infinite alternate}
.b2{background:var(--c2);bottom:-20%;right:-25%;animation:d2 17s ease-in-out infinite alternate}
.b3{background:var(--c3);top:40%;left:30%;width:45%;animation:d3 11s ease-in-out infinite alternate}
@keyframes d1{to{transform:translate(35%,25%) scale(1.25)}}@keyframes d2{to{transform:translate(-30%,-35%) scale(.85)}}@keyframes d3{to{transform:translate(-45%,-20%) scale(1.4)}}
.icons{position:absolute;inset:0;pointer-events:none;z-index:1;overflow:hidden}
.icons svg{position:absolute;fill:none;stroke:#fff;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;opacity:0}
.icons .rise{animation:rise linear infinite}.icons .fall{animation:fall linear infinite}.icons .glow{animation:glow ease-in-out infinite}
@keyframes rise{0%{transform:translateY(0) rotate(-8deg);opacity:0}20%{opacity:.5}80%{opacity:.35}100%{transform:translateY(-120cqh) rotate(8deg);opacity:0}}
@keyframes fall{0%{transform:translateY(0);opacity:0}15%{opacity:.55}100%{transform:translateY(120cqh);opacity:0}}
@keyframes glow{0%,100%{opacity:0;transform:scale(.7)}50%{opacity:.55;transform:scale(1.1)}}
.top{position:absolute;top:0;left:0;right:0;padding:12px 14px 0;z-index:6;display:flex;flex-direction:column;gap:10px}
.bars{display:flex;gap:3px}.bars span{flex:1;height:3px;border-radius:2px;background:var(--bar);overflow:hidden}.bars i{display:block;height:100%;width:0;background:#fff}
.head{display:flex;align-items:center;justify-content:space-between;font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase}
.logo{display:flex;align-items:center;gap:8px}.logo b{width:22px;height:22px;border-radius:7px;background:#fff;color:#111;display:grid;place-items:center;font-family:var(--display);font-size:11px}
.btns{display:flex;gap:6px}.btns button{font:600 12px Inter,system-ui,sans-serif;color:#fff;background:var(--chip);border:0;border-radius:99px;padding:6px 10px;cursor:pointer}
.btns button:focus-visible,.cta:focus-visible{outline:2px solid #fff;outline-offset:2px}
.slide{position:absolute;inset:0;padding:92px 24px 36px;display:flex;flex-direction:column;justify-content:center;gap:14px;z-index:2}
.slide[hidden]{display:none}
.eyebrow{font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
h1,h2{font-family:var(--display);margin:0;line-height:1.04;text-wrap:balance}
h1{font-size:clamp(30px,10cqw,52px);font-weight:900}h2{font-size:clamp(21px,7cqw,32px);font-weight:700}
.big{font-family:var(--display);font-weight:900;font-size:clamp(50px,20cqw,104px);line-height:.9;font-variant-numeric:tabular-nums;letter-spacing:-.03em}
.big.small{font-size:40px}
.unit{font-family:var(--display);font-size:clamp(14px,4.6cqw,21px);font-weight:500;color:var(--dim)}
p{margin:0;font-size:15px;line-height:1.45;color:var(--dim);max-width:34ch}p strong{color:#fff}
.w{display:inline-block;opacity:0;transform:translateY(.5em) rotate(4deg)}.show .w{animation:wIn .55s cubic-bezier(.2,.9,.3,1.3) forwards}
@keyframes wIn{to{opacity:1;transform:none}}
.pop{opacity:0;transform:scale(.6)}.show .pop{animation:pop .7s cubic-bezier(.2,1.4,.4,1) forwards}@keyframes pop{to{opacity:1;transform:none}}
.in{opacity:0;transform:translateX(-30px)}.show .in{animation:sIn .5s cubic-bezier(.2,.9,.3,1.2) forwards}@keyframes sIn{to{opacity:1;transform:none}}
.rank{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px}
.rank li{display:grid;grid-template-columns:26px 1fr auto;align-items:center;gap:10px;padding:9px 12px;border-radius:12px;background:var(--chip)}
.rank .n{font-family:var(--display);font-weight:900;font-size:17px}.rank .v{font-variant-numeric:tabular-nums;font-weight:800}
.rank .name{font-weight:600;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.rank li:first-child{background:#fff;color:#111}
.rank small{display:block;font-size:11px;font-weight:600;opacity:.7;margin-top:1px}
.chart{position:relative;height:130px;margin:34px 0 24px}.chart svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.chart .griglia{stroke:rgba(255,255,255,.12);stroke-width:1;vector-effect:non-scaling-stroke}
.chart .linea{fill:none;stroke:#fff;stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}
.chart .banda{fill:rgba(255,255,255,.22)}
.chart .rivela{clip-path:inset(0 100% 0 0)}.show .chart .rivela{animation:rivela 2.2s .3s cubic-bezier(.4,.1,.2,1) forwards}
@keyframes rivela{to{clip-path:inset(0 0 0 0)}}
.chart .dot{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.25);opacity:0}
.chart .lab{position:absolute;white-space:nowrap;font-size:11px;font-weight:800;background:#fff;color:#111;border-radius:99px;padding:3px 8px;opacity:0}
.chart .min.dot{background:var(--c3)}
.show .chart .dot,.show .chart .lab{animation:pop .6s 2.4s cubic-bezier(.2,1.4,.4,1) forwards}
.autos{display:flex;flex-direction:column;gap:7px}
.auto{display:grid;grid-template-columns:34px 1fr auto;gap:10px;align-items:start;padding:10px 12px;border-radius:14px;background:var(--chip)}
.auto .ic{width:34px;height:34px;border-radius:10px;background:#fff;display:grid;place-items:center}
.auto .ic svg{width:20px;height:20px;fill:none;stroke:#111;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.auto .nm{font-weight:800;font-size:14px;line-height:1.2}.auto .ds{font-size:12px;color:var(--dim);line-height:1.35;margin-top:2px}
.auto .ct{font-family:var(--display);font-weight:700;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
.hbar{height:6px;border-radius:3px;background:#fff;transform-origin:left;transform:scaleX(0)}.show .hbar{animation:grow 1.2s .3s cubic-bezier(.2,.8,.2,1) forwards}
@keyframes grow{to{transform:scaleX(var(--s,1))}}
.months{display:flex;align-items:flex-end;gap:4px;height:110px}
.months div{flex:1;background:#fff;border-radius:4px 4px 0 0;opacity:.45;transform-origin:bottom;transform:scaleY(0)}.months div.hi{opacity:1}
.show .months div{animation:gy .8s cubic-bezier(.2,.9,.3,1.2) forwards}@keyframes gy{to{transform:scaleY(1)}}
.mlab{display:flex;justify-content:space-between;font-size:11px;color:var(--dim);text-transform:uppercase}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.tile{background:var(--chip);border-radius:16px;padding:12px 14px;display:flex;flex-direction:column;gap:3px;min-width:0}
.tile .t{font-family:var(--display);font-size:22px;font-weight:900;font-variant-numeric:tabular-nums;line-height:1.1;overflow-wrap:anywhere}
.tile .l{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.1em;font-weight:600}
.ring{display:flex;align-items:center;gap:16px}.ring svg{width:104px;height:104px;flex:none;transform:rotate(-90deg)}
.ring circle{fill:none;stroke-width:12}.ring .bg{stroke:var(--chip)}.ring .fg{stroke:#fff;stroke-linecap:round;stroke-dasharray:283;stroke-dashoffset:283}
.show .ring .fg{animation:ringf 1.6s .3s cubic-bezier(.2,.8,.2,1) forwards}@keyframes ringf{to{stroke-dashoffset:var(--o)}}
.sky{position:relative;height:90px}.sky svg.path{position:absolute;inset:0;width:100%;height:100%}
.sky .plane{position:absolute;width:34px;height:34px;offset-path:path("M -20 80 Q 160 -20 360 60");offset-rotate:auto;offset-distance:0%}
.show .sky .plane{animation:fly 4.5s .3s ease-in-out infinite}@keyframes fly{to{offset-distance:100%}}.sky .plane svg{width:100%;height:100%;fill:#fff}
.persona{font-family:var(--display);font-size:clamp(36px,12.5cqw,62px);font-weight:900;line-height:.95;background:linear-gradient(90deg,#fff,var(--c3),#fff);background-size:200%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shine 3s linear infinite}
@keyframes shine{to{background-position:-200% 0}}
.traits{display:flex;flex-wrap:wrap;gap:6px}.traits span{background:var(--chip);border-radius:99px;padding:6px 11px;font-size:12px;font-weight:600}
.summary{background:rgba(0,0,0,.28);border-radius:20px;padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:12px}.summary .full{grid-column:1/-1}
.summary .k{font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);font-weight:600}
.summary .val{font-family:var(--display);font-weight:700;font-size:15px;line-height:1.15;overflow-wrap:anywhere}
.var{align-self:flex-start;font:800 13px Inter,system-ui,sans-serif;background:var(--chip);border-radius:99px;padding:6px 12px}
.var span{font-weight:600;opacity:.8}.var.su{background:#c9ffe2;color:#0b3d24}.var.giu{background:#ffd6d6;color:#5a0b0b}
.ai{font-size:14px;font-style:italic;color:#fff;background:rgba(0,0,0,.22);border-radius:14px;padding:10px 12px;max-width:36ch}
.cta.chiaro{background:rgba(255,255,255,.18);color:#fff}a.cta{text-decoration:none}
.azioni{display:flex;gap:10px;flex-wrap:wrap}
.foglio{position:absolute;inset:0;z-index:20;background:rgba(5,6,10,.94);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:70px 20px 24px;overflow:auto}
.foglio img{max-height:72%;max-width:100%;border-radius:14px;box-shadow:0 20px 50px rgba(0,0,0,.6)}
.foglio ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;max-width:44ch;font-size:13px;line-height:1.4}
.foglio li{background:var(--chip);border-radius:10px;padding:8px 10px}.foglio h3{font-family:var(--display);margin:0;font-size:18px}
.cta{align-self:flex-start;font:800 13px Inter,system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#111;background:#fff;border:0;border-radius:99px;padding:13px 22px;cursor:pointer;position:relative;z-index:7}
.plan{width:100%;flex:1;min-height:0;max-height:52cqh}
.legend{display:flex;align-items:center;gap:8px;font-size:11px;color:var(--dim)}.legend i{flex:1;height:6px;border-radius:3px;background:linear-gradient(90deg,#14204a,#00e5ff,#ff2fd1,#fff)}
.note{position:absolute;bottom:10px;left:0;right:0;text-align:center;font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);z-index:6;pointer-events:none}
.zone{position:absolute;top:80px;bottom:0;z-index:5;cursor:pointer}.zl{left:0;width:33%}.zr{right:0;width:67%}
.fx{position:absolute;inset:0;width:100%;height:100%;z-index:4;pointer-events:none}
.msg{position:relative;z-index:3;padding:32px;text-align:center;max-width:32ch;line-height:1.5}
.col{display:contents}.blk{display:flex;flex-direction:column;gap:14px;min-width:0}
@media (min-aspect-ratio:5/4){
 .story{aspect-ratio:auto;width:100%;height:100%;max-height:none;border-radius:0}
 .slide{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:6cqw;row-gap:2.2cqh;align-content:center;padding:13cqh 7cqw 8cqh}
 .slide:not(:has(.R)){grid-template-columns:minmax(0,1fr);max-width:62cqw}
 .col{display:flex;flex-direction:column;gap:3cqh;min-width:0;justify-content:center}.blk{gap:2.2cqh}
 h1{font-size:clamp(30px,6cqw,96px)}h2{font-size:clamp(22px,3.6cqw,60px)}
 .big{font-size:clamp(50px,10cqw,190px)}.unit{font-size:clamp(14px,1.9cqw,32px)}
 p{font-size:clamp(15px,1.7cqw,28px);max-width:40ch}.eyebrow{font-size:clamp(12px,1.1cqw,18px)}
 .tile .t{font-size:clamp(22px,2.6cqw,44px)}.tile .l{font-size:clamp(11px,.9cqw,15px)}
 .rank li{padding:1.3cqh 1.2cqw;font-size:clamp(14px,1.3cqw,22px)}.auto .nm{font-size:clamp(14px,1.2cqw,20px)}.auto .ds{font-size:clamp(12px,1cqw,17px)}
 .months{height:40cqh}.chart{height:38cqh}.chart .lab{font-size:clamp(11px,1cqw,16px)}.rank small{font-size:clamp(11px,.9cqw,15px)}.plan{max-height:70cqh;height:70cqh}.sky{height:30cqh}.ring svg{width:22cqh;height:22cqh}
 .summary{gap:2.4cqh 2cqw;padding:3cqh 2cqw}.summary .val{font-size:clamp(15px,1.6cqw,26px)}
 .top{padding:2cqh 3cqw 0}.zone{top:12cqh}
}
@media (prefers-reduced-motion:reduce){.blob,.persona,.icons svg,.sky .plane{animation:none!important}
 .w,.pop,.in,.hbar,.months div,.ring .fg,.chart *,.chart .rivela,.var{animation-duration:.01s!important;animation-delay:0s!important}}`;

  // font inclusi nell'integrazione (OFL), serviti da Home Assistant: nessuna richiesta a servizi esterni
  const LATIN_EXT = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF";
  const LATIN = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD";
  function caricaFont() {
    if (document.getElementById("home-wrapped-font")) return;
    const base = window.HOME_WRAPPED_FONTS || "/home_wrapped/fonts/";
    const ff = (nome, file, peso) => ["latin-ext", "latin"].map((s) =>
      `@font-face{font-family:"${nome}";font-style:normal;font-display:swap;font-weight:${peso};src:url("${base}${file}-${s}.woff2") format("woff2");unicode-range:${s === "latin" ? LATIN : LATIN_EXT}}`).join("");
    const st = document.createElement("style"); st.id = "home-wrapped-font";
    st.textContent = ff("Inter", "inter", "100 900") + ff("Unbounded", "unbounded", "200 900");
    document.head.appendChild(st);
  }

  // ---------- il lettore delle storie ----------
  class HomeWrappedPlayer extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: "open" }); this.idx = 0; this.trascorso = 0; this.pausa = false; }

    apri({ pagine, valori, anno, dal, lang, chiudibile = true, nota = "", ciclo = false, alChiudi = null,
           mese = null, frasi = {}, diagnosi = {}, musica = "sintetizzata" }) {
      caricaFont();
      this.lang = lang; this.anno = anno; this.chiudibile = chiudibile; this.ciclo = ciclo; this.alChiudi = alChiudi;
      this.mese = mese; this.diagnosi = diagnosi; this.musica = musica;
      const nomeMese = mese ? new Date(2001, mese - 1, 1).toLocaleDateString(lang, { month: "long" }) : "";
      const periodo = mese ? `${nomeMese} ${anno}` : String(anno);
      const nel = U(lang, mese ? "nel_mese" : "nel_anno", { periodo });
      const globali = { ...valori, anno, mese, periodo, nel_periodo: nel, dal: dal ? dal.slice(5, 7) + dal.slice(8, 10) : null };
      this.globali = globali;
      if (dal && +dal.slice(0, 4) === anno && dal.slice(5, 10) !== "01-01") globali.dal_parziale = globali.dal;
      this.pagine = []; this.saltate = [];
      const vuoto = (v) => v == null || v === 0 || (Array.isArray(v) && !v.length);
      for (const p of pagine) {
        const locali = { ...(valori[p.id] || {}) };
        const manca = (p.richiede || []).filter((k) => vuoto(cerca({ locali, globali }, k)));
        const unoAlmeno = p.richiede_uno ? p.richiede_uno.some((k) => !vuoto(cerca({ locali, globali }, k))) : true;
        if (manca.length || !unoAlmeno) { this.saltate.push(p); continue; }
        const ctx = { lang, locali, globali };
        const col = { L: "", R: "" };
        (p.blocchi || []).forEach((b, i) => {
          let h = "";
          try { h = (BLOCCHI[b.tipo] || (() => ""))(b, ctx); } catch (e) { console.warn("home-wrapped", p.id, b.tipo, e); }
          if (h) col[DESTRA.has(b.tipo) ? "R" : "L"] += `<div class="blk" style="order:${i}">${h}</div>`;
        });
        if (frasi[p.id] && (col.L || col.R)) col.L += `<div class="blk" style="order:900"><p class="ai pop" ${ritardo(0, 2.2)}>✨ ${esc(frasi[p.id])}</p></div>`;
        // in verticale le colonne "spariscono" (display:contents) e "order" rimette i blocchi nell'ordine scritto
        const html = col.L || col.R ? `<div class="col L">${col.L}</div>${col.R ? `<div class="col R">${col.R}</div>` : ""}` : "";
        if (!html.trim()) { this.saltate.push(p); continue; }
        const pal = (p.palette || []).length === 5 && p.palette.every((c) => COLORE.test(c)) ? p.palette : PAL_BASE;
        this.pagine.push({ p, html, pal, pianta: ctx.pianta, icone: (p.icone || []).filter((x) => IC[x] || ["rise", "fall", "glow"].includes(x)) });
        if (ctx.locali.__persona) globali.__persona = ctx.locali.__persona;
      }
      const s = this.shadowRoot;
      s.innerHTML = `<style>${CSS}</style><div class="story" role="dialog" aria-label="Home Wrapped ${esc(anno)}">
        <div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div><div class="icons"></div><canvas class="fx"></canvas>
        <div class="top"><div class="bars">${this.pagine.map(() => "<span><i></i></span>").join("")}</div>
        <div class="head"><div class="logo"><b>H</b><span>Home Wrapped · ${esc(periodo)}</span></div><div class="btns">
        ${musica !== "nessuna" ? `<button type="button" data-azione="musica" aria-label="music" aria-pressed="false">♪</button>` : ""}
        <button type="button" data-azione="info" aria-label="info">i</button>
        <button type="button" data-azione="pausa" aria-label="pause">❚❚</button>${chiudibile ? `<button type="button" data-azione="chiudi" aria-label="close">✕</button>` : ""}</div></div></div>
        <div class="zone zl" data-dir="-1"></div><div class="zone zr" data-dir="1"></div>
        ${this.pagine.map((x, i) => `<section class="slide"${i ? " hidden" : ""}>${x.html}</section>`).join("")}
        ${nota ? `<div class="note">${esc(nota)}</div>` : ""}</div>`;
      if (!this.pagine.length) s.querySelector(".story").insertAdjacentHTML("beforeend", `<div class="slide"><div class="msg">${UH(lang, "pochi_dati")}</div></div>`);
      this._comandi();
      this.vai(0);
      this.t0 = performance.now();
      this._raf = requestAnimationFrame((t) => this._tick(t));
    }

    _comandi() {
      const s = this.shadowRoot;
      let timer, tenuto = false;
      s.querySelectorAll(".zone").forEach((z) => {
        z.addEventListener("pointerdown", () => { tenuto = false; timer = setTimeout(() => { tenuto = true; this.pausa = true; }, 220); });
        z.addEventListener("pointerup", () => { clearTimeout(timer); if (tenuto) { this.pausa = false; return; } this.vai(this.idx + +z.dataset.dir); });
        z.addEventListener("pointerleave", () => { clearTimeout(timer); if (tenuto) { tenuto = false; this.pausa = false; } });
      });
      s.addEventListener("click", (e) => {
        const a = e.target.closest("[data-azione]")?.dataset.azione;
        if (a === "chiudi") this.chiudi();
        else if (a === "pausa") { this.pausa = !this.pausa; e.target.textContent = this.pausa ? "▶" : "❚❚"; }
        else if (a === "riguarda") this.vai(0);
        else if (a === "condividi") this.condividi();
        else if (a === "musica") { const on = this.musicaOnOff(); e.target.closest("button").setAttribute("aria-pressed", on); }
        else if (a === "info") this.info();
        else if (a === "chiudi-foglio") { e.target.closest(".foglio").remove(); this.pausa = false; }
      });
      this._tasti = (e) => {
        if (e.key === "ArrowRight") this.vai(this.idx + 1);
        else if (e.key === "ArrowLeft") this.vai(this.idx - 1);
        else if (e.key === " ") { e.preventDefault(); this.pausa = !this.pausa; }
        else if (e.key === "Escape" && this.chiudibile) this.chiudi();
      };
      window.addEventListener("keydown", this._tasti);
    }

    disconnectedCallback() { cancelAnimationFrame(this._raf); cancelAnimationFrame(this._rafPianta); window.removeEventListener("keydown", this._tasti); this._audio?.close(); }

    // frasi dell'AI arrivate dopo l'apertura: si aggiungono alle storie gia' costruite
    aggiungiFrasi(frasi) {
      const sezioni = this.shadowRoot.querySelectorAll("section.slide");
      this.pagine.forEach((pg, i) => {
        const f = frasi?.[pg.p.id], col = sezioni[i]?.querySelector(".col.L");
        if (!f || !col || col.querySelector(".ai")) return;
        col.insertAdjacentHTML("beforeend", `<div class="blk" style="order:900"><p class="ai pop">✨ ${esc(f)}</p></div>`);
      });
    }

    _foglio(html) {
      this.pausa = true;
      this.shadowRoot.querySelector(".foglio")?.remove();
      this.shadowRoot.querySelector(".story").insertAdjacentHTML("beforeend", `<div class="foglio" role="dialog">${html}<button class="cta" type="button" data-azione="chiudi-foglio">${UH(this.lang, "chiudi")}</button></div>`);
    }

    // ⓘ: quali storie mancano e perche'
    info() {
      const L = this.lang, righe = this.saltate.map((p) => {
        const d = this.diagnosi?.[p.id], fonti = d ? Object.values(d.fonti || {}).reduce((a, b) => a + b, 0) : null;
        const motivo = fonti === null ? "" : U(L, fonti === 0 ? "nessuna_entita" : "entita_senza_dati", { n: fonti });
        return `<li>✗ <strong>${esc(T(p.nome, this.lang) || p.id)}</strong>${motivo ? ` – ${esc(motivo)}` : ""}</li>`;
      });
      const dal = this.globali.dal_parziale ? `<p>${UH(L, "conteggi_dal", { data: data(this.globali.dal_parziale, L) })}</p>` : "";
      this._foglio(`<h3>${UH(L, "trovato")}</h3><p>${UH(L, "storie_mostrate", { n: this.pagine.length })}</p>${dal}
        ${righe.length ? `<p>${UH(L, "nascoste")}</p><ul>${righe.join("")}</ul>` : ""}
        <p>${UH(L, "cambia_fonti")}</p>`);
    }

    // immagine 1080x1920 della scheda riassuntiva, da condividere o salvare
    async condividi() {
      const W = 1080, H = 1920, c = document.createElement("canvas"); c.width = W; c.height = H;
      const g = c.getContext("2d"), pal = this.pagine[this.idx]?.pal || PAL_BASE;
      try { await document.fonts?.load("900 80px Unbounded"); } catch (e) { /* font di riserva */ }
      const sf = g.createLinearGradient(0, 0, W, H); sf.addColorStop(0, pal[0]); sf.addColorStop(1, pal[1]); g.fillStyle = sf; g.fillRect(0, 0, W, H);
      [[pal[2], 150, 250, 520], [pal[3], 950, 1600, 620], [pal[4], 700, 900, 360]].forEach(([col, x, y, r]) => {
        const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, col + "cc"); rg.addColorStop(1, col + "00"); g.fillStyle = rg; g.fillRect(0, 0, W, H); });
      const disp = '"Unbounded","Arial Black",sans-serif', corpo = 'Inter,system-ui,sans-serif';
      g.fillStyle = "#fff"; g.font = `800 34px ${corpo}`; g.fillText("HOME WRAPPED", 90, 150);
      g.font = `900 120px ${disp}`; g.fillText(this.globali.periodo, 90, 300);
      // prima la disposizione (per sapere quanto e' alto il riquadro), poi il disegno
      const posti = []; let y = 0, col = 0;
      for (const [k, v, largo] of this.globali.__riepilogo || []) {
        if (!largo && col === 1) { posti.push([k, v, 110 + 440, y - 170, 400, false]); col = 0; continue; }
        posti.push([k, v, 110, y, largo ? 860 : 400, largo]); y += 170; col = largo ? 0 : 1;
      }
      const alto = Math.min(1340, y + 60), y0 = Math.max(400, (H - alto) / 2 + 60);
      g.fillStyle = "rgba(0,0,0,.28)"; g.beginPath(); g.roundRect(60, y0 - 30, W - 120, alto, 48); g.fill();
      for (const [k, v, x, yy, w, largo] of posti) {
        if (yy + 140 > alto) break;
        g.fillStyle = "rgba(255,255,255,.75)"; g.font = `700 28px ${corpo}`; g.fillText(k.toUpperCase(), x, y0 + yy + 50, w);
        g.fillStyle = "#fff"; g.font = `800 ${largo ? 64 : 54}px ${disp}`; g.fillText(v, x, y0 + yy + 122, w);
      }
      g.fillStyle = "rgba(255,255,255,.7)"; g.font = `600 28px ${corpo}`; g.fillText(U(this.lang, "mio_anno"), 90, H - 90, W - 180);
      const blob = await new Promise((r) => c.toBlob(r, "image/png"));
      const nome = `home-wrapped-${this.globali.periodo.replace(/\s+/g, "-")}.png`;
      try {
        const f = new File([blob], nome, { type: "image/png" });
        if (navigator.canShare?.({ files: [f] })) { await navigator.share({ files: [f], title: "Home Wrapped" }); return; }
      } catch (e) { if (e?.name === "AbortError") return; }
      const url = URL.createObjectURL(blob);
      this._foglio(`<img src="${url}" alt="Home Wrapped"><p>${UH(this.lang, "salva_img")}</p><a class="cta chiaro" href="${url}" download="${esc(nome)}">${UH(this.lang, "scarica")}</a>`);
    }

    // musica sintetizzata (niente file, niente diritti): accordi morbidi + arpeggio leggero, parte solo col tocco
    musicaOnOff() {
      if (this._audio) { this._audio.close(); this._audio = null; return false; }
      const A = new (window.AudioContext || window.webkitAudioContext)(); this._audio = A;
      const master = A.createGain(); master.gain.value = 0; master.connect(A.destination);
      master.gain.linearRampToValueAtTime(0.18, A.currentTime + 2);
      const filtro = A.createBiquadFilter(); filtro.type = "lowpass"; filtro.frequency.value = 1400; filtro.connect(master);
      const eco = A.createDelay(); eco.delayTime.value = 0.36; const fb = A.createGain(); fb.gain.value = 0.32;
      eco.connect(fb); fb.connect(eco); eco.connect(filtro);
      const accordi = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 52, 55, 60], [55, 59, 62, 67]]; // Am F C G
      const hz = (m) => 440 * Math.pow(2, (m - 69) / 12), batt = 60 / 92;
      const nota = (m, t, dur, vol, tipo = "triangle") => {
        const o = A.createOscillator(), v = A.createGain(); o.type = tipo; o.frequency.value = hz(m);
        v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(vol, t + 0.04); v.gain.exponentialRampToValueAtTime(0.0008, t + dur);
        o.connect(v); v.connect(filtro); v.connect(eco); o.start(t); o.stop(t + dur + 0.1);
      };
      let t0 = A.currentTime + 0.1, giro = 0;
      const programma = () => {
        if (this._audio !== A) return;
        while (t0 < A.currentTime + 4) {
          const acc = accordi[giro % 4];
          acc.forEach((m) => nota(m, t0, batt * 4, 0.05, "sine"));
          nota(acc[0] - 12, t0, batt * 4, 0.09, "sine");
          for (let k = 0; k < 8; k++) nota(acc[(k * 3) % 4] + 12, t0 + k * batt / 2, batt * 0.9, 0.035);
          t0 += batt * 4; giro++;
        }
        setTimeout(programma, 1000);
      };
      programma();
      return true;
    }
    chiudi() { const f = this.alChiudi; this.remove(); if (f) f(); }

    vai(i) {
      const s = this.shadowRoot, els = [...s.querySelectorAll("section.slide")];
      if (!els.length) return;
      i = Math.max(0, Math.min(els.length - 1, i)); this.idx = i; this.trascorso = 0;
      els.forEach((el, k) => { el.hidden = k !== i; el.classList.remove("show"); });
      void els[i].offsetWidth; els[i].classList.add("show");
      els[i].querySelectorAll("[data-to]").forEach((el) => this._conta(el));
      const pg = this.pagine[i], st = s.querySelector(".story").style;
      ["--bgA", "--bgB", "--c1", "--c2", "--c3"].forEach((k, j) => st.setProperty(k, pg.pal[j]));
      s.querySelectorAll(".bars i").forEach((b, k) => (b.style.width = k < i ? "100%" : "0"));
      this._icone(pg.icone);
      cancelAnimationFrame(this._rafPianta);
      if (pg.pianta) this._pianta(els[i].querySelector(".plan"), pg.pianta);
      if (pg.p.coriandoli) this._coriandoli(pg.pal);
    }

    _tick(t) {
      if (!this.pausa) this.trascorso += t - this.t0; this.t0 = t;
      const pg = this.pagine[this.idx];
      if (pg) {
        const dur = (pg.p.durata || 7) * 1000, b = this.shadowRoot.querySelectorAll(".bars i")[this.idx];
        if (b) b.style.width = Math.min(100, (this.trascorso / dur) * 100) + "%";
        if (this.trascorso >= dur) { if (this.idx < this.pagine.length - 1) this.vai(this.idx + 1); else if (this.ciclo) this.vai(0); }
      }
      this._raf = requestAnimationFrame((x) => this._tick(x));
    }

    _conta(el) {
      const to = +el.dataset.to, d = +el.dataset.dec || 0, st = performance.now();
      if (RM()) { el.textContent = fmt(to, this.lang, d); return; }
      const f = (now) => { const p = Math.min(1, (now - st) / 1600), e = 1 - Math.pow(1 - p, 4); el.textContent = fmt(to * e, this.lang, d); if (p < 1) requestAnimationFrame(f); };
      requestAnimationFrame(f);
    }

    _icone(lista) {
      const box = this.shadowRoot.querySelector(".icons"); box.innerHTML = "";
      if (RM() || !lista.length) return;
      const nomi = lista.filter((x) => IC[x]), modo = lista.find((x) => ["rise", "fall", "glow"].includes(x)) || "rise";
      if (!nomi.length) return;
      for (let k = 0; k < 12; k++) {
        const nome = nomi[k % 3 === 2 && nomi[1] ? 1 : 0];
        box.insertAdjacentHTML("beforeend", svg(nome, modo));
        const s = box.lastElementChild, size = 18 + Math.random() * 34, dur = modo === "glow" ? 3 + Math.random() * 3 : 7 + Math.random() * 7;
        Object.assign(s.style, { width: size + "px", height: size + "px", left: Math.random() * 92 + "%",
          top: modo === "rise" ? "105%" : modo === "fall" ? "-10%" : 8 + Math.random() * 84 + "%",
          animationDuration: dur + "s", animationDelay: -Math.random() * dur + "s" });
      }
    }

    // casa al neon: un blocco per area, impilati per piano (livello del piano in HA)
    _pianta(cv, dati) {
      if (!cv) return;
      const ore = Object.fromEntries(dati.aree.map((a) => [a.id, a.ore]));
      const nomi = Object.fromEntries(dati.aree.map((a) => [a.id, a.nome]));
      const aree = dati.aree.filter((a) => a.ore > 0).sort((a, b) => b.ore - a.ore).slice(0, 25);
      const piani = [...new Set(aree.map((a) => a.piano ?? 0))].sort((a, b) => a - b);
      const lato = Math.ceil(Math.sqrt(Math.max(...piani.map((p) => aree.filter((a) => (a.piano ?? 0) === p).length), 1)));
      const stanze = piani.flatMap((p, k) => aree.filter((a) => (a.piano ?? 0) === p).map((a, i) => {
        const x = (i % lato) * 4.4, y = Math.floor(i / lato) * 4.4;
        return { area: a.id, z: k * 4.2, punti: [[x, y], [x + 3.6, y], [x + 3.6, y + 3.6], [x, y + 3.6]] };
      }));
      if (!stanze.length) return;
      const max = Math.max(1, ...Object.values(ore));
      const top = [...dati.aree].sort((a, b) => b.ore - a.ore).slice(0, 3).map((a) => a.id);
      let cx = 0, cy = 0, n = 0, mx = 0;
      stanze.forEach((s) => s.punti.forEach(([x, y]) => { cx += x; cy += y; n++; }));
      cx /= n; cy /= n;
      stanze.forEach((s) => s.punti.forEach(([x, y]) => { mx = Math.max(mx, Math.hypot(x - cx, y - cy)); }));
      const ctx = cv.getContext("2d"), dpr = devicePixelRatio || 1, r = cv.getBoundingClientRect();
      cv.width = r.width * dpr; cv.height = r.height * dpr;
      const colore = (v) => { const st = [[20, 32, 74], [0, 229, 255], [255, 47, 209], [255, 255, 255]], x = v * 3, a = Math.min(2, Math.floor(x)), f = x - a; return st[a].map((q, j) => Math.round(q + (st[a + 1][j] - q) * f)); };
      const inizio = performance.now(), ordinate = [...stanze].sort((a, b) => a.z - b.z);
      const frame = (now) => {
        const t = Math.max(0, now - inizio) / 1000, /* il primo fotogramma puo' avere un orario precedente a inizio */ ang = -0.6 + (RM() ? 0 : t * 0.25), cresci = RM() ? 1 : Math.min(1, t / 1.6);
        const W = cv.width, H = cv.height, sc = Math.min(W, H * 1.6) / (mx * 2.3);
        ctx.clearRect(0, 0, W, H);
        const proj = (x, y, z) => { const dx = x - cx, dy = y - cy, rx = dx * Math.cos(ang) - dy * Math.sin(ang), ry = dx * Math.sin(ang) + dy * Math.cos(ang); return [W / 2 + rx * sc, H * 0.6 + ry * sc * 0.5 - z * sc * 0.9]; };
        for (const s of ordinate) {
          const v = (ore[s.area] || 0) / max, z = s.z * cresci, h = 2.6 * v * cresci * 0.9 + 0.05;
          const pulsa = top.includes(s.area) ? 0.5 + 0.5 * Math.sin(t * 3 + top.indexOf(s.area)) : 0;
          const [r1, g1, b1] = colore(Math.min(1, v * cresci));
          const base = s.punti.map(([x, y]) => proj(x, y, z)), tetto = s.punti.map(([x, y]) => proj(x, y, z + h));
          for (let k = 0; k < base.length; k++) {
            const a = base[k], b = base[(k + 1) % base.length], c = tetto[(k + 1) % base.length], d = tetto[k];
            ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
            ctx.fillStyle = `rgba(${r1},${g1},${b1},${0.08 + v * 0.25})`; ctx.fill();
          }
          ctx.beginPath(); tetto.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath();
          ctx.fillStyle = `rgba(${r1},${g1},${b1},${0.15 + v * 0.55 + pulsa * 0.2})`; ctx.fill();
          ctx.shadowColor = `rgb(${r1},${g1},${b1})`; ctx.shadowBlur = (6 + v * 22 + pulsa * 16) * dpr;
          ctx.strokeStyle = `rgba(${Math.max(r1, 80)},${Math.max(g1, 200)},255,.9)`; ctx.lineWidth = 1.2 * dpr; ctx.stroke(); ctx.shadowBlur = 0;
          if (top.includes(s.area) && cresci >= 1 && nomi[s.area]) {
            const c = tetto.reduce((q, p) => [q[0] + p[0] / tetto.length, q[1] + p[1] / tetto.length], [0, 0]);
            ctx.font = `800 ${11 * dpr}px Inter, sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = "#fff"; ctx.shadowColor = "#000"; ctx.shadowBlur = 6 * dpr;
            ctx.fillText(`${top.indexOf(s.area) + 1}. ${nomi[s.area]}`, c[0], c[1] - 6 * dpr); ctx.shadowBlur = 0; // fillText: testo, non HTML
          }
        }
        this._rafPianta = requestAnimationFrame(frame);
      };
      this._rafPianta = requestAnimationFrame(frame);
    }

    _coriandoli(pal) {
      if (RM()) return;
      const cv = this.shadowRoot.querySelector(".fx"), c = cv.getContext("2d"), r = cv.getBoundingClientRect(), d = devicePixelRatio || 1;
      cv.width = r.width * d; cv.height = r.height * d;
      const cols = [...pal.slice(2), "#ffffff"];
      const P = Array.from({ length: 150 }, () => ({ x: cv.width / 2, y: cv.height * 0.45, vx: (Math.random() - 0.5) * 18 * d, vy: (-Math.random() * 16 - 4) * d, s: (4 + Math.random() * 6) * d, r: Math.random() * 6, vr: (Math.random() - 0.5) * 0.3, c: cols[(Math.random() * cols.length) | 0] }));
      let n = 0;
      const f = () => { c.clearRect(0, 0, cv.width, cv.height);
        P.forEach((p) => { p.vy += 0.45 * d; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.r += p.vr; c.save(); c.translate(p.x, p.y); c.rotate(p.r); c.fillStyle = p.c; c.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2); c.restore(); });
        if (++n < 170) requestAnimationFrame(f); else c.clearRect(0, 0, cv.width, cv.height); };
      requestAnimationFrame(f);
    }
  }
  customElements.define("home-wrapped-player", HomeWrappedPlayer);

  // ---------- apertura comune a card e pannello ----------
  // chiede i dati al websocket (autenticato), apre il lettore e, se le frasi dell'AI sono in preparazione,
  // le richiede dopo 40 s e le aggiunge alle storie gia' aperte
  async function avviaPlayer(hass, contenitore, { anno, mese = null, lang, extra = [], ...opz }) {
    const chiedi = () => hass.callWS({ type: "home_wrapped/dati", anno, ...(mese ? { mese } : {}), lingua: lang, pagine_extra: extra });
    const r = await chiedi();
    const p = document.createElement("home-wrapped-player");
    contenitore.appendChild(p);
    p.apri({ pagine: r.pagine, valori: r.valori, anno: r.anno, mese: r.mese, dal: r.dal, lang, frasi: r.frasi,
      diagnosi: r.diagnosi, musica: r.musica, ...opz });
    if (r.frasi_attese) setTimeout(async () => { if (!p.isConnected) return; try { p.aggiungiFrasi((await chiedi()).frasi); } catch (e) { /* niente frasi */ } }, 40000);
    return p;
  }

  // ---------- la card nella dashboard ----------
  class HomeWrappedCard extends HTMLElement {
    setConfig(config) { this.config = config || {}; this._disegna(); }
    set hass(h) { const prima = this._hass; this._hass = h; if (!prima) this._disegna(); }
    getCardSize() { return 2; }
    static getStubConfig() { return {}; }
    get lang() { return linguaDi(this._hass); }
    get anno() { const a = +this.config?.anno; if (a) return a; const d = new Date(); return d.getMonth() === 0 && d.getDate() <= 15 ? d.getFullYear() - 1 : d.getFullYear(); }

    _disegna() {
      if (!this.config) return;
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      caricaFont();
      const m = this.config.mese === "precedente" ? ((new Date().getMonth() + 11) % 12) + 1 : +this.config.mese || null;
      const nomeM = m ? new Date(2001, m - 1, 1).toLocaleDateString(this.lang, { month: "long" }) : "";
      const titolo = this.config.titolo || U(this.lang, m ? "titolo_mese" : "titolo_anno", { mese: nomeM, anno: this.anno });
      this.shadowRoot.innerHTML = `<style>
        :host{display:block}
        button{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:14px;width:100%;padding:18px 20px;border-radius:var(--ha-card-border-radius,16px);cursor:pointer;color:#fff;
          background:linear-gradient(120deg,#2a0f55,#121a3a 40%,#0e3b2e);background-size:200% 200%;animation:muovi 8s ease-in-out infinite alternate;position:relative;overflow:hidden}
        button:focus-visible{outline:2px solid #fff;outline-offset:2px}
        button::after{content:"";position:absolute;width:140px;height:140px;border-radius:50%;right:-30px;top:-40px;background:#1db0ff;filter:blur(40px);opacity:.6}
        @keyframes muovi{to{background-position:100% 100%}}
        .ico{width:44px;height:44px;border-radius:12px;background:#fff;color:#111;display:grid;place-items:center;font:900 18px "Unbounded","Arial Black",sans-serif;flex:none;position:relative;z-index:1}
        .t{font:800 17px "Unbounded","Arial Black",sans-serif;line-height:1.15;position:relative;z-index:1}
        .s{font:500 13px Inter,system-ui,sans-serif;opacity:.75;margin-top:3px;position:relative;z-index:1}
        .err{font:500 12px Inter,system-ui,sans-serif;color:#ffb3b3;margin-top:4px}
        @media (prefers-reduced-motion:reduce){button{animation:none}}</style>
        <button type="button"><span class="ico">H</span><span><div class="t">${esc(titolo)}</div><div class="s">${UH(this.lang, "tocca")}</div><div class="err" hidden></div></span></button>`;
      this.shadowRoot.querySelector("button").onclick = () => this.apri();
    }

    // senza pagine extra nello YAML porta alla copertina /home-wrapped (scelta anno / mese); con pagine extra
    // (che esistono solo in questa card) apre le storie direttamente sopra la dashboard
    async apri() {
      const err = this.shadowRoot.querySelector(".err");
      err.hidden = true;
      const mese = this.config.mese === "precedente" ? ((new Date().getMonth() + 11) % 12) + 1 : +this.config.mese || null;
      const anno = mese && this.config.mese === "precedente" && new Date().getMonth() === 0 ? new Date().getFullYear() - 1 : this.anno;
      if (!(this.config.pagine || []).length) {
        const q = this.config.mese || this.config.anno ? `?anno=${anno}${mese ? `&mese=${mese}` : ""}` : "";
        history.pushState(null, "", `/home-wrapped${q}`);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
        return;
      }
      try {
        await avviaPlayer(this._hass, document.body, { anno, mese, lang: this.lang, extra: this.config.pagine });
      } catch (e) {
        err.textContent = U(this.lang, "errore_dati", { errore: e?.message || e?.code || e });
        err.hidden = false;
      }
    }
  }
  customElements.define("home-wrapped-card", HomeWrappedCard);

  // ---------- pannello /home-wrapped: si apre a schermo intero (barra laterale, link della notifica, TV) ----------
  // parametri: ?anno=2026  ?mese=10 (riepilogo mensile)  ?ciclo=1 (riparte da capo: per TV e screensaver)
  // senza parametri mostra la COPERTINA: tasto grande per l'anno, i mesi come bottoni, da quando ci sono i dati.
  // con ?anno=…[&mese=…] (link della notifica) o ?ciclo=1 (TV) parte subito con le storie.
  const CSS_COPERTINA = `
:host{display:block;min-height:100vh;background:#05060a;color:#fff;font-family:"Inter",system-ui,"Segoe UI",sans-serif;overflow:auto}
.c{position:relative;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;padding:56px 20px 40px;overflow:hidden}
.blob{position:absolute;width:60vmax;aspect-ratio:1;border-radius:50%;filter:blur(60px);opacity:.55;pointer-events:none}
.b1{background:#7a2cff;top:-25vmax;left:-20vmax;animation:d1 16s ease-in-out infinite alternate}.b2{background:#1db0ff;bottom:-30vmax;right:-20vmax;animation:d2 19s ease-in-out infinite alternate}
@keyframes d1{to{transform:translate(20%,15%) scale(1.15)}}@keyframes d2{to{transform:translate(-15%,-20%) scale(.9)}}
.box{position:relative;z-index:1;width:min(560px,100%);display:flex;flex-direction:column;gap:22px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:13px;opacity:.85}
.logo b{width:28px;height:28px;border-radius:9px;background:#fff;color:#111;display:grid;place-items:center;font:900 13px "Unbounded","Arial Black",sans-serif}
h1{font:900 clamp(36px,9vw,64px)/1 "Unbounded","Arial Black",sans-serif;margin:0;text-wrap:balance}
p{margin:0;color:rgba(255,255,255,.75);line-height:1.5;font-size:15px}
.anno{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:22px 24px;border-radius:22px;
  background:#fff;color:#111;font:800 20px "Unbounded","Arial Black",sans-serif;box-shadow:0 20px 50px rgba(0,0,0,.4);transition:transform .2s}
.anno:hover{transform:translateY(-2px)}.anno small{display:block;font:600 13px Inter,system-ui,sans-serif;opacity:.6;margin-top:4px}
.anno .play{width:52px;height:52px;border-radius:50%;background:#111;color:#fff;display:grid;place-items:center;font-size:20px;flex:none}
h2{font:700 13px Inter,system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;margin:6px 0 0;opacity:.7}
.mesi{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px}
.mesi button{all:unset;box-sizing:border-box;cursor:pointer;padding:12px 14px;border-radius:14px;background:rgba(255,255,255,.12);font:700 14px Inter,system-ui,sans-serif;text-transform:capitalize}
.mesi button:hover{background:rgba(255,255,255,.22)}.mesi button.parziale{opacity:.55}
.mesi button small{display:block;font-weight:500;font-size:11px;opacity:.7;text-transform:none;margin-top:2px}
.altri{display:flex;gap:8px;flex-wrap:wrap}.altri button{all:unset;cursor:pointer;padding:8px 12px;border-radius:99px;background:rgba(255,255,255,.12);font:600 13px Inter,system-ui,sans-serif}
.anno:focus-visible,.mesi button:focus-visible,.altri button:focus-visible{outline:2px solid #fff;outline-offset:3px}
.nota{font-size:13px;background:rgba(255,255,255,.08);border-radius:14px;padding:12px 14px}
@media (prefers-reduced-motion:reduce){.blob{animation:none}}`;

  class HomeWrappedPanel extends HTMLElement {
    set hass(h) { const prima = this._hass; this._hass = h; if (!prima) this._avvia(); }
    set narrow(_) {} set route(_) {} set panel(_) {}
    get lang() { return linguaDi(this._hass); }

    async _avvia() {
      caricaFont();
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      const q = new URLSearchParams(location.search);
      if (q.get("anno") || q.get("mese") || q.get("ciclo")) {
        const d = new Date(), anno = +q.get("anno") || (d.getMonth() === 0 && d.getDate() <= 15 ? d.getFullYear() - 1 : d.getFullYear());
        return this._guarda(anno, +q.get("mese") || null, q.get("ciclo") === "1", true);
      }
      this._copertina();
    }

    async _guarda(anno, mese, ciclo = false, daLink = false) {
      this.shadowRoot.innerHTML = `<style>:host{display:block;height:100vh;background:#05060a}</style>`;
      try {
        await avviaPlayer(this._hass, this.shadowRoot, { anno, mese, lang: this.lang, ciclo,
          alChiudi: () => (daLink && history.length <= 1 ? location.assign("/") : this._copertina()) });
      } catch (e) {
        this.shadowRoot.innerHTML = `<p style="color:#fff;padding:24px;font-family:system-ui">${UH(this.lang, "non_disponibile", { errore: e?.message || e?.code || e })}</p>`;
      }
    }

    async _copertina() {
      const L = this.lang, ora = new Date();
      const annoPred = ora.getMonth() === 0 && ora.getDate() <= 15 ? ora.getFullYear() - 1 : ora.getFullYear();
      this._anno = this._anno || annoPred;
      const anno = this._anno, inCorso = anno === ora.getFullYear();
      let dal = null;
      try { dal = (await this._hass.callWS({ type: "home_wrapped/dati", anno, lingua: this.lang })).dal; } catch (e) { /* senza data di inizio */ }
      const dalD = dal ? new Date(dal) : null, dalAnno = dalD && dalD.getFullYear() === anno ? dalD : null;
      const fmtGiorno = (d) => d.toLocaleDateString(L, { day: "numeric", month: "long" });
      const ultimoMese = inCorso ? ora.getMonth() + 1 : 12;
      const mesi = Array.from({ length: ultimoMese }, (_, i) => i + 1).reverse();
      const nomeMese = (m) => new Date(2001, m - 1, 1).toLocaleDateString(L, { month: "long" });
      const parziale = (m) => dalAnno && m < dalAnno.getMonth() + 1;
      const anni = [anno - 1, anno + 1].filter((a) => a <= ora.getFullYear() && a >= 2020);
      const sottotitolo = U(L, inCorso ? "fin_qui" : "completo", { data: fmtGiorno(ora) });
      this.shadowRoot.innerHTML = `<style>${CSS_COPERTINA}</style><div class="c"><div class="blob b1"></div><div class="blob b2"></div><div class="box">
        <div class="logo"><b>H</b>Home Wrapped</div>
        <h1>${UH(L, "titolo_anno", { anno })}</h1>
        <button class="anno" type="button" data-anno="${anno}"><span>${UH(L, "guarda", { anno })}<small>${esc(sottotitolo)}</small></span><span class="play">▶</span></button>
        ${dalAnno ? `<p class="nota">${UH(L, "nota_dal", { data: fmtGiorno(dalAnno) })}</p>` : ""}
        <h2>${UH(L, "mensili")}</h2>
        <div class="mesi">${mesi.map((m) => `<button type="button" data-mese="${m}" class="${parziale(m) ? "parziale" : ""}">${esc(nomeMese(m))}${
          inCorso && m === ultimoMese ? `<small>${UH(L, "in_corso")}</small>` : parziale(m) ? `<small>${UH(L, "solo_energia")}</small>` : ""}</button>`).join("")}</div>
        ${anni.length ? `<h2>${UH(L, "altri_anni")}</h2><div class="altri">${anni.map((a) => `<button type="button" data-cambia="${a}">${a}</button>`).join("")}</div>` : ""}
        <p>${UH(L, "suggerimento")}</p>
      </div></div>`;
      this.shadowRoot.querySelector(".anno").onclick = () => this._guarda(anno, null);
      this.shadowRoot.querySelectorAll("[data-mese]").forEach((b) => (b.onclick = () => this._guarda(anno, +b.dataset.mese)));
      this.shadowRoot.querySelectorAll("[data-cambia]").forEach((b) => (b.onclick = () => { this._anno = +b.dataset.cambia; this._copertina(); }));
    }
  }
  customElements.define("home-wrapped-panel", HomeWrappedPanel);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "home-wrapped-card", name: "Home Wrapped", description: "Your home's year in review, as animated stories.", preview: false });
  window.homeWrapped = { versione: "0.1.2", BLOCCHI, IC, esc, linguaDi };
})();

# Translating Home Wrapped

German, French, Spanish and Dutch were translated with AI, so corrections from native speakers are very welcome.

## Fix a translation

Edit `lingue/<code>.json` (for example `lingue/de.json`) and open a pull request. The settings screens are in
`custom_components/home_wrapped/translations/<code>.json`.

## Add a language

1. Copy `lingue/de.json` to `lingue/<code>.json`, with the two-letter code (`pt`, `pl`, `sv`…).
2. Translate the values, never the keys:
   - `nome` is the language name in that language, `nome_inglese` its English name, `mesi` the 12 month names;
   - `ui` is the player, cover page and card, `integrazione` the notifications and settings (English originals: `lingue/en.json`);
   - `pagine` holds the stories: the key is the English text, the value is your translation.
3. Copy `custom_components/home_wrapped/translations/en.json` to `<code>.json` in the same folder and translate it.
4. Run `python build.py`. It generates the files Home Assistant uses and checks your work.
5. Open `anteprima.html?lang=<code>` in a browser to see the result, then open a pull request.

Keep everything inside `{braces}` exactly as it is, and keep the `**bold**` markers. Short texts look best.
Anything you leave out is shown in English.

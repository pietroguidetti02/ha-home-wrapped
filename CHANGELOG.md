# Changelog

## 0.1.2
- New languages: German, French, Spanish and Dutch (stories, cover page, card, notifications and settings).
- New **Language** option in Configure → Appearance: automatic (each user's language) or fixed, handy for a TV.
- Translations live in one file per language (`lingue/`): see `docs/TRANSLATIONS.md` to fix or add one.
- Fixed: the neon house could sometimes stay empty.

## 0.1.1
- No longer reads NeonPlan 3D storage: the neon house uses your Areas, stacked by Floor.
- Card `pagine` are used only for admins and never with `eventi` data (files in `/config/home_wrapped/pagine/` still can).
- Automation descriptions reach non-admin users only if enabled in the options.
- Fonts are bundled (OFL): no requests to Google Fonts.

## 0.1.0
- Share image, optional AI captions, year-over-year chips, monthly recap and notification, synthesized music,
  "What I found" panel, catch-up from the recorder, 7 new stories (strangest day, family, appliances, water & gas,
  car, sky, robots).
- First release: animated year-in-review stories (portrait on phones, two columns on TV/PC), full-screen panel `/home-wrapped`,
  dashboard card, yearly notification, 18 built-in stories, custom stories as JSON files (`docs/PAGINE.md`).

# Home Wrapped 🎁

**Your Home Assistant year, told as animated stories — like Spotify Wrapped, but for your home.**

Home Wrapped counts what happens in your home all year (lights, doors, automations, planes overhead, people
detected by your cameras…) and turns it into a full-screen story with big rolling numbers, moving colors, a
rotating neon 3D house and a smart-home "personality". It works on phones, tablets, PCs and TVs.

<p align="center"><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/demo.gif" width="300" alt="Home Wrapped demo"></p>

<p align="center"><a href="https://pietroguidetti02.github.io/ha-home-wrapped/anteprima.html?lang=en"><b>▶ Try the live demo in your browser</b></a> &nbsp;·&nbsp; no install, sample data &nbsp;·&nbsp; <a href="https://community.home-assistant.io/t/home-wrapped-your-home-assistant-year-as-animated-stories/1040055"><b>💬 Forum topic</b></a></p>

<table align="center"><tr><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/intro.png" width="180" alt="intro"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/automations.png" width="180" alt="automations"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/neon-house.png" width="180" alt="neon-house"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/temperature-year.png" width="180" alt="temperature-year"></td></tr>
<tr><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/solar.png" width="180" alt="solar"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/weather.png" width="180" alt="weather"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/personality.png" width="180" alt="personality"></td><td><img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/summary.png" width="180" alt="summary"></td></tr></table>

<p align="center"><b>On a TV or PC</b> it switches to a landscape layout:<br>
<img src="https://raw.githubusercontent.com/pietroguidetti02/ha-home-wrapped/master/docs/media/tv-temperature.png" width="640" alt="TV layout"></p>

**Languages:** English, Italian, German, French, Spanish and Dutch. Each user sees their own Home Assistant language, or you can
pick one in **Configure → Appearance**. Spotted a mistake, or want to add yours? It is one file: see [docs/TRANSLATIONS.md](docs/TRANSLATIONS.md).

**Questions and ideas:** [Home Assistant forum](https://community.home-assistant.io/t/home-wrapped-your-home-assistant-year-as-animated-stories/1040055). **Bugs:** [GitHub issues](https://github.com/pietroguidetti02/ha-home-wrapped/issues).

## Install

1. In Home Assistant open **HACS**, search for **Home Wrapped** and download it.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Home Wrapped**.

That's it: no Lovelace resource to add by hand. Now you can:

- open **"Wrapped"** in the sidebar (or go to `/home-wrapped`): it opens full screen, like Spotify;
- add the **Home Wrapped** card to any dashboard (a button that opens the stories);
- on a TV or wall tablet, open `/home-wrapped?ciclo=1`: landscape layout, plays in a loop.

<details><summary>Not in HACS yet / manual install</summary>

HACS → ⋮ → Custom repositories → add this repository's URL as *Integration*. Or copy
`custom_components/home_wrapped` into your `config/custom_components` folder and restart.
</details>

## Highlights

- **Share card**: the last story makes a 1080×1920 image of your year, ready for WhatsApp or Instagram stories.
- **AI captions** (optional, off by default): your Home Assistant AI agent (`ai_task`) writes a witty line for each story.
  Only the stories' numbers and names are sent to it.
- **This year vs last year**: ▲/▼ chips on lights, consumption, solar, doors, rain, TV (from the second year, or right
  away for statistics you already have).
- **Monthly recap**: `/home-wrapped?mese=10`, a card with `mese: precedente`, and an optional notification on the 1st.
- **Background music**: a soft synthesized loop (no files), only when you tap ♪.
- **What I found** (ⓘ in the stories and *Configure → What I found*): which stories are hidden and why.
- **Catch-up on install**: the days still in the recorder (usually the last 10) are counted right away.

## The yearly notification

**Configure → Yearly notification**: choose the day (default December 1st), the time and which `notify`
services to use. Everyone gets "Your 2026 at home is ready 🎁"; tapping it in the Companion app opens the
Wrapped full screen. It is sent once per year. To test it now, call the service `home_wrapped.invia_notifica`.

## What it shows

Each story appears only if your home has the data for it:

| Story | Source |
|---|---|
| Automations: total runs, % at night, top 5 **with their description** | automations |
| Lights: hours on, times switched, top rooms | `light` entities |
| Neon house: a rotating 3D model glowing where the lights were on most | your Areas, stacked by Floor |
| Climate: hottest and coldest day, heating and A/C hours, a chart of the whole year with daily low–high band | outdoor temperature sensor, `climate` |
| Solar: production, self-consumption ring, money and CO₂ saved, day-by-day chart with the record day | Energy dashboard |
| Consumption: kWh from the grid, day-by-day chart with the peak | Energy dashboard |
| Weather: rain, wettest day, strongest gust | precipitation / wind sensors |
| Planes over your home, record day, most seen airline | Flightradar24 integration |
| Doors and windows: openings per month, busiest day, most used doors and their busiest month | door / window sensors |
| Security: hours armed, triggers, busiest motion sensors | alarm panel, motion sensors |
| Cameras: people, cars, animals | Frigate |
| Internet: ads blocked, average speed | Pi-hole, Speedtest |
| People: who stayed home the most | `person` |
| TV & media: hours of playback | `media_player` |
| Water and gas, day by day | Energy dashboard |
| What the sky did: clear, rainy, foggy, snowy days | `weather` entity |
| Appliances: laundry, dishwasher and dryer cycles | power sensors named washer / dishwasher / dryer |
| Car: km driven, % of a trip around the world | odometer sensor |
| Home robots: vacuum and mower hours | `vacuum`, `lawn_mower` |
| Who does what (who switches most lights, latest homecoming) — can be turned off | manual actions, `person` |
| The strangest day of the year and its culprits | all counters |
| Your smart home personality (Night Owl, Eco Hero, Sky Watcher…) and a summary card | all of the above |

Sources found automatically can be changed in **Configure → Data sources**, and any story can be hidden in
**Configure → Pages**.

## Add your own stories

Every story is a small JSON file, so you (or an AI) can add new ones without touching code:
put a file in `/config/home_wrapped/pagine/` and it shows up next time. See **[docs/PAGINE.md](docs/PAGINE.md)**,
which ends with a ready-to-use prompt for ChatGPT, Claude or Gemini.

## How the data is collected (and privacy)

- Home Assistant deletes single state changes after a few days (recorder `purge_keep_days`, default 10).
  So Home Wrapped keeps **small yearly counters** of its own, in `.storage/home_wrapped.<year>`, from the day
  you install it. The first year starts on that day (the intro story says so).
- Energy, temperatures, rain, speed and other **long-term statistics** cover the whole year from day one.
- Everything stays in your Home Assistant. The numbers are only available through Home Assistant's
  authenticated websocket API (any logged-in user, including non-admin users such as a wall tablet).
  The script file contains no data.
- Heavy database reads run in the recorder's executor and are cached for an hour.

## Card options

```yaml
type: custom:home-wrapped-card
anno: 2026            # optional, default: current year (previous year until January 15)
mese: precedente      # optional: monthly recap (a number 1-12, or "precedente" = last month)
titolo: Our 2026      # optional
pagine: []            # optional extra stories, see docs/PAGINE.md
```

## Development

`src/core.js` (engine, card and panel) and `pagine/*/pagina.json` are the sources;
`python build.py` generates `custom_components/home_wrapped/www/home-wrapped.js`, `pagine.json` and `anteprima.html`.
`python tests/valida.py` checks the pages. CI runs HACS validation, hassfest and the page checks.

## Support

If this project is useful to you, you can buy me a **tea** 🍵 (I don't drink coffee!):
**[paypal.me/PeteGuidetti](https://www.paypal.me/PeteGuidetti)**

<details>
<summary>📱 PayPal QR code</summary>
<br>
<img src="docs/media/paypal-qr.jpg" width="160" alt="PayPal QR code for paypal.me/PeteGuidetti">
</details>

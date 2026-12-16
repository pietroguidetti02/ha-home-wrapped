"""Aggiunta da Dispositivi e servizi + menu "Configura" (fonti dei dati, pagine da nascondere)."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, FONTI_CONFIGURABILI
from .lingue import disponibili, scegli, testo


class HomeWrappedConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Home Wrapped", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HomeWrappedOptionsFlow()


class HomeWrappedOptionsFlow(OptionsFlow):
    def __init__(self) -> None:
        self.opzioni: dict | None = None

    def _opz(self) -> dict:
        if self.opzioni is None:
            self.opzioni = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.config_entry.options.items()}
        return self.opzioni

    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["notifica", "aspetto", "fonti", "pagine", "diagnosi", "salva"])

    async def async_step_notifica(self, user_input=None) -> ConfigFlowResult:
        """La notifica annuale "Il tuo Wrapped e' pronto" (come Spotify)."""
        o = self._opz()
        if user_input is not None:
            o.update({k: v for k, v in user_input.items()})
            for k in ("notifica_titolo", "notifica_testo"):
                if not user_input.get(k):
                    o.pop(k, None)
            return await self.async_step_init()
        servizi = sorted(f"notify.{s}" for s in self.hass.services.async_services().get("notify", {}))
        schema = vol.Schema({
            vol.Required("notifica_attiva", default=o.get("notifica_attiva", False)): selector.BooleanSelector(),
            vol.Optional("notifica_servizi", default=[s for s in o.get("notifica_servizi", []) if s in servizi]): selector.SelectSelector(
                selector.SelectSelectorConfig(options=servizi, multiple=True, mode=selector.SelectSelectorMode.LIST)),
            vol.Required("notifica_giorno", default=o.get("notifica_giorno", "12-01")): selector.TextSelector(),
            vol.Required("notifica_ora", default=o.get("notifica_ora", "18:00:00")): selector.TimeSelector(),
            vol.Required("notifica_mensile", default=o.get("notifica_mensile", False)): selector.BooleanSelector(),
            vol.Optional("notifica_titolo", description={"suggested_value": o.get("notifica_titolo")}): selector.TextSelector(),
            vol.Optional("notifica_testo", description={"suggested_value": o.get("notifica_testo")}): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)),
        })
        return self.async_show_form(step_id="notifica", data_schema=schema)

    async def async_step_aspetto(self, user_input=None) -> ConfigFlowResult:
        o = self._opz()
        if user_input is not None:
            o.update(user_input)
            return await self.async_step_init()
        voci = [{"value": "auto", "label": testo(self.hass, scegli(self.hass, o), "automatica")}]
        voci += [{"value": k, "label": v["nome"]} for k, v in disponibili(self.hass).items()]
        schema = vol.Schema({
            vol.Required("lingua", default=o.get("lingua", "auto")): selector.SelectSelector(
                selector.SelectSelectorConfig(options=voci, mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required("barra_laterale", default=o.get("barra_laterale", True)): selector.BooleanSelector(),
            vol.Required("classifiche_persone", default=o.get("classifiche_persone", True)): selector.BooleanSelector(),
            vol.Required("descrizioni_per_tutti", default=o.get("descrizioni_per_tutti", False)): selector.BooleanSelector(),
            vol.Required("musica", default=o.get("musica", "sintetizzata")): selector.SelectSelector(
                selector.SelectSelectorConfig(options=["sintetizzata", "nessuna"], translation_key="musica",
                                              mode=selector.SelectSelectorMode.LIST)),
            vol.Required("ai_attiva", default=o.get("ai_attiva", False)): selector.BooleanSelector(),
            vol.Optional("ai_entita", description={"suggested_value": o.get("ai_entita")}): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="ai_task")),
        })
        return self.async_show_form(step_id="aspetto", data_schema=schema)

    async def async_step_diagnosi(self, user_input=None) -> ConfigFlowResult:
        """Cosa ha trovato Home Wrapped: per ogni storia, se compare e perche' no."""
        if user_input is not None:
            return await self.async_step_init()
        dati = self.hass.data.get(DOMAIN, {})
        lingua = scegli(self.hass, self._opz())
        righe = []
        if (r := dati.get("raccolta")) is not None:
            from homeassistant.util import dt as dt_util  # noqa: PLC0415
            ris = await r.async_calcola(dt_util.now().year, dati.get("incluse", []))
            for p in dati.get("incluse", []):
                d = ris["diagnosi"].get(p["id"], {})
                nomi = p.get("nome", {})
                nome = nomi.get(lingua) or nomi.get("en") or p["id"]
                fonti, mancano = d.get("fonti", {}), d.get("mancano", [])
                if not fonti:
                    righe.append(f"- ✅ {nome}")
                elif len(mancano) < len(fonti):
                    extra = f" ({', '.join(mancano)} {testo(self.hass, lingua, 'senza_dati')})" if mancano else ""
                    righe.append(f"- ✅ {nome}{extra}")
                else:
                    trovate = sum(fonti.values())
                    motivo = testo(self.hass, lingua, "trovate" if trovate else "nessuna", n=trovate)
                    righe.append(f"- ❌ {nome}: {motivo}")
            if ris.get("recuperati"):
                righe.append("\n" + testo(self.hass, lingua, "recuperati", n=ris["recuperati"]))
        return self.async_show_form(step_id="diagnosi", data_schema=vol.Schema({}),
                                    description_placeholders={"elenco": "\n".join(righe) or "-"})

    async def async_step_fonti(self, user_input=None) -> ConfigFlowResult:
        """Entita' da usare al posto della scelta automatica (vuoto = automatico)."""
        o = self._opz()
        if user_input is not None:
            o["meteo_storico"] = user_input.pop("meteo_storico", False)
            o["fonti"] = {k: v for k, v in user_input.items() if v}
            return await self.async_step_init()
        fonti = o.get("fonti", {})
        schema = {vol.Required("meteo_storico", default=o.get("meteo_storico", False)): selector.BooleanSelector()}
        for chiave in FONTI_CONFIGURABILI:
            campo = vol.Optional(chiave, description={"suggested_value": fonti.get(chiave)})
            schema[campo] = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
        return self.async_show_form(step_id="fonti", data_schema=vol.Schema(schema))

    async def async_step_pagine(self, user_input=None) -> ConfigFlowResult:
        o = self._opz()
        incluse = self.hass.data.get(DOMAIN, {}).get("incluse", [])
        lingua = scegli(self.hass, o)
        if user_input is not None:
            o["pagine_spente"] = user_input.get("pagine_spente", [])
            o["escludi_tecniche"] = user_input.get("escludi_tecniche", True)
            o["automazioni_escluse"] = user_input.get("automazioni_escluse", [])
            return await self.async_step_init()

        def nome(p: dict) -> str:
            t = p.get("nome") or p["id"]
            return t.get(lingua) or t.get("en") or p["id"] if isinstance(t, dict) else str(t)

        schema = vol.Schema({
            vol.Optional("pagine_spente", default=o.get("pagine_spente", [])): selector.SelectSelector(
                selector.SelectSelectorConfig(options=[{"value": p["id"], "label": nome(p)} for p in incluse],
                                              multiple=True, mode=selector.SelectSelectorMode.LIST)),
            vol.Required("escludi_tecniche", default=o.get("escludi_tecniche", True)): selector.BooleanSelector(),
            vol.Optional("automazioni_escluse", default=o.get("automazioni_escluse", [])): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="automation", multiple=True)),
        })
        return self.async_show_form(step_id="pagine", data_schema=schema)

    async def async_step_salva(self, user_input=None) -> ConfigFlowResult:
        return self.async_create_entry(title="", data=self._opz())

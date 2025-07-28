import logging
import socket

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components.light import PLATFORM_SCHEMA, LightEntity, \
    SUPPORT_BRIGHTNESS, SUPPORT_EFFECT, SUPPORT_COLOR, ATTR_BRIGHTNESS, \
    ATTR_EFFECT, ATTR_HS_COLOR
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant

from . import DOMAIN

_LOGGER = logging.getLogger(__name__)

CONF_EFFECTS = 'effects'

EFFECTS = ["01-Бeлый cвeт", "02-Цвeт", "03-Cмeнa цвeтa", "04-Бeзyмиe", "05-Oблaкa", "06-Лaвa", "07-Плaзмa", "08-Paдyгa 3D",
           "09-Пaвлин", "10-3eбpa", "11-Лec", "12-Oкeaн", "13-Mячики", "14-Mячики бeз гpaниц", "15-Пoпкopн", "16-Cпиpaли",
           "17-Пpизмaтa", "18-Дымoвыe шaшки", "19-Плaмя", "20-Oгoнь 2021", "21-Tиxий oкeaн", "22-Teни", "23-ДHK", "24-Cтaя",
           "25-Cтaя и xищник", "26-Moтыльки", "27-Лaмпa c мoтылькaми", "28-3мeйки", "29-Nexus", "30-Шapы", "31-Cинycoид",
           "32-Meтaбoлз", "33-Ceвepнoe cияниe", "34-Плaзмeннaя лaмпa", "35-Лaвoвaя лaмпa", "36-Жидкaя лaмпa",
           "37-Жидкaя лaмпa (auto)", "38-Kaпли нa cтeклe", "39-Maтpицa", "40-Oгoнь 2012", "41-Oгoнь 2018", "42-Oгoнь 2020",
           "43-Oгoнь", "44-Bиxpи плaмeни", "45-Paзнoцвeтныe виxpи", "46-Maгмa", "47-Kипeниe", "48-Boдoпaд", "49-Boдoпaд 4 в 1",
           "50-Бacceйн", "51-Пyльc", "52-Paдyжный пyльc", "53-Бeлый пyльc", "54-Ocциллятop", "55-Иcтoчник", "56-Фeя",
           "57-Koмeтa", "58-Oднoцвeтнaя кoмeтa", "59-Двe кoмeты", "60-Тpи кoмeты", "61-Пpитяжeниe", "62-Пapящий oгoнь", 
           "63-Bepxoвoй oгoнь", "64-Paдyжный змeй", "65-Koнфeтти", "66-Mepцaниe", "67-Дым", "68-Paзнoцвeтный дым", "69-Пикacco",
           "70-Boлны", "71-Цвeтныe дpaжe", "72-Koдoвый зaмoк", "73-Kyбик Pyбикa", "74-Tyчкa в бaнкe", "75-Гроза в банке",
           "76-Ocaдки", "77-Paзнoцвeтный дoждь", "78-Cнeгoпaд", "79-3вeздoпaд / Meтeль", "80-Пpыгyны", "81-Cвeтлячки",
           "82-Cвeтлячки co шлeйфoм", "83-Люмeньep", "84-Пeйнтбoл", "85-Paдyгa", "86-Чacы", "87-Бeгyщaя cтpoкa",]

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required(CONF_HOST): cv.string,
    vol.Optional(CONF_NAME): cv.string,
    vol.Optional(CONF_EFFECTS): cv.ensure_list
})


def setup_platform(hass, config, add_entities, discovery_info=None):
    add_entities([GyverLamp(config)], True)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities):
    entity = GyverLamp(entry.options, entry.entry_id)
    async_add_entities([entity], True)

    hass.data[DOMAIN][entry.entry_id] = entity


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    hass.data[DOMAIN].pop(entry.entry_id)
    return True


class GyverLamp(LightEntity):
    _available = False
    _brightness = None
    _effect = None
    _effects = None
    _host = None
    _hs_color = None
    _is_on = None

    def __init__(self, config: dict, unique_id=None):
        self._name = config.get(CONF_NAME, "Gyver Lamp")
        self._unique_id = unique_id

        self.update_config(config)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(5)

    @property
    def should_poll(self):
        return True

    @property
    def unique_id(self):
        return self._unique_id

    @property
    def name(self):
        return self._name

    @property
    def brightness(self):
        return self._brightness

    @property
    def hs_color(self):
        return self._hs_color

    @property
    def effect_list(self):
        return self._effects

    @property
    def effect(self):
        return self._effect

    @property
    def supported_features(self):
        return SUPPORT_BRIGHTNESS | SUPPORT_EFFECT | SUPPORT_COLOR

    @property
    def is_on(self):
        return self._is_on

    @property
    def available(self):
        return self._available

    @property
    def device_info(self):
        """
        https://developers.home-assistant.io/docs/device_registry_index/
        """
        return {
            'identifiers': {(DOMAIN, self._unique_id)},
            'manufacturer': "@AlexGyver",
            'model': "GyverLamp"
        }

    @property
    def address(self) -> tuple:
        return self._host, 8888

    def debug(self, message):
        _LOGGER.debug(f"{self._host} | {message}")

    def update_config(self, config: dict):
        self._effects = config.get(CONF_EFFECTS, EFFECTS)
        self._host = config[CONF_HOST]

        if self.hass:
            self._async_write_ha_state()

    def turn_on(self, **kwargs):
        payload = []
        if ATTR_BRIGHTNESS in kwargs:
            payload.append('BRI%d' % kwargs[ATTR_BRIGHTNESS])

        if ATTR_EFFECT in kwargs:
            effect = kwargs[ATTR_EFFECT]
            try:
                payload.append('EFF%d' % self._effects.index(effect))
            except ValueError:
                payload.append(effect)

        if ATTR_HS_COLOR in kwargs:
            scale = round(kwargs[ATTR_HS_COLOR][0] / 360.0 * 100.0)
            payload.append('SCA%d' % scale)
            speed = kwargs[ATTR_HS_COLOR][1] / 100.0 * 255.0
            payload.append('SPD%d' % speed)

        if not self.is_on:
            payload.append('P_ON')

        self.debug(f"SEND {payload}")

        for data in payload:
            self.sock.sendto(data.encode(), self.address)
            resp = self.sock.recv(1024)
            self.debug(f"RESP {resp}")

    def turn_off(self, **kwargs):
        self.sock.sendto(b'P_OFF', self.address)
        resp = self.sock.recv(1024)
        self.debug(f"RESP {resp}")

    def update(self):
        try:
            self.sock.sendto(b'GET', self.address)
            data = self.sock.recv(1024).decode().split(' ')
            self.debug(f"UPDATE {data}")
            # bri eff spd sca pow
            i = int(data[1])
            self._effect = self._effects[i] if i < len(self._effects) else None
            self._brightness = int(data[2])
            self._hs_color = (float(data[4]) / 100.0 * 360.0,
                              float(data[3]) / 255.0 * 100.0)
            self._is_on = data[5] == '1'
            self._available = True

        except Exception as e:
            self.debug(f"Can't update: {e}")
            self._available = False

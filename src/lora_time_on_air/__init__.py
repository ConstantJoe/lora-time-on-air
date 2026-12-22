"""Time-on-air calculator for LoRa and LoRaWAN frames."""

from .airtime import fsk_time_on_air_ms, lora_time_on_air_ms
from .lorawan import LoRaWANAirtime, lorawan_time_on_air
from .regions import REGIONS, DataRate, Region, get_region

__all__ = [
    "REGIONS",
    "DataRate",
    "LoRaWANAirtime",
    "Region",
    "fsk_time_on_air_ms",
    "get_region",
    "lora_time_on_air_ms",
    "lorawan_time_on_air",
]

"""LoRaWAN regional data rates and maximum payload sizes.

Values are from the LoRaWAN Regional Parameters, RP002-1.0.5. Payload limits are
the ones without a repeater and without an uplink dwell-time limit. LR-FHSS data
rates are not included.

In US915 and AU915 an index can mean one data rate for uplinks and another for
downlinks, so look data rates up by direction as well as index.
"""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

UPLINK = "uplink"
DOWNLINK = "downlink"
DIRECTIONS = (UPLINK, DOWNLINK)


@dataclass(frozen=True)
class DataRate:
    """A regional data rate. FSK rates have ``bit_rate_kbps`` and no SF."""

    index: int
    max_payload: int  # application payload bytes, when FOpts is empty
    spreading_factor: Optional[int] = None
    bandwidth_khz: Optional[int] = None
    bit_rate_kbps: Optional[int] = None
    directions: Tuple[str, ...] = DIRECTIONS

    @property
    def modulation(self) -> str:
        return "LoRa" if self.bit_rate_kbps is None else "FSK"

    @property
    def label(self) -> str:
        """Human-readable name, e.g. ``DR5 (SF7 / 125 kHz)``."""
        if self.modulation == "FSK":
            return f"DR{self.index} (FSK {self.bit_rate_kbps} kbps)"
        return f"DR{self.index} (SF{self.spreading_factor} / {self.bandwidth_khz} kHz)"


@dataclass(frozen=True)
class Region:
    name: str
    data_rates: Tuple[DataRate, ...]

    def data_rates_for(self, direction: str) -> Tuple[DataRate, ...]:
        """Return the data rates usable in ``"uplink"`` or ``"downlink"``."""
        if direction not in DIRECTIONS:
            raise ValueError(
                f"direction must be 'uplink' or 'downlink', got {direction!r}"
            )
        return tuple(dr for dr in self.data_rates if direction in dr.directions)

    def get_data_rate(self, index: int, direction: str = UPLINK) -> DataRate:
        available = self.data_rates_for(direction)
        for data_rate in available:
            if data_rate.index == index:
                return data_rate
        choices = ", ".join(f"DR{dr.index}" for dr in available)
        raise ValueError(
            f"DR{index} is not available for {self.name} {direction}; "
            f"choose from {choices}"
        )


def _lora(index, sf, bw, max_payload, directions=DIRECTIONS):
    return DataRate(index, max_payload, sf, bw, directions=directions)


def _sf12_to_sf7(*max_payloads, directions=DIRECTIONS):
    """DR0 to DR5 as SF12 to SF7 at 125 kHz, the layout most regions share."""
    return tuple(
        _lora(index, 12 - index, 125, max_payload, directions)
        for index, max_payload in enumerate(max_payloads)
    )


_FSK_DR7 = DataRate(7, 242, bit_rate_kbps=50)

# Optional data rates added in RP002-1.0.5.
_SF6_SF5 = (_lora(12, 6, 125, 242), _lora(13, 5, 125, 242))

_EU_STYLE = (
    _sf12_to_sf7(51, 51, 51, 115, 242, 242)
    + (_lora(6, 7, 250, 242), _FSK_DR7)
    + _SF6_SF5
)

# US915 and AU915 downlinks share these 500 kHz data rates: DR8 to DR14 are SF12
# to SF6, and SF5 is DR0.
_DOWNLINK_500KHZ = (_lora(0, 5, 500, 242, (DOWNLINK,)),) + tuple(
    _lora(8 + i, 12 - i, 500, max_payload, (DOWNLINK,))
    for i, max_payload in enumerate((53, 129, 242, 242, 242, 242, 242))
)

REGIONS: Dict[str, Region] = {
    region.name: region
    for region in (
        Region("EU868", _EU_STYLE),
        Region(
            "US915",
            (
                _lora(0, 10, 125, 11, (UPLINK,)),
                _lora(1, 9, 125, 53, (UPLINK,)),
                _lora(2, 8, 125, 125, (UPLINK,)),
                _lora(3, 7, 125, 242, (UPLINK,)),
                _lora(4, 8, 500, 242, (UPLINK,)),
                _lora(7, 6, 125, 242, (UPLINK,)),
                _lora(8, 5, 125, 242, (UPLINK,)),
            )
            + _DOWNLINK_500KHZ,
        ),
        Region(
            "AU915",
            _sf12_to_sf7(51, 51, 51, 115, 242, 242, directions=(UPLINK,))
            + (
                _lora(6, 8, 500, 242, (UPLINK,)),
                _lora(9, 6, 125, 242, (UPLINK,)),
                _lora(10, 5, 125, 242, (UPLINK,)),
            )
            + _DOWNLINK_500KHZ,
        ),
        Region(
            "AS923",
            _sf12_to_sf7(51, 51, 115, 115, 242, 242)
            + (_lora(6, 7, 250, 242), _FSK_DR7)
            + _SF6_SF5,
        ),
        Region(
            "CN470",
            # DR0 (SF12) is omitted because it cannot carry a payload. RP002-1.0.5
            # does not define SF5 or SF6 here.
            (
                _lora(1, 11, 125, 23),
                _lora(2, 10, 125, 86),
                _lora(3, 9, 125, 184),
                _lora(4, 8, 125, 242),
                _lora(5, 7, 125, 242),
                _lora(6, 7, 500, 242),
                _FSK_DR7,
            ),
        ),
        Region("EU433", _EU_STYLE),
        Region(
            "IN865",
            _sf12_to_sf7(51, 51, 51, 115, 242, 242) + (_FSK_DR7,) + _SF6_SF5,
        ),
        Region("KR920", _sf12_to_sf7(51, 51, 51, 115, 242, 242) + _SF6_SF5),
        Region("RU864", _EU_STYLE),
    )
}


def get_region(name: str) -> Region:
    """Look up a region by name, ignoring case."""
    try:
        return REGIONS[name.upper()]
    except KeyError:
        raise ValueError(
            f"unknown region {name!r}; choose from {', '.join(REGIONS)}"
        ) from None

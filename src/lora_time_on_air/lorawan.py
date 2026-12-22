"""Airtime of LoRaWAN data frames, by region and data rate."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

from .airtime import fsk_time_on_air_ms, lora_time_on_air_ms
from .regions import UPLINK, get_region

# MHDR (1) + DevAddr (4) + FCtrl (1) + FCnt (2) + FPort (1) + MIC (4)
FRAME_OVERHEAD = 13
MAX_FOPTS = 15


@dataclass(frozen=True)
class LoRaWANAirtime:
    """The result of a calculation, with the settings that produced it."""

    time_on_air_ms: float
    region: str
    data_rate: int
    direction: str
    modulation: str
    spreading_factor: Optional[int]
    bandwidth_khz: Optional[int]
    bit_rate_kbps: Optional[int]
    payload_size: int
    phy_payload_size: int

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dict."""
        return asdict(self)


def lorawan_time_on_air(
    region: str,
    data_rate: int,
    payload_size: int,
    direction: str = UPLINK,
    fopts_size: int = 0,
) -> LoRaWANAirtime:
    """Return the airtime of a LoRaWAN data frame.

    ``payload_size`` is the application payload in bytes; the protocol overhead
    is added here. ``fopts_size`` is the number of bytes of MAC commands
    carried in the frame header.

    Raises ``ValueError``, with a message fit to show a user, if the region,
    data rate or sizes are not valid.
    """
    region_info = get_region(region)
    dr = region_info.get_data_rate(data_rate, direction)

    if payload_size < 0:
        raise ValueError(f"payload cannot be negative, got {payload_size}")
    if not 0 <= fopts_size <= MAX_FOPTS:
        raise ValueError(f"FOpts must be 0 to {MAX_FOPTS} bytes, got {fopts_size}")
    max_payload = dr.max_payload - fopts_size
    if payload_size > max_payload:
        raise ValueError(
            f"payload of {payload_size} bytes is too large for "
            f"{region_info.name} DR{dr.index}; the maximum is {max(max_payload, 0)}"
        )

    phy_payload_size = FRAME_OVERHEAD + fopts_size + payload_size
    if dr.modulation == "FSK":
        time_ms = fsk_time_on_air_ms(phy_payload_size, dr.bit_rate_kbps)
    else:
        # LoRaWAN fixes 4/5 coding, 8 preamble symbols and an explicit header for
        # every spreading factor. Only uplinks carry a PHY CRC.
        time_ms = lora_time_on_air_ms(
            phy_payload_size,
            dr.spreading_factor,
            dr.bandwidth_khz,
            crc=direction == UPLINK,
        )

    return LoRaWANAirtime(
        time_on_air_ms=time_ms,
        region=region_info.name,
        data_rate=dr.index,
        direction=direction,
        modulation=dr.modulation,
        spreading_factor=dr.spreading_factor,
        bandwidth_khz=dr.bandwidth_khz,
        bit_rate_kbps=dr.bit_rate_kbps,
        payload_size=payload_size,
        phy_payload_size=phy_payload_size,
    )

"""Physical-layer airtime formulas. Nothing here knows about LoRaWAN.

The LoRa formula is Semtech's, from the SX1261/2 datasheet. For SF7 to SF12 it is
the same as the older SX1276 one. SX127x radios cannot send the SF5 and SF6
frames described here.
"""

from typing import Optional

SPREADING_FACTORS = range(5, 13)
BANDWIDTHS_KHZ = (125, 250, 500)
CODING_RATES = ("4/5", "4/6", "4/7", "4/8")
MAX_PHY_PAYLOAD = 255

# Low data rate optimisation is mandated once a symbol lasts longer than this.
_LDRO_SYMBOL_MS = 16


def lora_time_on_air_ms(
    payload_size: int,
    spreading_factor: int,
    bandwidth_khz: int = 125,
    coding_rate: str = "4/5",
    preamble_symbols: int = 8,
    explicit_header: bool = True,
    crc: bool = True,
    low_data_rate_optimize: Optional[bool] = None,
) -> float:
    """Return the time on air, in milliseconds, of a LoRa frame.

    ``payload_size`` is the whole PHY payload in bytes, so for LoRaWAN it
    includes the 13+ bytes of protocol overhead. ``low_data_rate_optimize`` is
    chosen from the symbol duration when left as ``None``.

    Semtech recommends a preamble of at least 12 symbols for SF5 and SF6, and
    some of its drivers enforce that. This function uses the value it is given.

    Raises ``ValueError`` if a parameter is out of range.
    """
    _check_payload_size(payload_size)
    if spreading_factor not in SPREADING_FACTORS:
        raise ValueError(f"spreading factor must be 5 to 12, got {spreading_factor}")
    if bandwidth_khz not in BANDWIDTHS_KHZ:
        raise ValueError(f"bandwidth must be 125, 250 or 500 kHz, got {bandwidth_khz}")
    if coding_rate not in CODING_RATES:
        raise ValueError(
            f"coding rate must be one of {', '.join(CODING_RATES)}, got {coding_rate}"
        )
    if preamble_symbols < 0:
        raise ValueError(f"preamble cannot be negative, got {preamble_symbols}")

    symbol_ms = 2**spreading_factor / bandwidth_khz
    if low_data_rate_optimize is None:
        low_data_rate_optimize = symbol_ms > _LDRO_SYMBOL_MS

    # SF5 and SF6 have a longer sync word, and carry 8 fewer bits alongside the
    # header.
    is_sf5_or_sf6 = spreading_factor <= 6
    sync_symbols = 6.25 if is_sf5_or_sf6 else 4.25

    bits = (
        8 * payload_size
        - 4 * spreading_factor
        + (0 if is_sf5_or_sf6 else 8)
        + (16 if crc else 0)
        + (20 if explicit_header else 0)
    )
    bits_per_block = 4 * (spreading_factor - (2 if low_data_rate_optimize else 0))
    blocks = max(-(-bits // bits_per_block), 0)  # ceiling division
    symbols_per_block = int(coding_rate[-1])
    payload_symbols = 8 + blocks * symbols_per_block

    return (preamble_symbols + sync_symbols + payload_symbols) * symbol_ms


def fsk_time_on_air_ms(
    payload_size: int,
    bit_rate_kbps: float = 50,
    preamble_bytes: int = 5,
    sync_word_bytes: int = 3,
    crc: bool = True,
) -> float:
    """Return the time on air, in milliseconds, of a variable-length FSK frame.

    The defaults are the ones LoRaWAN uses. Raises ``ValueError`` if a
    parameter is out of range.
    """
    _check_payload_size(payload_size)
    if bit_rate_kbps <= 0:
        raise ValueError(f"bit rate must be positive, got {bit_rate_kbps}")
    if preamble_bytes < 0 or sync_word_bytes < 0:
        raise ValueError("preamble and sync word lengths cannot be negative")

    length_field = 1
    total_bytes = (
        preamble_bytes
        + sync_word_bytes
        + length_field
        + payload_size
        + (2 if crc else 0)
    )
    return total_bytes * 8 / bit_rate_kbps


def _check_payload_size(payload_size: int) -> None:
    if not 0 <= payload_size <= MAX_PHY_PAYLOAD:
        raise ValueError(
            f"PHY payload must be 0 to {MAX_PHY_PAYLOAD} bytes, got {payload_size}"
        )

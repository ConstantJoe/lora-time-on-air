# lora-time-on-air

Calculates the time on air of LoRa and LoRaWAN frames, from Python or the
command line. Needs Python 3.9 or later and has no dependencies.

## Install

```bash
pip install -e .          # add [dev] for pytest: pip install -e '.[dev]'
```

## Command line

```bash
# LoRaWAN: 10-byte application payload at EU868 DR5
$ lora-time-on-air lorawan --region EU868 --data-rate 5 --payload 10
61.696 ms

# Raw LoRa: the payload is the whole PHY payload
$ lora-time-on-air lora --sf 12 --bw 125 --payload 23
1482.752 ms

# List the data rates and payload limits of a region
$ lora-time-on-air regions EU868
```

Add `--json` to `lorawan` or `lora` for machine-readable output, and `--help`
for all options. `python -m lora_time_on_air` also works.

## Python

```python
from lora_time_on_air import REGIONS, lora_time_on_air_ms, lorawan_time_on_air

result = lorawan_time_on_air("EU868", data_rate=5, payload_size=10)
result.time_on_air_ms   # 61.696
result.to_dict()        # JSON-serialisable

lora_time_on_air_ms(23, spreading_factor=12, bandwidth_khz=125)  # 1482.752

# To fill in a form
for dr in REGIONS["EU868"].data_rates_for("uplink"):
    print(dr.index, dr.label, dr.max_payload)
```

Invalid input raises `ValueError` with a message that can be shown to a user.

## Assumptions

- LoRaWAN frames are data frames with 13 bytes of overhead (including FPort),
  plus any FOpts. They use coding rate 4/5 and an 8-symbol preamble. Uplinks
  carry a PHY CRC and LoRa downlinks do not.
- Data rates and payload limits are from the LoRaWAN Regional Parameters,
  RP002-1.0.5. This includes its optional SF5 and SF6 data rates.
- SF5 and SF6 airtime uses the 8-symbol preamble that RP002-1.0.5 requires. Some
  Semtech drivers send at least 12 symbols at these spreading factors; use
  `lora --preamble 12` to calculate that.
- In US915 and AU915, a data rate number can mean different things for uplink and
  downlink. For example, US915 DR0 is SF10 / 125 kHz up and SF5 / 500 kHz down.
- Payload limits are for networks without repeaters. For AS923 and AU915 they
  assume the 400 ms uplink dwell-time limit is off; with it on, the real limits
  at low data rates are smaller.
- LR-FHSS data rates are not supported.

## Tests

```bash
pytest
```

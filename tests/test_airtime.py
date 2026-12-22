import pytest

from lora_time_on_air import fsk_time_on_air_ms, lora_time_on_air_ms


# SF7 to SF12 values agree with the airtime code in Semtech's LoRaMac-node, before
# its rounding up to whole milliseconds.
@pytest.mark.parametrize(
    "size, sf, bw, expected",
    [
        (23, 7, 125, 61.696),
        (23, 12, 125, 1482.752),
        (64, 12, 125, 2793.472),
        (24, 10, 125, 370.688),
        (255, 7, 125, 399.616),
        # SF5 and SF6 worked by hand from the SX1261/2 datasheet formula, with
        # 8 preamble + 6.25 sync + 8 header symbols + 5 per coded block.
        (23, 6, 125, (22.25 + 5 * 9) * 0.512),
        (23, 5, 125, (22.25 + 5 * 10) * 0.256),
    ],
)
def test_lora(size, sf, bw, expected):
    assert lora_time_on_air_ms(size, sf, bw) == pytest.approx(expected)


def test_doubling_bandwidth_halves_airtime_when_ldro_is_unchanged():
    assert lora_time_on_air_ms(30, 7, 250) == lora_time_on_air_ms(30, 7, 125) / 2


def test_low_data_rate_optimisation_is_automatic():
    def airtime(sf, bw, ldro=None):
        return lora_time_on_air_ms(50, sf, bw, low_data_rate_optimize=ldro)

    for sf, bw in [(11, 125), (12, 125), (12, 250)]:
        assert airtime(sf, bw) == airtime(sf, bw, True) != airtime(sf, bw, False)
    for sf, bw in [(10, 125), (11, 250), (12, 500)]:
        assert airtime(sf, bw) == airtime(sf, bw, False) != airtime(sf, bw, True)


def test_fsk():
    # 5 preamble + 3 sync + 1 length + 23 payload + 2 CRC bytes at 50 kbps
    assert fsk_time_on_air_ms(23) == pytest.approx(5.44)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"payload_size": -1},
        {"payload_size": 256},
        {"spreading_factor": 4},
        {"spreading_factor": 13},
        {"bandwidth_khz": 200},
        {"coding_rate": "4/9"},
        {"preamble_symbols": -1},
    ],
)
def test_invalid_lora_parameters(kwargs):
    with pytest.raises(ValueError):
        lora_time_on_air_ms(**{"payload_size": 10, "spreading_factor": 7, **kwargs})

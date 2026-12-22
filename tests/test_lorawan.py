import json

import pytest

from lora_time_on_air import REGIONS, lora_time_on_air_ms, lorawan_time_on_air


def test_adds_frame_overhead():
    result = lorawan_time_on_air("eu868", 5, 10)
    assert result.region == "EU868"
    assert result.phy_payload_size == 23
    assert result.time_on_air_ms == pytest.approx(61.696)


def test_downlink_has_no_crc():
    result = lorawan_time_on_air("EU868", 0, 10, direction="downlink")
    assert result.time_on_air_ms == lora_time_on_air_ms(23, 12, crc=False)


def test_fsk_data_rate():
    result = lorawan_time_on_air("EU868", 7, 10)
    assert result.modulation == "FSK"
    assert result.time_on_air_ms == pytest.approx(5.44)


def test_fopts_lengthen_the_frame_and_reduce_the_maximum_payload():
    assert lorawan_time_on_air("EU868", 0, 46, fopts_size=5).phy_payload_size == 64
    with pytest.raises(ValueError, match="maximum is 46"):
        lorawan_time_on_air("EU868", 0, 47, fopts_size=5)


def test_us915_uplinks_respect_the_400_ms_dwell_time():
    for dr in REGIONS["US915"].data_rates_for("uplink"):
        result = lorawan_time_on_air("US915", dr.index, dr.max_payload)
        assert result.time_on_air_ms <= 400


def test_every_data_rate_accepts_exactly_its_maximum_payload():
    for region in REGIONS.values():
        for dr in region.data_rates:
            for direction in dr.directions:
                args = (region.name, dr.index)
                lorawan_time_on_air(*args, dr.max_payload, direction)
                with pytest.raises(ValueError, match="too large"):
                    lorawan_time_on_air(*args, dr.max_payload + 1, direction)


@pytest.mark.parametrize(
    "args, message",
    [
        (("XX123", 0, 10), "unknown region"),
        (("US915", 9, 10), "not available"),
        (("US915", 1, 10, "downlink"), "not available"),
        (("CN470", 12, 10), "not available"),
        (("EU868", 0, 10, "sideways"), "direction"),
        (("EU868", 0, -1), "negative"),
        (("EU868", 0, 10, "uplink", 16), "FOpts"),
    ],
)
def test_invalid_input(args, message):
    with pytest.raises(ValueError, match=message):
        lorawan_time_on_air(*args)


@pytest.mark.parametrize(
    "region, direction, index, sf, bw",
    [
        *[
            (region, direction, index, sf, 125)
            for region in ("EU868", "EU433", "AS923", "IN865", "KR920", "RU864")
            for direction in ("uplink", "downlink")
            for index, sf in ((12, 6), (13, 5))
        ],
        ("US915", "uplink", 7, 6, 125),
        ("US915", "uplink", 8, 5, 125),
        ("AU915", "uplink", 9, 6, 125),
        ("AU915", "uplink", 10, 5, 125),
        *[
            (region, "downlink", index, sf, 500)
            for region in ("US915", "AU915")
            for index, sf in ((14, 6), (0, 5))
        ],
    ],
)
def test_sf5_and_sf6_data_rates(region, direction, index, sf, bw):
    result = lorawan_time_on_air(region, index, 242, direction)
    assert (result.spreading_factor, result.bandwidth_khz) == (sf, bw)


def test_same_index_can_differ_by_direction():
    uplink = lorawan_time_on_air("US915", 0, 10)
    downlink = lorawan_time_on_air("US915", 0, 10, "downlink")
    assert (uplink.spreading_factor, downlink.spreading_factor) == (10, 5)


def test_result_is_json_serialisable():
    result = lorawan_time_on_air("EU868", 5, 10)
    assert json.loads(json.dumps(result.to_dict()))["spreading_factor"] == 7

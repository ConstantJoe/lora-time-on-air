import json

import pytest

from lora_time_on_air.cli import main


def test_lorawan(capsys):
    assert main(["lorawan", "-r", "EU868", "-d", "DR5", "-p", "10"]) == 0
    assert capsys.readouterr().out == "61.696 ms\n"


def test_lorawan_json(capsys):
    main(["lorawan", "-r", "EU868", "-d", "5", "-p", "10", "--json"])
    assert json.loads(capsys.readouterr().out)["phy_payload_size"] == 23


def test_lora(capsys):
    main(["lora", "--sf", "12", "--bw", "125", "-p", "23"])
    assert capsys.readouterr().out == "1482.752 ms\n"


def test_regions(capsys):
    main(["regions", "us915"])
    out = capsys.readouterr().out
    assert "DR4 (SF8 / 500 kHz)" in out
    assert "EU868" not in out


def test_errors_are_reported_without_a_traceback(capsys):
    with pytest.raises(SystemExit) as error:
        main(["lorawan", "-r", "EU868", "-d", "0", "-p", "200"])
    assert error.value.code == 2
    assert "maximum is 51" in capsys.readouterr().err

"""Command-line interface."""

import argparse
import json
from typing import List, Optional

from .airtime import (
    BANDWIDTHS_KHZ,
    CODING_RATES,
    SPREADING_FACTORS,
    lora_time_on_air_ms,
)
from .lorawan import lorawan_time_on_air
from .regions import DIRECTIONS, REGIONS, UPLINK, get_region


def _data_rate(text: str) -> int:
    """Accept both ``5`` and ``DR5``."""
    return int(text.upper().removeprefix("DR"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lora-time-on-air",
        description="Calculate the time on air of LoRa and LoRaWAN frames.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    lorawan = commands.add_parser(
        "lorawan", help="LoRaWAN frame, from a region and data rate"
    )
    lorawan.add_argument("-r", "--region", required=True, help="e.g. EU868")
    lorawan.add_argument(
        "-d", "--data-rate", required=True, type=_data_rate, help="e.g. 5 or DR5"
    )
    lorawan.add_argument(
        "-p",
        "--payload",
        required=True,
        type=int,
        help="application payload in bytes, without LoRaWAN overhead",
    )
    lorawan.add_argument("--direction", choices=DIRECTIONS, default=UPLINK)
    lorawan.add_argument(
        "--fopts", type=int, default=0, help="bytes of MAC commands in the header"
    )
    lorawan.add_argument("--json", action="store_true", help="print JSON")
    lorawan.set_defaults(run=_run_lorawan)

    lora = commands.add_parser("lora", help="raw LoRa frame, from radio settings")
    lora.add_argument(
        "-s", "--sf", required=True, type=int, choices=SPREADING_FACTORS
    )
    lora.add_argument(
        "-b",
        "--bw",
        type=int,
        choices=BANDWIDTHS_KHZ,
        default=125,
        help="bandwidth in kHz (default: %(default)s)",
    )
    lora.add_argument(
        "-p",
        "--payload",
        required=True,
        type=int,
        help="whole PHY payload in bytes, including any protocol overhead",
    )
    lora.add_argument(
        "-c", "--cr", choices=CODING_RATES, default="4/5", help="coding rate"
    )
    lora.add_argument(
        "--preamble", type=int, default=8, help="symbols (default: %(default)s)"
    )
    lora.add_argument("--implicit-header", action="store_true")
    lora.add_argument("--no-crc", action="store_true")
    lora.add_argument("--json", action="store_true", help="print JSON")
    lora.set_defaults(run=_run_lora)

    regions = commands.add_parser("regions", help="list regions and data rates")
    regions.add_argument("region", nargs="?", help="show only this region")
    regions.set_defaults(run=_run_regions)

    return parser


def _run_lorawan(args: argparse.Namespace) -> None:
    result = lorawan_time_on_air(
        args.region, args.data_rate, args.payload, args.direction, args.fopts
    )
    if args.json:
        print(json.dumps(result.to_dict()))
    else:
        print(f"{result.time_on_air_ms:.3f} ms")


def _run_lora(args: argparse.Namespace) -> None:
    time_ms = lora_time_on_air_ms(
        args.payload,
        args.sf,
        args.bw,
        args.cr,
        args.preamble,
        explicit_header=not args.implicit_header,
        crc=not args.no_crc,
    )
    if args.json:
        print(json.dumps({"time_on_air_ms": time_ms}))
    else:
        print(f"{time_ms:.3f} ms")


def _run_regions(args: argparse.Namespace) -> None:
    regions = [get_region(args.region)] if args.region else REGIONS.values()
    for region in regions:
        print(region.name)
        for dr in region.data_rates:
            directions = "/".join(dr.directions)
            print(f"  {dr.label:<24} max {dr.max_payload:>3} bytes  {directions}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except ValueError as error:
        parser.error(str(error))
    return 0

"""Read the Energy and Bandwidth burn rates from a local java-tron node."""

import argparse
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path


def read_parameters(path: Path | None) -> dict:
    if path is not None:
        return json.loads(path.read_text(encoding="utf-8"))

    # Connect directly to loopback. Do not use an HTTP proxy or follow redirects.
    node = HTTPConnection("127.0.0.1", 8090, timeout=5)
    try:
        node.request("GET", "/wallet/getchainparameters")
        response = node.getresponse()
        if response.status != 200:
            raise ValueError(f"local node returned HTTP {response.status}")
        return json.load(response)
    finally:
        node.close()


def rates(payload: dict) -> tuple[int, int]:
    if not isinstance(payload, dict) or not isinstance(payload.get("chainParameter"), list):
        raise ValueError("expected a chainParameter array from /wallet/getchainparameters")

    fees = {}
    for entry in payload["chainParameter"]:
        if not isinstance(entry, dict):
            raise ValueError("expected a parameter object")
        key = entry.get("key")
        if key not in ("getEnergyFee", "getTransactionFee"):
            continue
        if key in fees:
            raise ValueError(f"duplicate chain parameter: {key}")
        # Proto3 can omit a zero value or represent an int64 as decimal text.
        value = entry.get("value", 0)
        if isinstance(value, str) and value.isascii() and value.isdecimal():
            value = int(value)
        if type(value) is not int or value < 0:
            raise ValueError(f"invalid rate for {key}")
        fees[key] = value

    for key in ("getEnergyFee", "getTransactionFee"):
        if key not in fees:
            raise ValueError(f"missing chain parameter: {key}")
    return fees["getEnergyFee"], fees["getTransactionFee"]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read TRON resource prices from http://127.0.0.1:8090/wallet/getchainparameters."
    )
    parser.add_argument(
        "--file", type=Path, help="Use a saved JSON response offline, skipping the node"
    )
    parser.add_argument(
        "--energy-deficit", type=int,
        help="Energy units missing after accounting for the caller's available Energy",
    )
    args = parser.parse_args()
    if args.energy_deficit is not None and args.energy_deficit < 0:
        parser.error("--energy-deficit must be nonnegative")
    try:
        energy, bandwidth = rates(read_parameters(args.file))
    except (OSError, HTTPException, ValueError) as error:
        parser.error(f"could not read resource fees: {error}")

    print(f"Energy (getEnergyFee): {energy} SUN/unit")
    print(f"Bandwidth (getTransactionFee): {bandwidth} SUN/unit")
    if args.energy_deficit is not None:
        burn = args.energy_deficit * energy
        whole, fraction = divmod(burn, 1_000_000)
        print(f"Estimated Energy burn: {burn} SUN ({whole}.{fraction:06d} TRX)")
        print("Excludes Bandwidth, account activation and other fees.")


if __name__ == "__main__":
    main()

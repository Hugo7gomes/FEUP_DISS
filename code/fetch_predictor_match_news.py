#!/usr/bin/env python3
"""Retrieve predictor match news JSON from zerozero.pt."""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


DEFAULT_APP_KEY = "7k9p2m4x8q3v6n1r5t0y9z2w7b8c4f6d"
ENDPOINT = (
    "https://www.zerozero.pt/api/v1/getPredictorMatchNews/"
    "AppKey/{app_key}/MatchID/{match_id}"
)


def fetch_match_news(match_id: str, app_key: str, timeout: float) -> object:
    """Request and decode the JSON response for one match."""
    url = ENDPOINT.format(
        app_key=quote(app_key, safe=""),
        match_id=quote(match_id, safe=""),
    )
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "FEUP-DISS/1.0",
        },
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            response_text = response.read().decode(charset)
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API request failed with HTTP {exc.code}: {details[:500]}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the API: {exc.reason}") from exc

    try:
        return json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"The endpoint did not return valid JSON: {response_text[:500]}"
        ) from exc


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Retrieve predictor match news JSON for a zerozero match."
    )
    parser.add_argument("match_id", help="zerozero match identifier")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help=(
            "output path; defaults to predictor_match_news_<match_id>.json. "
            "Use '-' to print only to standard output"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="request timeout in seconds (default: 20)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    app_key = os.environ.get("ZEROZERO_APP_KEY", DEFAULT_APP_KEY)

    try:
        data = fetch_match_news(args.match_id, app_key, args.timeout)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    formatted_json = json.dumps(data, ensure_ascii=False, indent=2)

    if args.output is not None and str(args.output) == "-":
        print(formatted_json)
        return 0

    output_path = args.output or Path(
        f"predictor_match_news_{args.match_id}.json"
    )
    output_path.write_text(formatted_json + "\n", encoding="utf-8")
    print(f"JSON saved to: {output_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

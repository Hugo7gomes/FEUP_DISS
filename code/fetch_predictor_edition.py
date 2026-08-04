#!/usr/bin/env python3
"""Fetch multiple zerozero.pt league editions and save each one as JSON."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API_URL = "https://www.zerozero.pt/api/v1/getPredictorEditionInfo"
DEFAULT_APP_KEY = "7k9p2m4x8q3v6n1r5t0y9z2w7b8c4f6d"
DEFAULT_EDITION_IDS = [
    1138, 1295, 1582, 2306, 8838, 15339, 22951, 47487, 58581, 70079,
    87508, 98399, 109369, 125220, 135717, 147383, 156405, 165864,
    175797, 187713, 201241, 218294,
]


def fetch_json(url: str, attempts: int = 3, timeout: float = 30.0) -> object:
    """Fetch and decode JSON, retrying temporary network/server failures."""
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; PredictorEditionFetcher/1.0)",
        },
    )

    for attempt in range(1, attempts + 1):
        try:
            with urlopen(request, timeout=timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return json.loads(response.read().decode(charset))
        except HTTPError as exc:
            # Retry server errors, but fail immediately for client errors.
            if exc.code < 500 or attempt == attempts:
                raise RuntimeError(f"HTTP {exc.code} while requesting {url}") from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt == attempts:
                raise RuntimeError(f"Could not fetch valid JSON from {url}: {exc}") from exc

        time.sleep(2 ** (attempt - 1))

    raise RuntimeError("Request failed unexpectedly")


def save_json_atomic(data: object, output_path: Path) -> None:
    """Write formatted JSON without leaving a partial file on failure."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(output_path)


def edition_filename(data: object, edition_id: int) -> str:
    """Build a standardized filename using the season in the edition name."""
    try:
        name = data["data"]["edition"]["name_edition"]  # type: ignore[index]
    except (KeyError, TypeError):
        name = None

    if isinstance(name, str):
        season_match = re.search(
            r"\b((?:19|20)\d{2})\s*[/_-]\s*((?:19|20)?\d{2})\b",
            name,
        )
        if season_match:
            start_year, end_year = season_match.groups()
            return f"Liga Portugal Betclic {start_year}-{end_year[-2:]}.json"

    # Keep an identifiable fallback if the API response has no recognizable season.
    return f"Liga Portugal Betclic edition-{edition_id}.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edition-ids",
        type=int,
        nargs="+",
        default=DEFAULT_EDITION_IDS,
        help="Edition IDs to fetch (default: all configured league editions)",
    )
    parser.add_argument(
        "--app-key",
        default=os.getenv("ZEROZERO_APP_KEY", DEFAULT_APP_KEY),
        help="API application key (or set ZEROZERO_APP_KEY)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("league_editions"),
        help="Directory for downloaded JSON files (default: league_editions)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    failures: list[tuple[int, str]] = []

    for position, edition_id in enumerate(args.edition_ids, start=1):
        url = f"{API_URL}/AppKey/{args.app_key}/EditionID/{edition_id}"
        try:
            data = fetch_json(url)
            output_path = args.output_dir / edition_filename(data, edition_id)
            save_json_atomic(data, output_path)
            print(
                f"[{position}/{len(args.edition_ids)}] "
                f"Saved edition {edition_id} to {output_path.resolve()}"
            )
        except RuntimeError as exc:
            failures.append((edition_id, str(exc)))
            print(f"[{position}/{len(args.edition_ids)}] Edition {edition_id} failed: {exc}")

        # Avoid sending all requests to the endpoint at once.
        if position < len(args.edition_ids):
            time.sleep(0.5)

    print(f"\nDownloaded {len(args.edition_ids) - len(failures)}/{len(args.edition_ids)} editions.")
    if failures:
        failed_ids = ", ".join(str(edition_id) for edition_id, _ in failures)
        raise SystemExit(f"Failed edition IDs: {failed_ids}")


if __name__ == "__main__":
    main()

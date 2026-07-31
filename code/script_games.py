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
DEFAULT_EDITION_ID = 201241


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
    """Build a safe filename from data.edition.name_edition."""
    try:
        name = data["data"]["edition"]["name_edition"]  # type: ignore[index]
    except (KeyError, TypeError):
        name = None

    if not isinstance(name, str) or not name.strip():
        name = f"predictor_edition_{edition_id}"

    # Slashes and other reserved filename characters cannot be used literally.
    safe_name = re.sub(r'[\\/:*?"<>|]+', "-", name.strip())
    safe_name = re.sub(r"\s+", " ", safe_name).strip(" .-")
    return f"{safe_name or f'predictor_edition_{edition_id}'}.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edition-id",
        type=int,
        default=DEFAULT_EDITION_ID,
        help=f"Edition ID to fetch (default: {DEFAULT_EDITION_ID})",
    )
    parser.add_argument(
        "--app-key",
        default=os.getenv("ZEROZERO_APP_KEY", DEFAULT_APP_KEY),
        help="API application key (or set ZEROZERO_APP_KEY)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output file (default: the edition name returned by the API)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    url = f"{API_URL}/AppKey/{args.app_key}/EditionID/{args.edition_id}"

    data = fetch_json(url)
    output_path = args.output or Path(edition_filename(data, args.edition_id))
    save_json_atomic(data, output_path)
    print(f"Saved edition {args.edition_id} JSON to {output_path.resolve()}")


if __name__ == "__main__":
    main()

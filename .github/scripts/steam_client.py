"""Validate app ids with Steam's public web APIs, no login or API key is needed"""

import json
import sys
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = 'https://api.steampowered.com'
RETRIES = 4


def _get(path: str, params: dict[str, Any]) -> dict[str, Any] | None:
    """Query the API

    Raises:
        ValueError: When Steam doesn't give a usable answer

    Returns:
        dict[str, Any] | None: The response, None if it was "404 Not Found"

    """
    request = Request(
        f'{API}/{path}/v1/?{urlencode(params)}',
        headers={'User-Agent': 'umu-protonfixes'},
    )
    error: Exception | None = None
    for attempt in range(RETRIES):
        if attempt:
            time.sleep(2**attempt)
        try:
            with urlopen(request, timeout=30) as resp:
                return json.load(resp)['response']
        except HTTPError as err:
            if err.code == 404:
                return None
            error = err
        except (URLError, TimeoutError, ConnectionError, KeyError, ValueError) as err:
            error = err
        print(f'Steam request failed: {error!r}', file=sys.stderr)

    raise ValueError(f'Error retrieving data from Steam: {path}') from error


class Steam:
    """Minimal client that allows app id validation"""

    def get_valid_appids(self, appids: set[int]) -> set[int]:
        """Queries Steam for the specified appids.

        Args:
            appids (set[int]): The app ids that should be validated

        Raises:
            ValueError: When the response is empty / unexpected

        Returns:
            set[int]: Only valid app ids will be returned

        """
        query = {
            'ids': [{'appid': appid} for appid in sorted(appids)],
            'context': {'language': 'english', 'country_code': 'US'},
        }
        resp = _get('IStoreBrowseService/GetItems', {'input_json': json.dumps(query)})
        items = (resp or {}).get('store_items')
        if not items:
            err = 'Error retrieving store items from Steam'
            raise ValueError(err)

        valid = {item['appid'] for item in items if item.get('success') == 1}

        # The store doesn't know games that were delisted or aren't sold in this region
        return valid | {x for x in appids - valid if self._has_player_count(x)}

    @staticmethod
    def _has_player_count(appid: int) -> bool:
        """Steam knows the number of players of every app, even if it was delisted"""
        resp = _get('ISteamUserStats/GetNumberOfCurrentPlayers', {'appid': appid})
        return resp is not None and resp.get('result') == 1

"""Optional Google Apps Script web-app connection."""

import httpx2 as httpx

SCRIPT_URL = "https://script.google.com/macros/s/AKfycbySYMQ837Qo53mfb5CPh28OFcMf9jjeORfszjQ7bMDh_30dj5d_97C6-G4PIJ18GSIQww/exec"


class SheetsError(Exception):
    pass


async def post_payload(url: str, token: str, payload: dict) -> dict:
    body = {"token": token, **payload}
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            response = await client.post(url, json=body)
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise SheetsError(str(exc)) from exc
    if not result.get("ok"):
        raise SheetsError(result.get("error", "The Sheets endpoint rejected the request."))
    return result


async def append_entry(url: str, token: str, entry: dict, catalogs: dict) -> None:
    await post_payload(url, token, {"action": "append", "entry": entry, "catalogs": catalogs})


async def update_entry(url: str, token: str, entry: dict) -> None:
    await post_payload(url, token, {"action": "update_entry", "entry": entry})


async def delete_entry(url: str, token: str, entry_id: str) -> None:
    await post_payload(url, token, {"action": "delete_entry", "entry_id": entry_id})


async def sync_catalogs(url: str, token: str, catalogs: dict) -> None:
    await post_payload(url, token, {"action": "sync_catalogs", "catalogs": catalogs})


async def pull_catalogs(url: str, token: str) -> dict:
    result = await post_payload(url, token, {"action": "pull_catalogs"})
    catalogs = result.get("catalogs")
    if not isinstance(catalogs, dict):
        raise SheetsError("The Sheets endpoint returned invalid customer/operator lists")
    return catalogs


async def test_connection(url: str, token: str) -> None:
    await post_payload(url, token, {"action": "ping"})

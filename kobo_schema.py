
import requests


def fetch_kobo_schema(server, token, asset_uid):

    url = (
        f"{server.rstrip('/')}/api/v2/assets/"
        f"{asset_uid}/"
    )

    response = requests.get(
        url,
        headers={
            "Authorization": f"Token {token}"
        },
        params={
            "format": "json"
        },
        timeout=60
    )

    response.raise_for_status()

    asset = response.json()

    content = asset.get("content")

    if not isinstance(content, dict):
        raise ValueError(
            "Kobo form content was not found."
        )

    return {
        "name": asset.get("name"),
        "survey": content.get("survey", []),
        "choices": content.get("choices", []),
        "settings": content.get("settings", {}),
        "translations": content.get(
            "translations", []
        )
    }

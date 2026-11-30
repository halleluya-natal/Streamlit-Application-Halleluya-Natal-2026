import requests


def test_kobo_connection(server, token, asset_uid):

    url = (
        f"{server.rstrip('/')}/api/v2/assets/"
        f"{asset_uid}/data/"
    )

    headers = {
        "Authorization": f"Token {token}"
    }

    response = requests.get(
        url,
        headers=headers,
        params={
            "format": "json",
            "limit": 1
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()

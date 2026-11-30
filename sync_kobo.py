
import os
import requests

from datetime import datetime, timezone
from supabase import create_client
from urllib.parse import urljoin, urlsplit


# CONFIGURATION

KOBO_PAGE_SIZE = 500
SUPABASE_BATCH_SIZE = 200


# TEST KOBO CONNECTION

def test_kobo_connection(server, token, asset_uid):

    url = (
        f"{server.rstrip('/')}/api/v2/assets/"
        f"{asset_uid}/data/"
    )

    response = requests.get(
        url,
        headers={
            "Authorization": f"Token {token}"
        },
        params={
            "format": "json",
            "limit": 1
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# RETRIEVE ALL KOBO SUBMISSIONS

def fetch_kobo_data(server, token, asset_uid):

    url = (
        f"{server.rstrip('/')}/api/v2/assets/"
        f"{asset_uid}/data/"
    )

    headers = {
        "Authorization": f"Token {token}"
    }

    params = {
        "format": "json",
        "limit": KOBO_PAGE_SIZE
    }

    submissions = []

    while url:

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        submissions.extend(data["results"])

        next_url = data.get("next")

        if next_url:

            url = urljoin(url, next_url)

            if (
                urlsplit(url).netloc
                != urlsplit(server).netloc
                or urlsplit(url).scheme != "https"
            ):
                raise ValueError(
                    "Unexpected Kobo pagination URL"
                )

        else:
            url = None

        params = None

    return submissions


# PREPARE RECORDS FOR SUPABASE

def prepare_records(submissions):

    records = []

    sync_time = datetime.now(
        timezone.utc
    ).isoformat()

    for submission in submissions:

        record = {
            "kobo_id": submission["_id"],
            "submission_uuid": submission.get("_uuid"),
            "source": "kobo",
            "submitted_at": submission.get(
                "_submission_time"
            ),
            "raw_data": submission,
            "synced_at": sync_time
        }

        records.append(record)

    return records


# SAVE RECORDS TO SUPABASE

def save_to_supabase(supabase, records):

    total_processed = 0

    for start in range(
        0,
        len(records),
        SUPABASE_BATCH_SIZE
    ):

        batch = records[
            start:start + SUPABASE_BATCH_SIZE
        ]

        (
            supabase
            .table("raw_submissions")
            .upsert(
                batch,
                on_conflict="kobo_id",
                default_to_null=False,
                returning="minimal"
            )
            .execute()
        )

        total_processed += len(batch)

    return total_processed


# COMPLETE SYNCHRONIZATION

def synchronize_kobo(
    supabase,
    server,
    token,
    asset_uid
):

    submissions = fetch_kobo_data(
        server,
        token,
        asset_uid
    )

    records = prepare_records(submissions)

    processed = save_to_supabase(
        supabase,
        records
    )

    return {
        "kobo_submissions": len(submissions),
        "processed_records": processed
    }


# STANDALONE EXECUTION
# For future automatic synchronization on Render

if __name__ == "__main__":

    supabase = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_KEY"]
    )

    result = synchronize_kobo(
        supabase=supabase,
        server=os.environ["KOBO_SERVER"],
        token=os.environ["KOBO_TOKEN"],
        asset_uid=os.environ["KOBO_ASSET_UID"]
    )

    print(result)

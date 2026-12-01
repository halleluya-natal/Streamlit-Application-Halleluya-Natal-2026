
from datetime import datetime, timezone


# CREATE

def create_record(supabase, data):

    if not isinstance(data, dict):
        raise ValueError("Record must be a JSON object.")

    return (
        supabase
        .table("raw_submissions")
        .insert({
            "source": "manual",
            "submitted_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "raw_data": data
        })
        .execute()
    )


# READ ALL RECORDS WITH PAGINATION

def get_records(
    supabase,
    deleted=False,
    source=None,
    page=0,
    page_size=50
):

    if deleted:

        query = (
            supabase
            .table("raw_submissions")
            .select("*", count="exact")
            .not_.is_("deleted_at", "null")
        )

    else:

        query = (
            supabase
            .table("treated_submissions")
            .select("*", count="exact")
        )

    if source:

        query = query.eq("source", source)

    start = page * page_size

    return (
        query
        .order("id")
        .range(start, start + page_size - 1)
        .execute()
    )


# READ ONE RECORD

def get_record(supabase, record_id):

    response = (
        supabase
        .table("treated_submissions")
        .select("*")
        .eq("id", record_id)
        .limit(1)
        .execute()
    )

    if response.data:
        return response.data[0]

    return None


# UPDATE USING CORRECTIONS

def update_record(
    supabase,
    record_id,
    corrections
):

    if not isinstance(corrections, dict):
        raise ValueError(
            "Corrections must be a JSON object."
        )

    if get_record(supabase, record_id) is None:
        raise ValueError("Active record not found.")

    return (
        supabase
        .table("editor_corrections")
        .upsert({
            "submission_id": record_id,
            "corrections": corrections,
            "updated_at": datetime.now(
                timezone.utc
            ).isoformat()
        }, on_conflict="submission_id")
        .execute()
    )


# SOFT DELETE

def delete_record(supabase, record_id):

    return (
        supabase
        .table("raw_submissions")
        .update({
            "deleted_at": datetime.now(
                timezone.utc
            ).isoformat()
        })
        .eq("id", record_id)
        .is_("deleted_at", "null")
        .execute()
    )


# RESTORE

def restore_record(supabase, record_id):

    return (
        supabase
        .table("raw_submissions")
        .update({
            "deleted_at": None
        })
        .eq("id", record_id)
        .not_.is_("deleted_at", "null")
        .execute()
    )


# COUNT RECORDS

def count_records(
    supabase,
    source=None,
    deleted=False
):

    query = (
        supabase
        .table("raw_submissions")
        .select(
            "id",
            count="exact",
            head=True
        )
    )

    if deleted:
        query = query.not_.is_(
            "deleted_at", "null"
        )
    else:
        query = query.is_(
            "deleted_at", "null"
        )

    if source:
        query = query.eq("source", source)

    return query.execute().count or 0


# ==================================================
# ADVANCED RECORD SEARCH
# ==================================================

def search_records(
    supabase,
    search="",
    source=None,
    quero_mais=None,
    lives_in_natal=None,
    neighborhood=None,
    rn_city=None,
    state=None,
    mission=None,
    first_time=None,
    event_space=None,
    page=0,
    page_size=50
):

    params = {
        "p_search": search.strip(),
        "p_source": source,
        "p_quero_mais": quero_mais,
        "p_lives_in_natal": lives_in_natal,
        "p_neighborhood": neighborhood,
        "p_rn_city": rn_city,
        "p_state": state,
        "p_mission": mission,
        "p_first_time": first_time,
        "p_event_space": event_space,
        "p_page": page,
        "p_page_size": page_size
    }

    response = (
        supabase
        .rpc(
            "search_submissions",
            params
        )
        .execute()
    )

    return response.data

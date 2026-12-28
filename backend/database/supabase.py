import os


def create_supabase_adapter():
    # TODO(Prompt 2): Create a Supabase client.
    return {
        "kind": "supabase",
        "status": "not-connected",
        "configured": bool(
            os.getenv("SUPABASE_URL")
            and os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        ),
    }


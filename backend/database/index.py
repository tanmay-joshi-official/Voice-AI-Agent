from database.mongodb_atlas import create_mongodb_atlas_adapter
from database.supabase import create_supabase_adapter


def create_database_adapters():
    return {
        "supabase": create_supabase_adapter(),
        "mongodb_atlas": create_mongodb_atlas_adapter(),
    }


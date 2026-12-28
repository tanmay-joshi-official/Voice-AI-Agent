import os


def create_mongodb_atlas_adapter():
    # TODO(Prompt 2): Create a PyMongo client.
    return {
        "kind": "mongodb-atlas",
        "status": "not-connected",
        "configured": bool(os.getenv("MONGODB_ATLAS_URI")),
    }


import json
import os
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from pymongo import MongoClient


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class CallPersistence:
    def __init__(self):
        self.supabase_url = self._normalize_supabase_url(
            os.getenv("SUPABASE_URL")
        )
        self.mongodb_uri = os.getenv("MONGODB_ATLAS_URI")
        self.mongodb_database = os.getenv("MONGODB_ATLAS_DB", "voice_ai_agent")

        if not self.supabase_url:
            raise RuntimeError("SUPABASE_URL is required for call persistence")
        if not self.mongodb_uri:
            raise RuntimeError("MONGODB_ATLAS_URI is required for call persistence")

        self.mongo_client = MongoClient(
            self.mongodb_uri,
            serverSelectionTimeoutMS=5000,
        )

    @staticmethod
    def _normalize_supabase_url(url):
        if not url:
            return None
        parsed = urlparse(url)
        query = [
            (key, value)
            for key, value in parse_qsl(parsed.query)
            if key != "pgbouncer"
        ]
        return urlunparse(parsed._replace(query=urlencode(query)))

    def persist_call_event(self, event):
        self._insert_supabase_event(event)
        self._upsert_mongo_call(event)

    def load_call(self, call_id):
        collection = self.mongo_client[self.mongodb_database]["callDocuments"]
        document = collection.find_one(
            {"callId": call_id},
            {"_id": 0, "callId": 1, "caseNumber": 1, "transcript": 1},
        )
        if not document:
            raise LookupError(f"Call {call_id} was not found")
        return document

    def persist_extracted_details(
        self,
        call_id,
        case_number,
        details,
        raw_text,
        input_type,
        transcript,
    ):
        with psycopg.connect(self.supabase_url, autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO extracted_details (
                        call_id,
                        case_number,
                        raw_text,
                        input_type,
                        details,
                        transcript
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        %s::jsonb, %s::jsonb
                    )
                    ON CONFLICT (call_id)
                    DO UPDATE SET
                        case_number = EXCLUDED.case_number,
                        raw_text = EXCLUDED.raw_text,
                        input_type = EXCLUDED.input_type,
                        details = EXCLUDED.details,
                        transcript = EXCLUDED.transcript,
                        updated_at = NOW()
                    """,
                    (
                        call_id,
                        case_number,
                        raw_text,
                        input_type,
                        json.dumps(details),
                        json.dumps(transcript),
                    ),
                )

        collection = self.mongo_client[self.mongodb_database]["callDocuments"]
        collection.update_one(
            {"callId": call_id},
            {
                "$set": {
                    "extractedDetails": details,
                    "transcript": transcript,
                    "latestState": details["route"],
                    "updatedAt": now_iso(),
                }
            },
            upsert=True,
        )

    def _insert_supabase_event(self, event):
        with psycopg.connect(self.supabase_url, autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO call_events (
                        call_id,
                        case_number,
                        event_type,
                        state,
                        outcome,
                        raw_value,
                        transcript,
                        metadata
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s::jsonb, %s::jsonb
                    )
                    """,
                    (
                        event["callId"],
                        event["caseNumber"],
                        event["eventType"],
                        event["state"],
                        event.get("outcome"),
                        event.get("rawValue"),
                        json.dumps(event["transcript"]),
                        json.dumps(event["metadata"]),
                    ),
                )

    def _upsert_mongo_call(self, event):
        collection = self.mongo_client[self.mongodb_database]["callDocuments"]
        collection.update_one(
            {"callId": event["callId"]},
            {
                "$set": {
                    "caseNumber": event["caseNumber"],
                    "transcript": event["transcript"],
                    "latestState": event["state"],
                    "latestOutcome": event.get("outcome"),
                    "updatedAt": event["createdAt"],
                },
                "$push": {
                    "events": {
                        "eventType": event["eventType"],
                        "state": event["state"],
                        "outcome": event.get("outcome"),
                        "rawValue": event.get("rawValue"),
                        "createdAt": event["createdAt"],
                    }
                },
            },
            upsert=True,
        )


def create_call_persistence():
    return CallPersistence()

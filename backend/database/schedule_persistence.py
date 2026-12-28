import json
import os
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from pymongo import MongoClient

DATA_DIRECTORY = Path(__file__).resolve().parents[1] / "mock-data"


def normalize_supabase_url(url):
    if not url:
        return None
    parsed = urlparse(url)
    query = [
        (key, value)
        for key, value in parse_qsl(parsed.query)
        if key != "pgbouncer"
    ]
    return urlunparse(parsed._replace(query=urlencode(query)))


class SchedulePersistence:
    def __init__(self):
        self.supabase_url = normalize_supabase_url(os.getenv("SUPABASE_URL"))
        self.mongodb_uri = os.getenv("MONGODB_ATLAS_URI")
        self.mongodb_database = os.getenv("MONGODB_ATLAS_DB", "voice_ai_agent")

        if not self.supabase_url:
            raise RuntimeError("SUPABASE_URL is required for schedule persistence")
        if not self.mongodb_uri:
            raise RuntimeError(
                "MONGODB_ATLAS_URI is required for schedule persistence"
            )

        self.mongo_client = MongoClient(
            self.mongodb_uri,
            serverSelectionTimeoutMS=5000,
        )

    def persist_schedule_run(self, result):
        self._persist_supabase(result)
        self._persist_mongodb(result)

    def _persist_supabase(self, result):
        visits, technicians, waiting_list = self._load_mock_data()
        with psycopg.connect(
            self.supabase_url,
            autocommit=False,
            prepare_threshold=None,
        ) as connection:
            with connection.cursor() as cursor:
                self._seed_relational_data(
                    cursor,
                    visits,
                    technicians,
                    waiting_list,
                )
                cursor.execute("DELETE FROM final_schedule")

                for row in result["schedule"]:
                    if row["status"] not in {"booked", "blocked"}:
                        continue
                    cursor.execute(
                        """
                        INSERT INTO final_schedule (
                            schedule_id,
                            visit_id,
                            technician_id,
                            slot_start,
                            status,
                            reason,
                            source_id,
                            customer_name,
                            source
                        )
                        VALUES (
                            %s, %s, %s, %s::timestamptz,
                            %s, %s, %s, %s, %s
                        )
                        """,
                        (
                            f"{result['runId']}:{row['sourceId']}",
                            row["visitId"],
                            row["technicianId"],
                            row["slot"],
                            row["status"],
                            row["reason"],
                            row["sourceId"],
                            row["customerName"],
                            row["source"],
                        ),
                    )

                for decision in result["decisions"]:
                    cursor.execute(
                        """
                        INSERT INTO decision_logs (
                            run_id,
                            visit_id,
                            decision,
                            handoff_required,
                            reason,
                            metadata
                        )
                        VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                        """,
                        (
                            result["runId"],
                            decision["visitId"],
                            decision["outcome"],
                            decision["handoffRequired"],
                            decision["reason"],
                            json.dumps(decision),
                        ),
                    )

                for opt_out in result["optOuts"]:
                    cursor.execute(
                        """
                        INSERT INTO opt_outs (
                            visit_id,
                            customer_name,
                            reason
                        )
                        VALUES (%s, %s, %s)
                        ON CONFLICT (visit_id)
                        DO UPDATE SET
                            customer_name = EXCLUDED.customer_name,
                            reason = EXCLUDED.reason,
                            opted_out_at = NOW()
                        """,
                        (
                            opt_out["visitId"],
                            opt_out["customerName"],
                            opt_out["reason"],
                        ),
                    )

    @staticmethod
    def _load_mock_data():
        with (DATA_DIRECTORY / "visits.json").open(encoding="utf-8") as file:
            visits = json.load(file)
        with (DATA_DIRECTORY / "technicians.json").open(encoding="utf-8") as file:
            technicians = json.load(file)
        with (DATA_DIRECTORY / "waiting-list.json").open(encoding="utf-8") as file:
            waiting_list = json.load(file)
        return visits, technicians, waiting_list

    @staticmethod
    def _seed_relational_data(cursor, visits, technicians, waiting_list):
        for technician in technicians:
            cursor.execute(
                """
                INSERT INTO technicians (
                    technician_id,
                    name,
                    specialties,
                    active
                )
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (technician_id)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    specialties = EXCLUDED.specialties,
                    active = EXCLUDED.active
                """,
                (
                    technician["technicianId"],
                    technician["name"],
                    technician["specialties"],
                    technician["active"],
                ),
            )

        for visit in visits:
            customer_id = f"CUST-{visit['visitId']}"
            cursor.execute(
                """
                INSERT INTO customers (
                    customer_id,
                    name,
                    phone,
                    preferred_language
                )
                VALUES (%s, %s, %s, 'en')
                ON CONFLICT (customer_id)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    phone = EXCLUDED.phone
                """,
                (
                    customer_id,
                    visit["customerName"],
                    visit["phone"],
                ),
            )
            cursor.execute(
                """
                INSERT INTO visits (
                    visit_id,
                    customer_id,
                    technician_id,
                    appliance,
                    scheduled_at,
                    status
                )
                VALUES (%s, %s, %s, %s, %s::timestamptz, %s)
                ON CONFLICT (visit_id)
                DO UPDATE SET
                    customer_id = EXCLUDED.customer_id,
                    technician_id = EXCLUDED.technician_id,
                    appliance = EXCLUDED.appliance,
                    scheduled_at = EXCLUDED.scheduled_at,
                    status = EXCLUDED.status
                """,
                (
                    visit["visitId"],
                    customer_id,
                    visit["technicianId"],
                    visit["appliance"],
                    visit["scheduledAt"],
                    visit["status"],
                ),
            )

        for waiting in waiting_list:
            customer_id = f"CUST-{waiting['waitingId']}"
            cursor.execute(
                """
                INSERT INTO customers (
                    customer_id,
                    name,
                    phone,
                    preferred_language
                )
                VALUES (%s, %s, %s, 'en')
                ON CONFLICT (customer_id)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    phone = EXCLUDED.phone
                """,
                (
                    customer_id,
                    waiting["customerName"],
                    waiting["phone"],
                ),
            )
            cursor.execute(
                """
                INSERT INTO waiting_list (
                    waiting_id,
                    customer_id,
                    appliance,
                    preferred_slot,
                    priority
                )
                VALUES (%s, %s, %s, %s::timestamptz, %s)
                ON CONFLICT (waiting_id)
                DO UPDATE SET
                    customer_id = EXCLUDED.customer_id,
                    appliance = EXCLUDED.appliance,
                    preferred_slot = EXCLUDED.preferred_slot,
                    priority = EXCLUDED.priority
                """,
                (
                    waiting["waitingId"],
                    customer_id,
                    waiting["appliance"],
                    waiting["preferredSlot"],
                    waiting["priority"],
                ),
            )

    def _persist_mongodb(self, result):
        database = self.mongo_client[self.mongodb_database]
        database["scheduleRuns"].insert_one(
            {
                "runId": result["runId"],
                "createdAt": result["createdAt"],
                "summary": result["summary"],
                "decisions": result["decisions"],
                "schedule": result["schedule"],
                "handoffs": result["handoffs"],
                "optOuts": result["optOuts"],
            }
        )

        for decision in result["decisions"]:
            database["decisionLogs"].insert_one(
                {
                    "runId": result["runId"],
                    "visitId": decision["visitId"],
                    "customerName": decision["customerName"],
                    "decisionLog": {
                        "decision": decision["outcome"],
                        "reason": decision["reason"],
                        "handoffRequired": decision["handoffRequired"],
                        "urgent": decision["outcome"] == "urgent",
                    },
                    "createdAt": result["createdAt"],
                }
            )


def create_schedule_persistence():
    return SchedulePersistence()

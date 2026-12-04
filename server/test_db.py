"""Integration check against an isolated schema on the running local database."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import psycopg
from app import ROOT, app, initialize


def test_transactions():
    schema = "test_" + uuid4().hex
    params = dict(
        host="127.0.0.1",
        port=55432,
        dbname="postgres",
        user="desk",
        password=(ROOT.parent / "supplydesk-data/password").read_text(),
    )
    base = "http://127.0.0.1:8080"

    def post(rev, role, kind, **fields):
        return app.test_client().post(
            "/api/state",
            base_url=base,
            headers={"Origin": base},
            json=dict(revision=rev, role=role, kind=kind, **fields),
        )

    with psycopg.connect(**params, autocommit=True) as admin:
        admin.execute("CREATE SCHEMA " + schema)
        try:
            app.config["DB"] = dict(**params, options="-csearch_path=" + schema)
            initialize()
            staff = "Supply staff"
            ref = post(
                0, "Requester", "Submitted", lines=[[0, 1], [3, 1]], reason="Demo"
            ).json["data"]["req"][0]["id"]
            assert post(1, staff, "Approved", id=ref, reason="OK").status_code == 400
            approved = post(1, "Supervisor", "Approved", id=ref, reason="OK").json
            assert approved["data"]["items"][0]["q"] == 62

            def release(rev):
                return post(
                    rev,
                    staff,
                    "Released",
                    id=ref,
                    codes=["SUP-001", "SUP-004"],
                    confirmed=True,
                ).status_code

            assert release(2) == 400
            assert app.test_client().get("/api/state", base_url=base).json == approved
            assert post(2, staff, "Receipt", i=3, q=1, reason="Demo").status_code == 200
            with ThreadPoolExecutor(2) as pool:
                assert sorted(pool.map(release, [3, 3])) == [200, 409]
            assert release(4) == 400
            initialize()
            saved = app.test_client().get("/api/state", base_url=base).json
            assert saved["revision"] == 4 and saved["data"]["items"][0]["q"] == 61
            print("PostgreSQL transaction checks passed")
        finally:
            admin.execute("DROP SCHEMA " + schema + " CASCADE")


if __name__ == "__main__":
    test_transactions()

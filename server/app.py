import json
import time
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from flask import Flask, request, jsonify

ROOT = Path(__file__).resolve().parents[1]
app = Flask(__name__, static_folder=None)
app.config.update(TRUSTED_HOSTS=["127.0.0.1"], MAX_CONTENT_LENGTH=16384)


def initialize():
    with psycopg.connect(**app.config["DB"]) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS supplydesk (
            id integer PRIMARY KEY CHECK (id = 1),
            revision bigint NOT NULL,
            records jsonb NOT NULL)""")
        seed = json.loads((ROOT / "server/seed.json").read_text("utf8"))
        offset = int(time.time() * 1000) - seed["req"][0]["t"]
        for row in seed["req"] + seed["log"]:
            row["t"] += offset
        conn.execute(
            "INSERT INTO supplydesk VALUES (1,0,%s) ON CONFLICT DO NOTHING",
            (Jsonb(seed),),
        )


@app.get("/")
def index():
    html = (ROOT / "dist/index.html").read_text("utf8")
    return html.replace("<script>", "<script>window.postgresMode=true;\n", 1)


def require(condition, message="Invalid command or demo role"):
    if not condition:
        raise ValueError(message)


def apply(data, c):
    role, kind = c["role"], c["kind"]
    items, requests = data["items"], data["req"]
    t = int(time.time() * 1000)

    def log(action, ref, **fields):
        data["log"].insert(0, dict(type=action, ref=ref, t=t, r=role, **fields))

    def validate(i, q):
        require(type(i) is int and 0 <= i < len(items))
        require(type(q) is int and abs(q) <= 99999)
        return items[i]

    if kind != "Released":
        reason = c["reason"]
        require(
            isinstance(reason, str)
            and reason.strip()
            and len(reason) <= 160
            and "\0" not in reason
        )
        reason = reason.strip()

    if kind == "Submitted":
        lines = c["lines"]
        require(
            role == "Requester"
            and isinstance(lines, list)
            and 0 < len(lines) <= len(items)
        )
        seen = set()
        for pair in lines:
            require(isinstance(pair, list) and len(pair) == 2)
            i, q = pair
            validate(i, q)
            require(q > 0 and i not in seen)
            seen.add(i)
        ref = "REQ-" + str(1001 + len(requests))
        requests.insert(
            0, dict(id=ref, t=t, d="Registrar", why=reason, a=lines, s="Pending")
        )
        log(kind, ref)
    elif kind in ("Receipt", "Adjustment", "Change minimum"):
        require(role == "Supply staff")
        i, q = c["i"], c["q"]
        item = validate(i, q)
        if kind == "Change minimum":
            require(q >= 0)
            log(f"Minimum {item['min']} → {q}", reason, i=i)
            item["min"] = q
        else:
            require(q != 0 and (kind == "Adjustment" or q > 0) and item["q"] + q >= 0)
            item["q"] += q
            log(kind, reason, i=i, q=q)
    else:
        ref = c["id"]
        row = next((r for r in requests if r["id"] == ref), None)
        require(row is not None)
        if kind == "Released":
            require(
                role == "Supply staff"
                and row["s"] == "Approved"
                and c["confirmed"] is True
            )
            require(
                c["codes"] == [f"SUP-{i+1:03}" for i, q in row["a"]], "Code mismatch"
            )
            for i, q in row["a"]:
                require(items[i]["q"] >= q, "Insufficient stock")
                items[i]["q"] -= q
                log("Issue", ref, i=i, q=-q)
        else:
            require(
                role == "Supervisor"
                and row["s"] == "Pending"
                and kind in ("Approved", "Rejected")
            )
            row["note"] = reason
        row["s"] = kind
        log(kind, ref)


@app.route("/api/state", methods=["GET", "POST"])
def state():
    write = request.method == "POST"
    if write and request.headers.get("Origin") != "http://127.0.0.1:8080":
        return jsonify(error="Origin rejected"), 403
    try:
        with psycopg.connect(**app.config["DB"]) as conn:
            rev, data = conn.execute(
                "SELECT revision, records FROM supplydesk WHERE id=1"
                + (" FOR UPDATE" if write else "")
            ).fetchone()
            if write:
                c = request.get_json()
                if type(c["revision"]) is not int or c["revision"] != rev:
                    return (
                        jsonify(
                            error="Records changed. Reload and review before retrying."
                        ),
                        409,
                    )
                apply(data, c)
                rev += 1
                conn.execute(
                    "UPDATE supplydesk SET revision=%s, records=%s WHERE id=1",
                    (rev, Jsonb(data)),
                )
        return jsonify(revision=rev, data=data), 200, {"Cache-Control": "no-store"}
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify(error=str(exc)), 400
    except psycopg.Error:
        return jsonify(error="Database unavailable. Reload to verify records."), 503

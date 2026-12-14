"""
ch-agent-onboarding: a small MCP server that lets an AI agent go from
"nothing" to "first value" on ClickHouse with no human clicking through a console.

Tools (what an agent sees):
  provision_service   Create a ClickHouse Cloud service via the Cloud API (dry-run by default)
  connect             Point the server at a ClickHouse Cloud service (or use local chDB)
  load_sample_data    Create + fill a synthetic product-events table
  activation_funnel   Signup -> first value funnel, computed in ClickHouse SQL
  run_query           Read-only SQL, with row limits
  session_report      Time-to-first-query for this session (the activation metric)
Run:  python server.py          (stdio MCP server)
"""
import json, os, time
import requests
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ch-agent-onboarding")

# ---------- onboarding instrumentation: how long does each step take? ----------
_T0 = time.time()
_log = []
def _mark(step, ok=True):
    """Record when each onboarding step finished, in seconds since the server started."""
    _log.append({"step": step, "ok": ok, "seconds": round(time.time() - _T0, 2)})
CLOUD_API = "https://api.clickhouse.cloud/v1"


# ---------- backends: local chDB (zero setup) or a ClickHouse Cloud service ----------
class LocalBackend:
    name = "local-chdb"

    def __init__(self):
        from chdb import session
        self.s = session.Session()

    def query(self, sql: str, fmt="JSONEachRow") -> str:
        return str(self.s.query(sql, fmt))


class CloudBackend:
    name = "clickhouse-cloud"

    def __init__(self, host, user, password):
        self.url, self.auth = f"https://{host}:8443/", (user, password)

    def query(self, sql: str, fmt="JSONEachRow") -> str:
        r = requests.post(self.url, params={"default_format": fmt},
                          data=sql.encode(), auth=self.auth, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"ClickHouse error {r.status_code}: {r.text[:300]}")
        return r.text


_backend = None
def backend():
    global _backend
    if _backend is None:
        _backend = LocalBackend()
    return _backend


def _rows(text):
    return [json.loads(l) for l in text.splitlines() if l.strip()]


# ---------- tools ----------
@mcp.tool()
def provision_service(name: str, provider: str = "aws", region: str = "us-east-1",
                      allowed_cidr: str = "0.0.0.0/0", dry_run: bool = True) -> dict:
    """Create a ClickHouse Cloud service. Needs CLICKHOUSE_CLOUD_ORG_ID,
    CLICKHOUSE_CLOUD_KEY_ID and CLICKHOUSE_CLOUD_KEY_SECRET (an API key made in the
    Cloud console). dry_run=True (default) returns the request without sending it."""
    org = os.environ.get("CLICKHOUSE_CLOUD_ORG_ID", "<ORG_ID>")
    body = {"name": name, "provider": provider, "region": region,
            "ipAccessList": [{"source": allowed_cidr, "description": "agent-provisioned"}]}
    url = f"{CLOUD_API}/organizations/{org}/services"
    if dry_run:
        _mark("provision_service_dry_run")
        return {"dry_run": True, "POST": url, "body": body,
                "note": "Set dry_run=false to actually create the service (this can incur cost)."}
    key, secret = os.environ.get("CLICKHOUSE_CLOUD_KEY_ID"), os.environ.get("CLICKHOUSE_CLOUD_KEY_SECRET")
    if not (key and secret and org != "<ORG_ID>"):
        return {"error": "Missing CLICKHOUSE_CLOUD_ORG_ID / _KEY_ID / _KEY_SECRET env vars."}
    r = requests.post(url, json=body, auth=(key, secret), timeout=60)
    out = r.json() if r.content else {}
    # The service starts asynchronously; the password is returned once, so surface it carefully.
    return {"status_code": r.status_code, "result": out,
            "next": "Wait for the service to reach 'running', then call connect(host, user, password)."}


@mcp.tool()
def connect(host: str = "", user: str = "default", password: str = "") -> dict:
    """Use a ClickHouse Cloud service (host like abc123.us-east-1.aws.clickhouse.cloud).
    Call with no arguments to use the built-in local chDB engine instead."""
    global _backend
    _backend = CloudBackend(host, user, password) if host else LocalBackend()
    v = _rows(_backend.query("SELECT version() AS version"))[0]["version"]
    _mark("connect")
    return {"backend": _backend.name, "clickhouse_version": v}


@mcp.tool()
def load_sample_data(users: int = 5000, reset: bool = True) -> dict:
    """Create and fill `onboarding_events` with synthetic signup-to-activation events,
    so there is something real to query within seconds."""
    b = backend()
    if reset:
        b.query("DROP TABLE IF EXISTS onboarding_events")
    b.query("""CREATE TABLE IF NOT EXISTS onboarding_events (
        user_id UInt32, ts DateTime, event LowCardinality(String), channel LowCardinality(String)
    ) ENGINE = MergeTree ORDER BY (user_id, ts)""")
    # Each user progresses through the funnel with decreasing probability.
    b.query(f"""INSERT INTO onboarding_events
    WITH number AS user_id, toDateTime('2026-01-01 00:00:00') + cityHash64(user_id, 't') % 8000000 AS t0,
         arrayElement(['docs','github','search','agent'], 1 + cityHash64(user_id, 'c') % 4) AS ch
    SELECT user_id, t0 + st * 60, ev, ch FROM (
      SELECT user_id, t0, ch, arrayJoin([
        (0,'signup', 1.0), (5,'service_created', 0.72), (12,'data_loaded', 0.48),
        (20,'first_query', 0.37), (60*24*2,'returned_day2', 0.21)]) AS step,
        step.1 AS st, step.2 AS ev, step.3 AS p
      FROM numbers({int(users)}) WHERE 1)
    WHERE (cityHash64(user_id) % 10000) / 10000 < p""")
    n = _rows(b.query("SELECT count() AS events, uniqExact(user_id) AS users FROM onboarding_events"))[0]
    _mark("load_sample_data")
    return {"table": "onboarding_events", **n}


@mcp.tool()
def activation_funnel(by_channel: bool = False) -> list:
    """Ordered funnel: signup -> service_created -> data_loaded -> first_query -> returned_day2,
    with conversion from the top. Uses ClickHouse's windowFunnel (7-day window)."""
    grp = "channel," if by_channel else ""
    sql = f"""
    SELECT {grp} level AS step, count() AS users
    FROM (SELECT user_id, any(channel) AS channel, windowFunnel(604800)(ts,
            event='signup', event='service_created', event='data_loaded',
            event='first_query', event='returned_day2') AS level
          FROM onboarding_events GROUP BY user_id)
    GROUP BY {grp} level ORDER BY {grp} level"""
    rows = _rows(backend().query(sql))
    # Convert "furthest step reached" into cumulative reach per step.
    names = ["signup", "service_created", "data_loaded", "first_query", "returned_day2"]
    groups = {}
    for r in rows:
        groups.setdefault(r.get("channel", "all"), {})[int(r["step"])] = int(r["users"])
    out = []
    for g, d in groups.items():
        top = sum(d.values())
        for i, n in enumerate(names, 1):
            reached = sum(v for k, v in d.items() if k >= i)
            out.append({"channel": g, "step": n, "users": reached,
                        "pct_of_signups": round(100 * reached / top, 1) if top else 0})
    _mark("activation_funnel")
    return out


@mcp.tool()
def run_query(sql: str, limit: int = 100) -> dict:
    """Run a read-only SQL query (SELECT / SHOW / DESCRIBE / WITH). Results are capped."""
    s = sql.strip().rstrip(";")
    if s.split(None, 1)[0].upper() not in {"SELECT", "SHOW", "DESCRIBE", "DESC", "WITH", "EXPLAIN"}:
        return {"error": "run_query is read-only. Use load_sample_data to write."}
    rows = _rows(backend().query(f"SELECT * FROM ({s}) LIMIT {int(limit)}"))
    _mark("run_query")
    return {"rows": rows}


@mcp.tool()
def session_report() -> dict:
    """Onboarding timing for this session: when each step finished, and how many seconds
    passed before the first successful query (the 'first value' moment)."""
    first = next((e for e in _log if e["step"] in ("run_query", "activation_funnel")), None)
    return {"steps": _log, "seconds_to_first_query": first["seconds"] if first else None}


if __name__ == "__main__":
    mcp.run()

# ch-agent-onboarding

A prototype MCP server that lets an AI agent go from nothing to a first query on ClickHouse with no human clicking through a console, and that **times how long it takes**.

It is one half of a small onboarding study:

- **[TEARDOWN.md](TEARDOWN.md)**: a first-run teardown of ClickHouse Cloud's signup-to-sample-data flow, written from the point of view of a brand-new user, with prioritized experiments and success metrics.
- **This code**: a working prototype of the agent side of the same journey.

ClickHouse Cloud's console already has a "Let your coding agent load your data" card on its Data sources page. This prototype explores the step *before* that: getting from zero to a provisioned, queryable service without a person at the console, and measuring the moment of first value.

## Tools
| Tool | What it does |
|---|---|
| `provision_service` | Creates a ClickHouse Cloud service via the Cloud API (`POST /v1/organizations/{orgId}/services`). **Dry-run by default.** |
| `connect` | Points the server at a Cloud service, or at local chDB (embedded ClickHouse) with no arguments |
| `load_sample_data` | Creates `onboarding_events` and fills it with synthetic signup-to-activation events |
| `activation_funnel` | signup → service_created → data_loaded → first_query → returned_day2, using `windowFunnel` |
| `run_query` | Read-only SQL with a row cap |
| `session_report` | Time-to-first-query for this session: when each step finished, and seconds until the first successful query |

## Example (synthetic data)
On a 20,000-user synthetic cohort:

```
signup            20000  100.0%
service_created   14372   71.9%
data_loaded        9510   47.5%
first_query        7306   36.5%
returned_day2      4097   20.5%
```
These rates are the ones the data generator was told to produce. They show the tool works, not a finding about real users.

## Run it
```bash
python -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python demo.py          # full flow, no MCP client needed
python test_mcp.py      # talks to server.py over real MCP stdio
```
Use it from Claude Code: `claude mcp add ch-onboarding -- python /path/to/server.py`

To use ClickHouse Cloud: create an API key in the Cloud console, then set `CLICKHOUSE_CLOUD_ORG_ID`, `CLICKHOUSE_CLOUD_KEY_ID`, `CLICKHOUSE_CLOUD_KEY_SECRET` and call `provision_service(name, dry_run=False)`. Keep keys in environment variables, never in code or chat.

## Example SQL
[queries.sql](queries.sql) has three starter queries for the sample table: events per step, the `windowFunnel` activation funnel, and a weekly signup cohort. They run in the ClickHouse Cloud SQL console as written.

## Test it on your own ClickHouse Cloud service
```bash
export CLICKHOUSE_HOST=your-service-host     # shown under "Connect" in the console
export CLICKHOUSE_PASSWORD=your-password
python test_cloud.py                         # connect, load sample data, run funnel, print timing
```
`python test_cloud.py --provision` also creates a new service through the Cloud API (it asks before sending). It needs `CLICKHOUSE_CLOUD_ORG_ID`, `CLICKHOUSE_CLOUD_KEY_ID`, and `CLICKHOUSE_CLOUD_KEY_SECRET`.

## Status (read this first)
- **Tested on embedded ClickHouse (chDB):** all tools, including over the real MCP stdio protocol.
- **Tested on a live ClickHouse Cloud service:** `connect`, `load_sample_data`, `activation_funnel`, and `session_report`, via `test_cloud.py` (2,000 synthetic users, first query in about one second).
- **Not yet run live:** `provision_service(dry_run=False)`, the API call that creates a new Cloud service. It runs in dry-run mode by default, and the request it builds follows the public Cloud API reference.
- The data is synthetic.

## Agent-experience friction this build surfaced
1. The first API key is created by a person in the console, so an agent can't bootstrap from zero.
2. Service creation is asynchronous and the password is returned once, so an agent must poll for "running" and store the secret safely.
3. An IP access list is required, so an agent has to choose a network policy up front.
4. An agent has no clear signal that it reached first value unless it runs its own query, which is why `session_report` exists.

Ideas for fixing these are in [TEARDOWN.md](TEARDOWN.md#agent-experience-ax).

## License
MIT

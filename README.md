# ch-agent-onboarding

A small MCP server that lets an AI agent go from nothing to first value on ClickHouse with no human in the loop:
provision a service, load data, run an activation funnel in SQL.

## Tools
| Tool | What it does |
|---|---|
| `provision_service` | Creates a ClickHouse Cloud service via the Cloud API (`POST /v1/organizations/{orgId}/services`). **Dry-run by default.** |
| `connect` | Points the server at a Cloud service, or at local chDB (embedded ClickHouse) with no arguments |
| `load_sample_data` | Creates `onboarding_events` and fills it with synthetic signup-to-activation events |
| `activation_funnel` | signup → service_created → data_loaded → first_query → returned_day2, via `windowFunnel` |
| `run_query` | Read-only SQL with a row cap |

## Run it
```bash
python -m venv venv && . venv/bin/activate
pip install chdb "mcp<2" requests
python demo.py          # full flow, no MCP client needed
python test_mcp.py      # talks to server.py over real MCP stdio
```
Use it from Claude Code: `claude mcp add ch-onboarding -- python /path/to/server.py`

To use ClickHouse Cloud: create an API key in the Cloud console, then set `CLICKHOUSE_CLOUD_ORG_ID`,
`CLICKHOUSE_CLOUD_KEY_ID`, `CLICKHOUSE_CLOUD_KEY_SECRET` and call `provision_service(name, dry_run=False)`.

## Status (be honest about this)
- Tested: local chDB path, all tools, over the real MCP stdio protocol.
- Written against the public Cloud API reference but **not yet tested against a live Cloud account**: `provision_service(dry_run=False)` and the Cloud `connect` path.
- Data is synthetic. The funnel rates are the ones the generator was told to produce, not a finding.

## Agent-experience friction this build surfaced
1. API key creation happens in the console, so the first step still needs a human. An agent can't bootstrap from zero.
2. Service creation is asynchronous and the password is returned once, so an agent must poll for "running" and store the secret safely.
3. `ipAccessList` is required, so an agent has to pick a network policy up front. A safe default or a clearer error would help.
4. An agent has no signal for "first value reached" unless it runs its own query. A one-call "hello world" check would shorten the loop.

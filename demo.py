"""Runs the same flow an agent would, without needing an MCP client."""
import json, server as s
print("connect        ->", s.connect())
print("provision(dry) ->", json.dumps(s.provision_service("agent-demo"), indent=1)[:400])
print("load_sample    ->", s.load_sample_data(users=20000))
print("\nFunnel (all users):")
for r in s.activation_funnel(): print("  %-16s %6d  %5.1f%%" % (r["step"], r["users"], r["pct_of_signups"]))
print("\nBiggest drop-off by channel (signup -> first_query):")
f = s.activation_funnel(by_channel=True)
for ch in sorted({r["channel"] for r in f}):
    fq = next(r for r in f if r["channel"] == ch and r["step"] == "first_query")
    print("  %-8s %5.1f%%" % (ch, fq["pct_of_signups"]))
print("\nrun_query guard ->", s.run_query("DROP TABLE onboarding_events"))
print("\nsession_report ->", json.dumps(s.session_report()))

"""
Live check against a real ClickHouse Cloud service.

  python test_cloud.py              connect, load sample data, run the funnel, print timing
  python test_cloud.py --provision  ALSO create a brand-new service via the Cloud API (asks first)

Secrets come from environment variables, never from the code:
  CLICKHOUSE_HOST, CLICKHOUSE_PASSWORD, (optional) CLICKHOUSE_USER   -> connecting to a service
  CLICKHOUSE_CLOUD_ORG_ID, CLICKHOUSE_CLOUD_KEY_ID, CLICKHOUSE_CLOUD_KEY_SECRET -> provisioning
"""
import os, sys, json
import server as s


def need(*names):
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        print("Missing environment variables:", ", ".join(missing))
        print("Set them in the terminal first, e.g.  export CLICKHOUSE_HOST=your-host")
        sys.exit(1)


if "--provision" in sys.argv:
    need("CLICKHOUSE_CLOUD_ORG_ID", "CLICKHOUSE_CLOUD_KEY_ID", "CLICKHOUSE_CLOUD_KEY_SECRET")
    cidr = os.environ.get("ALLOWED_CIDR", "0.0.0.0/0")
    print("This is what would be sent:")
    print(json.dumps(s.provision_service("agent-onboarding-test", allowed_cidr=cidr, dry_run=True), indent=1))
    if cidr == "0.0.0.0/0":
        print("\nNote: that allows connections from anywhere. Delete the service when you're done testing.")
    if input("\nCreate this service for real? It uses trial credits. Type yes: ").strip().lower() == "yes":
        res = s.provision_service("agent-onboarding-test", allowed_cidr=cidr, dry_run=False)
        print(json.dumps(res, indent=1))
        print("\nThe password above is shown ONCE. Save it somewhere safe, and don't share it.")
    else:
        print("Skipped.")
    sys.exit(0)

need("CLICKHOUSE_HOST", "CLICKHOUSE_PASSWORD")
try:
    print("connect        ->", s.connect(os.environ["CLICKHOUSE_HOST"],
                                         os.environ.get("CLICKHOUSE_USER", "default"),
                                         os.environ["CLICKHOUSE_PASSWORD"]))
    print("load_sample    ->", s.load_sample_data(users=2000))
    print("\nFunnel:")
    for r in s.activation_funnel():
        print("  %-16s %6d  %5.1f%%" % (r["step"], r["users"], r["pct_of_signups"]))
    print("\nsession_report ->", json.dumps(s.session_report()))
    print("\nSUCCESS: the tools ran against ClickHouse Cloud.")
except Exception as e:
    print("\nFAILED:", str(e)[:400])
    print("\nCommon causes: wrong host or password, or the service's IP access list is blocking this")
    print("computer (look for the IP access list in the service settings). A sleeping service can also")
    print("take up to a minute to wake: wait and run it again.")
    sys.exit(1)

"""An aircraft's events in a saved session: timeline.py <session.json> <callsign> [from t] [to t]"""
import json, sys
s = json.load(open(sys.argv[1])); cs = sys.argv[2]
lo = float(sys.argv[3]) if len(sys.argv) > 3 else 0; hi = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9
for e in s["events"]:
    if lo <= e["t"] <= hi and (e.get("cs") == cs or cs in e.get("text", "")):
        print(f"{e['t']:7.0f} {e['kind']:12} {e.get('text', '')[:170]}")

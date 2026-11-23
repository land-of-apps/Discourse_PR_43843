#!/usr/bin/env python3
"""Keep only the events of one HTTP request in an AppMap recording, and drop built-in noise
(Rails callbacks, crypto, JSON, Array#pack) so a sequence diagram shows the code that matters.
usage: trim.py in.appmap.json out.appmap.json <path substring>"""
import json, sys
src, dst, want = sys.argv[1:4]
d = json.load(open(src))
ev = d["events"]
NOISE = ("ActiveSupport", "OpenSSL", "JSON", "Array", "String", "Marshal", "Psych", "Logger", "Rack", "ActionDispatch", "ActionController", "inline_template")
byid = {e["id"]: e for e in ev}
# find the request call
start = next(e for e in ev if e["event"] == "call" and "http_server_request" in e and want in e["http_server_request"].get("path_info", ""))
ret = next(e for e in ev if e["event"] == "return" and e.get("parent_id") == start["id"])
thread = start["thread_id"]
span = [e for e in ev if start["id"] <= e["id"] <= ret["id"] and e.get("thread_id") == thread]
def noisy(e):
    c = e if e["event"] == "call" else byid.get(e.get("parent_id"), {})
    return c.get("defined_class", "").startswith(NOISE)
# keep the request and what TopicsController#show does under it
show = next(e for e in span if e["event"] == "call" and e.get("method_id") == "show" and e.get("defined_class") == "TopicsController")
sret = next(e for e in span if e["event"] == "return" and e.get("parent_id") == show["id"])
inner = [e for e in span if show["id"] <= e["id"] <= sret["id"]]
keep = [start] + [e for e in inner if not noisy(e)] + [ret]
d["events"] = keep
json.dump(d, open(dst, "w"))
print(len(ev), "->", len(keep), "events")

"""Deterministic effective-date policy resolver and local demo."""
import argparse
from dataclasses import dataclass, asdict
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit, parse_qs

@dataclass(frozen=True)
class Clause:
    policy: str
    key: str
    id: str
    version: str
    effective: str
    value: str
    text: str

CATALOG = Path(__file__).with_name("policies.json")

def load_catalog(path=CATALOG):
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or data.get("schema_version")!=1 or not isinstance(data.get("clauses"),list) or not data["clauses"]:
        raise ValueError("Expected catalog schema_version 1 and a nonempty clauses array.")
    fields=set(Clause.__dataclass_fields__)
    clauses=[]
    seen=set()
    for n,item in enumerate(data["clauses"],1):
        if not isinstance(item,dict) or set(item)!=fields or any(not isinstance(v,str) or not v.strip() for v in item.values()):
            raise ValueError(f"Clause {n} must provide exactly these nonempty fields: {', '.join(sorted(fields))}.")
        rule=Clause(**item)
        try:
            if date.fromisoformat(rule.effective).isoformat()!=rule.effective:
                raise ValueError()
        except ValueError as exc:
            raise ValueError(f"Clause {n} effective date must use YYYY-MM-DD.") from exc
        identity=(rule.policy,rule.key,rule.id,rule.version)
        if identity in seen:
            raise ValueError(f"Clause {n} repeats the same policy, key, ID and version.")
        seen.add(identity)
        clauses.append(rule)
    return tuple(clauses)

CLAUSES=load_catalog()
INDEX = MappingProxyType({(r.policy,r.key): tuple(k for k in CLAUSES if (k.policy,k.key)==(r.policy,r.key)) for r in CLAUSES})

def resolve(policy, key, as_of):
    cutoff=date.fromisoformat(as_of)
    if cutoff.isoformat()!=as_of:
        raise ValueError("Choose a date in YYYY-MM-DD format.")
    eligible=[c for c in INDEX.get((policy,key),()) if date.fromisoformat(c.effective)<=cutoff]
    if not eligible:
        return {"status":"missing","as_of":as_of,"reason":"No effective clause found for this policy and question.","citations":[]}
    latest=max(c.effective for c in eligible)
    current=[c for c in eligible if c.effective==latest]
    values={c.value for c in current}
    if len(values)!=1:
        return {"status":"conflict","as_of":as_of,"reason":"Effective clauses disagree; no answer is issued.","citations":[asdict(c) for c in current]}
    return {"status":"answered","as_of":as_of,"answer":current[0].value,"citations":[asdict(c) for c in current]}

CASES=Path(__file__).with_name("cases.json")
def regression():
    out=[]
    for c in json.loads(CASES.read_text(encoding="utf-8")):
        result=resolve(c["policy"],c["key"],c["as_of"])
        actual={k:result.get(k) for k in ("status","answer")}
        actual["evidence"]=[[x["id"],x["version"],x["effective"]] for x in result["citations"]]
        out.append({"id":c["id"],"expected":c["expected"],"actual":actual,"pass":actual==c["expected"]})
    return {"passed":sum(c["pass"] for c in out),"total":len(out),"cases":out}

def compare(policy,key,before,after):
    a,b=resolve(policy,key,before),resolve(policy,key,after)
    kind="abstention" if any(r["status"]!="answered" for r in (a,b)) else "changed" if a["answer"]!=b["answer"] else "unchanged"
    return {"result":kind,"before":a,"after":b}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path)
        if path.path=="/":
            return self.send_payload(Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")
        q=parse_qs(path.query)
        def get(k):
            return q[k][0]
        try:
            if path.path=="/api/resolve":
                data=resolve(get("policy"),get("key"),get("as_of"))
            elif path.path=="/api/compare":
                data=compare(get("policy"),get("key"),get("before"),get("after"))
            elif path.path=="/api/regression":
                data=regression()
            else:
                return self.send_error(404)
        except (ValueError,KeyError):
            return self.send_payload(b'{"error":"Supply the required fields and valid YYYY-MM-DD dates."}',"application/json",400)
        self.send_payload(json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def send_payload(self,payload,kind,status=200):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(payload)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=("serve","report"))
    parser.add_argument("--port",type=int,default=8080)
    args=parser.parse_args()
    if args.command=="serve":
        print(f"Open http://127.0.0.1:{args.port}",flush=True)
        ThreadingHTTPServer(("127.0.0.1",args.port),Handler).serve_forever()
    else:
        report=regression()
        print(json.dumps(report,ensure_ascii=True,indent=2))
        return int(report["passed"]!=report["total"])
if __name__=="__main__":
    raise SystemExit(main())

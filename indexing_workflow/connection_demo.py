"""Local connection explorer: index a folder/JSONL, query it, or open a browser demo."""
import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from .claim_verifier import NLIVerifier
from .connection_index import ConnectionIndex, load_encoder
from .connections import ConnectionExplorer
from .data import read_documents

def source_card(c):
    url = c["url"]
    safe = urlsplit(url).scheme in {"http", "https"} and bool(urlsplit(url).netloc)
    title = escape(c["title"])
    heading = '<a href="'+escape(url, quote=True)+'" rel="noreferrer">'+title+'</a>' if safe else title
    return '<section class="source"><h3>'+heading+'</h3><p class="muted">'+escape(c["document_id"])+' · '+escape(c["published"] or "Publication date unavailable")+'</p><blockquote>'+escape(c["text"])+'</blockquote><small>Source characters '+str(c["start"])+'–'+str(c["end"])+' · '+escape(c["sha256"][:12])+'</small></section>'

def event_card(frame):
    if not frame:
        return ""
    actor = (frame.get("actor") or {}).get("text", "unresolved")
    target = (frame.get("target") or {}).get("text", "not extracted")
    detail = "Actor: "+actor+" · Action: "+frame["action"]+" · Target: "+target
    detail += " · Date mentions: "+(", ".join(frame.get("dates",[])) or "none")
    detail += " · Negated: "+str(frame.get("negated",False))+" · Modal/plan: "+str(frame.get("uncertain",False))
    return '<p class="muted"><strong>Extracted event candidate:</strong> '+escape(detail)+'</p>'

def render(response=None, interactive=False):
    form = '''<form method="post" action="/query"><label>Question or search terms<input name="query" required maxlength="2000" placeholder="What do the reports say about Ingenuity?"></label><label>Optional statement to check<input name="claim" maxlength="2000" placeholder="Ingenuity completed 72 flights on Mars."></label><p class="muted">Use one specific statement. A question alone searches for related connections; it does not receive an automatic answer.</p><button>Find connections</button></form>''' if interactive else ""
    content = ""
    if response:
        content += "<h2>"+escape(response["query"])+"</h2>"
        if response["claim"]:
            content += "<p><strong>Statement:</strong> "+escape(response["claim"])+"</p><p><strong>Retrieved-evidence assessment:</strong> "+escape(response["claim_status"].replace("_"," "))+"</p>"
        content += '<p class="notice">'+escape(response["caution"])+"</p>"
        for c in response["connections"]:
            content += '<article><h2>'+escape(c["relation"].replace("_"," ").title())+'</h2><p><strong>'+escape(c["assessment"].replace("_"," "))+'</strong> · '+escape(c["explanation"])+'</p><div class="pair">'+source_card(c["left"])+source_card(c["right"])+"</div>"
            content += event_card(c.get("left_event"))+event_card(c.get("right_event"))
            if c["publication_sequence"]:
                content += '<p class="muted">Publication sequence: '+escape(" → ".join(x["publication_day"] for x in c["publication_sequence"]))+". This does not establish event order.</p>"
            content += "</article>"
        if not response["connections"]:
            content += "<p>No cross-document connection candidates were found in the retrieved passages.</p>"
        content += "<details><summary>Inspect all retrieved evidence ("+str(len(response["retrieved"]))+")</summary>"
        for hit in response["retrieved"]:
            assessment = hit["claim_assessment"]
            content += "<p>Result "+str(hit["rank"])+((": "+escape(assessment["decision"])) if assessment else "")+"</p>"+source_card(hit["citation"])
            if hit.get("supporting_sentence"):
                content += "<p>Selected sentence:</p>"+source_card(hit["supporting_sentence"])
            if hit.get("event_candidates"):
                content += "<details><summary>Extracted event candidates</summary>"+"".join(event_card(f) for f in hit["event_candidates"])+"</details>"
        content += "</details>"
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Document connections</title><style>
    *{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;background:#f4f6f8;color:#182630;margin:0}main{max-width:1080px;margin:auto;padding:36px 24px}h1{font-size:34px;margin-bottom:6px}h2{font-size:22px}h3{font-size:17px}label{display:block;margin:14px 0}input{width:100%;padding:12px;border:1px solid #9aaaba;border-radius:6px;font:inherit}button{background:#164b67;color:white;border:0;padding:12px 20px;border-radius:6px;font:inherit;cursor:pointer}article,form{background:white;padding:24px;margin:20px 0;border:1px solid #d4dfe5;border-radius:10px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:24px}.source{min-width:0;overflow-wrap:anywhere}blockquote{margin:12px 0;padding-left:14px;border-left:3px solid #7697a8;white-space:pre-wrap}.muted,small{color:#526472}.notice{padding:14px;background:#fff4d8;border-left:4px solid #c58b1f}a{color:#155b80}summary{cursor:pointer;font-weight:600}@media(max-width:700px){.pair{grid-template-columns:1fr}main{padding:20px 14px}}
    </style><main><h1>Document connections</h1><p>Cited evidence, proposed relationships, and what still needs review.</p>'''+form+content+"</main></html>"

def serve(explorer, method, port):
    class Handler(BaseHTTPRequestHandler):
        def send_page(self, body, status=200):
            encoded = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_page(render(interactive=True))

        def do_POST(self):
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            if self.path != "/query" or host not in {f"127.0.0.1:{port}", f"localhost:{port}"} or (origin and urlsplit(origin).netloc != host):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16000:
                    raise ValueError("Invalid request size")
                values = parse_qs(self.rfile.read(size).decode("utf-8"), max_num_fields=4)
                result = explorer.explore(values.get("query", [""])[0], values.get("claim", [""])[0], method=method)
                self.send_page(render(result, interactive=True))
            except (ValueError, UnicodeError) as error:
                self.send_page("<p>"+escape(str(error))+"</p>", 400)

    print(f"Open http://127.0.0.1:{port} — Ctrl+C stops the local server.", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="benchmarks/connection_run.json")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("index")
    p.add_argument("input")
    p.add_argument("--output", required=True)
    p.add_argument("--hybrid", action="store_true")
    for command in ("query", "serve"):
        p = sub.add_parser(command)
        p.add_argument("index")
        p.add_argument("--method", choices=["bm25", "hybrid"], default="bm25")
        p.add_argument("--checker", choices=["legacy", "sentence", "events"], default="legacy")
        p.add_argument("--verifier", choices=["none", "nli"], default="none")
        if command == "query":
            p.add_argument("query")
            p.add_argument("--claim", default="")
            p.add_argument("--max-per-document", type=int, choices=[1,2,10], default=2)
            p.add_argument("--json")
            p.add_argument("--html")
        else:
            p.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.command == "index":
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
        index = ConnectionIndex(read_documents(args.input), config, load_encoder(config) if args.hybrid else None)
        print(json.dumps(index.save(args.output), indent=2))
        return
    index = ConnectionIndex.load(args.index, need_hybrid=args.method == "hybrid")
    verifier = NLIVerifier(index.config) if args.verifier == "nli" else None
    if args.checker == "legacy":
        explorer = ConnectionExplorer(index, verifier)
    else:
        from .event_checker import EventConnectionExplorer
        explorer = EventConnectionExplorer(index, verifier, guard=args.checker == "events")
    if args.command == "serve":
        serve(explorer, args.method, args.port)
        return
    response = explorer.explore(args.query, args.claim, args.method, args.max_per_document)
    output = json.dumps(response, indent=2, ensure_ascii=False)
    for filename, content in ((args.json, output), (args.html, render(response))):
        if filename:
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
            Path(filename).write_text(content, encoding="utf-8")
    print(output)

if __name__ == "__main__":
    main()

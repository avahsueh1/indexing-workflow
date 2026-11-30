"""Fetch pinned public model/server, start local-only inference and run the evaluation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from urllib.request import urlopen
from urllib.error import URLError,HTTPError
from benchmarks.agent_eval import read,dump
from indexing_workflow.mail_harness.mail import html_text
from indexing_workflow.mail_harness.agent import ChatBackend,SYSTEM

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda:handle.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()
def download(url,path,expected=None):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with urlopen(url,timeout=300) as response,path.open("wb") as handle:
            while True:
                chunk=response.read(1024*1024)
                if not chunk:
                    break
                handle.write(chunk)
    actual=sha(path)
    if expected and actual!=expected:
        raise ValueError("Download SHA256 mismatch")
    return actual
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard",required=True)
    args=parser.parse_args()
    cfg=read("benchmarks/stronger_agent_run.json")
    coverage=args.shard.startswith("coverage-")
    out=(Path("reports/memory_coverage")/("shard-"+args.shard.split("-",1)[1]) if coverage
         else Path("reports/reviewed_memory") if args.shard=="reviewed" else Path("reports/stronger_agent")/args.shard)
    out.mkdir(parents=True,exist_ok=True)
    # One ordinary read of the user-provided public standard; no credentials or circumvention.
    standard={"url":"https://lindo.petrarch.co/data-standard","verified":False}
    try:
        with urlopen(standard["url"],timeout=20) as response:
            raw=response.read(2_000_000).decode("utf-8","replace")
            standard.update(http_status=response.status,content_sha256=hashlib.sha256(raw.encode()).hexdigest())
            text=html_text(raw)
            # Do not republish a complete third-party standard in result artifacts.
            standard["note"]="Page fetched; reviewed requirements are documented separately in docs/LINDO_COMPATIBILITY.md."
    except (URLError,OSError,ValueError) as exc:
        standard["error"]=str(exc)[:300]
    dump(out/"lindo_access.json",standard)
    root=Path("artifacts/stronger-runtime")
    archive=root/"server.tar.gz"
    server_hash=download(cfg["server_url"],archive,cfg["server_sha256"])
    with tarfile.open(archive) as handle:
        handle.extractall(root/"server",filter="data")
    candidates=list((root/"server").rglob("llama-server"))
    if len(candidates)!=1:
        raise ValueError("Expected one inference server")
    binary=candidates[0].resolve()
    model=root/cfg["model_file"]
    model_hash=download("https://huggingface.co/"+cfg["model"]+"/resolve/"+cfg["model_revision"]+"/"+cfg["model_file"],model,cfg["model_sha256"])
    env=dict(os.environ)
    env["LD_LIBRARY_PATH"]=str(binary.parent)+":"+env.get("LD_LIBRARY_PATH","")
    threads=min(2,os.cpu_count() or 1)
    command=[str(binary),"-m",str(model.resolve()),"--host","127.0.0.1","--port","8765",
             "-c","16384","-np","1","-t",str(threads),"-tb",str(threads),"-ngl","0","--jinja",
             "--chat-template-kwargs",json.dumps({"enable_thinking":False}),"--alias","mail-agent","--no-context-shift"]
    dump(out/"runtime.json",{"server_sha256":server_hash,"model_sha256":model_hash,"command":command,
                             "python":sys.version,"cpu":os.cpu_count(),"configured_threads":threads})
    with (root/"server.log").open("w") as log:
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(120):
                if process.poll() is not None:
                    raise RuntimeError("Inference server exited: "+(root/"server.log").read_text()[-2000:])
                try:
                    with urlopen("http://127.0.0.1:8765/health",timeout=2) as response:
                        if response.status==200:
                            break
                except (URLError,OSError):
                    time.sleep(1)
            else:
                raise RuntimeError("Inference server was not ready")
            # A cheap live protocol check before processing the complete corpus.
            preflight=ChatBackend().complete([
                {"role":"system","content":SYSTEM},
                {"role":"user","content":"Question: What color is the launch label? Evidence: E0001: The launch label is silver. Return action=answer now."}])
            dump(out/"preflight.json",preflight)
            answer=json.loads(preflight["text"])
            if not (answer.get("action")=="answer" and answer.get("answer","").strip()
                    and answer.get("status") in {"supported","unsupported","uncertain"}
                    and isinstance(answer.get("citations"),list)):
                raise RuntimeError("Live model protocol preflight failed; full evaluation not started")
            print("Live model protocol preflight passed: "+preflight["text"],flush=True)
            command=([sys.executable,"-m","benchmarks.memory_coverage_eval","--shard",args.shard.split("-",1)[1]] if coverage
                     else [sys.executable,"-m","benchmarks.reviewed_memory_eval"] if args.shard=="reviewed"
                     else [sys.executable,"-m","benchmarks.stronger_agent_eval","--shard",args.shard])
            subprocess.run(command,check=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
if __name__=="__main__":
    main()

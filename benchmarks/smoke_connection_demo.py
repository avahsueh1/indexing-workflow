"""Exercise the documented model-free CLI and local HTTP flow without downloads."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

def main():
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        index = root / "index"
        output = root / "result.json"
        html = root / "result.html"
        prefix = [sys.executable, "-m", "indexing_workflow.connection_demo"]
        subprocess.run(prefix + ["index", "data/connections/documents.jsonl", "--output", str(index)],
                       check=True, stdout=subprocess.DEVNULL, timeout=60)
        subprocess.run(prefix + ["query", str(index), "Mira Foundation", "--claim",
                                 "Elena Voss resigned as president of Mira Foundation.", "--json", str(output), "--html", str(html)],
                       check=True, stdout=subprocess.DEVNULL, timeout=60)
        result = json.loads(output.read_text(encoding="utf-8"))
        assert result["claim_status"] == "not_assessed"
        assert result["connections"] and len(result["retrieved"]) <= 10
        assert all(c["assessment"] == "unverified" for c in result["connections"])
        assert "<!doctype html>" in html.read_text(encoding="utf-8")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen(prefix + ["serve", str(index), "--port", str(port)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + 15
            while True:
                try:
                    with urllib.request.urlopen(base, timeout=1) as response:
                        assert response.status == 200
                        assert 'name="claim"' in response.read().decode()
                    break
                except (OSError, urllib.error.URLError):
                    assert server.poll() is None, "Server exited during startup"
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Server did not start")
                    time.sleep(.1)
            body = urllib.parse.urlencode({"query": "Mira Foundation", "claim": "Elena Voss resigned as president of Mira Foundation."}).encode()
            request = urllib.request.Request(base + "/query", data=body, headers={"Origin": base})
            with urllib.request.urlopen(request, timeout=10) as response:
                page = response.read().decode()
                assert "not assessed" in page and "Mira Foundation" in page
            for path, data, headers, expected in [
                ("/missing", None, {}, 404),
                ("/query", body, {"Origin": "https://unrelated.example"}, 403),
                ("/query", b"query=", {"Origin": base}, 400),
            ]:
                try:
                    urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=headers), timeout=10)
                    raise AssertionError("Expected rejection")
                except urllib.error.HTTPError as error:
                    assert error.code == expected, (error.code, expected)
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
    print("Connection demo smoke check passed: index, query, JSON, HTML, HTTP and input handling.")

if __name__ == "__main__":
    main()

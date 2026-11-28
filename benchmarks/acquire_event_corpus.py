"""Download complete public source bodies, never query-selected snippets."""
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import time
import urllib.request
from bs4 import BeautifulSoup
from pypdf import PdfReader

def download(url):
    last = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent":"indexing-workflow-research/0.3 (+https://github.com/avahsueh1/indexing-workflow)"})
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read()
        except Exception as error:
            last = error
            time.sleep(2 * (attempt+1))
    raise last

def html_body(raw, kind):
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup.select("script,style,nav,header,footer,svg,img,button,input,noscript,.menu,.searchmenu,.logo,.tagline,.sphinxsidebar,.related"):
        tag.decompose()
    choices = {"nasa":[".entry-content",".hds-content","article"], "python":["div.body"], "sqlite":["div.content","div.fancy","body"]}[kind]
    root = next((soup.select_one(selector) for selector in choices if soup.select_one(selector)), None)
    if root is None:
        raise ValueError("Cannot locate article body: "+kind)
    blocks = []
    tags = {"h1","h2","h3","h4","p","li","pre","table"}
    for tag in root.find_all(tags):
        if any(parent is not root and parent.name in tags for parent in tag.parents if parent is not root.parent):
            continue
        value = re.sub(r"\s+", " ", tag.get_text(" ", strip=True)).strip()
        if value:
            blocks.append(value)
    text = "\n\n".join(blocks)
    if len(text.split()) < 120:
        raise ValueError("Unexpectedly short complete body: "+kind)
    return text, {"html_root":root.name,"root_classes":root.get("class",[]),"blocks":len(blocks)}

def main():
    root = Path("data/events")
    root.mkdir(parents=True, exist_ok=True)
    specs = json.loads(Path("benchmarks/events/sources.json").read_text())
    documents, manifest = [], []
    for source in specs["sources"]:
        raw = download(source["url"])
        if source["format"]=="acl":
            pdf = PdfReader(io.BytesIO(raw))
            # Full pages, including appendix and references. No relevance filtering.
            pages = [page.extract_text() or "" for page in pdf.pages]
            text = "\n\n".join(re.sub(r"(?<=\w)-\n(?=\w)", "", p) for p in pages)
            metadata = {"pdf_pages":len(pdf.pages)}
            if len(text.split()) < 1500:
                raise ValueError("Incomplete paper extraction: "+source["id"])
        else:
            text, metadata = html_body(raw, source["format"])
        text = text.replace("\u00a0"," ").strip()
        document = {"id":source["id"],"corpus":"public-event-evaluation","title":source["title"],
                    "text":text,"source_url":source["url"],"source_type":"full_public_document","published":source["published"]}
        documents.append(document)
        manifest.append({**source,**metadata,"raw_sha256":sha256(raw).hexdigest(),"text_sha256":sha256(text.encode()).hexdigest(),
                         "words":len(text.split()),"characters":len(text)})
        (root/"text").mkdir(exist_ok=True)
        (root/"text"/(source["id"]+".txt")).write_text(text,encoding="utf-8")
        print(source["id"],len(text.split()),metadata,flush=True)
    content = "".join(json.dumps(d,ensure_ascii=False)+"\n" for d in documents).encode()
    (root/"documents.jsonl.gz").write_bytes(gzip.compress(content,mtime=0))
    license_urls = {"ACL":"https://aclanthology.org/faq/copyright/",
                    "Python":"https://docs.python.org/3.13/license.html",
                    "SQLite":"https://sqlite.org/copyright.html",
                    "NASA":"https://www.nasa.gov/nasa-brand-center/images-and-media/"}
    notices = root/"licenses"
    notices.mkdir(exist_ok=True)
    for name,url in license_urls.items():
        soup=BeautifulSoup(download(url),"html.parser")
        for node in soup.select("script,style,nav,header,footer"):
            node.decompose()
        (notices/(name+".txt")).write_text(url+"\n\n"+soup.get_text("\n",strip=True),encoding="utf-8")
    summary={"fetched_utc":datetime.now(timezone.utc).isoformat(),"document_count":len(documents),
             "documents_uncompressed_sha256":sha256(content).hexdigest(),"sources":manifest,
             "licenses":license_urls,"extraction":"Full article/doc page body or all PDF pages. HTML navigation/images removed; whitespace normalized; PDF line-end hyphenation joined. No query, answer or label used for extraction."}
    (root/"manifest.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()

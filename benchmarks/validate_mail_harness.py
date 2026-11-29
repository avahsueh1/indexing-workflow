"""Validate saved email/media measurements against source files without model inference."""
import gzip
import json
from pathlib import Path
import statistics
from indexing_workflow.mail_harness.mail import load_messages,digest
from indexing_workflow.mail_harness.store import encode

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def main():
    root=Path("reports/mail_harness")
    metrics=read(root/"metrics.json")
    units={u["id"]:u for u in read(root/"extracted_units.json")}
    messages={m["id"]:m for m in read(root/"message_manifest.json")}
    assets={a["id"]:a for a in read(root/"attachments.json")}
    gold={q["id"]:q for q in read("benchmarks/mail_harness/questions.json")["questions"]}
    sources={}
    for scope in ("named","pseudonym","generic"):
        sources.update({(scope,m.key):m for m in load_messages(Path("data/mail_harness")/scope)})
    for mid,message in messages.items():
        source=sources[(message["scope"],message["source_key"])]
        assert message["mid"]==source.message_id
        assert message["subject"]==source.subject and message["sent_at"]==source.sent_at
    for asset in assets.values():
        owner=messages[asset["message_id"]]
        assert owner["scope"]==asset["scope"]
        source=sources[(owner["scope"],owner["source_key"])]
        assert any(a.hash==asset["sha256"] and a.name==asset["name"] and a.mime==asset["mime"] for a in source.assets)
        assert asset["status"]=="complete"
        for frame in asset["frames"]:
            assert 0<=frame["seconds"]<=asset["coverage"]["duration_seconds"]+.1
    for unit in units.values():
        assert digest(unit["text"])==unit["sha"]
        loc=json.loads(unit["locator"])
        owner=messages[unit["message_id"]]
        assert unit["scope"]==owner["scope"]
        if loc["source"]=="decoded_email_body":
            body=sources[(owner["scope"],owner["source_key"])].body
            assert body[loc["start"]:loc["end"]]==unit["text"]
            assert digest(body)==loc["source_body_sha256"]
        else:
            asset=assets[loc["asset_id"]]
            assert asset["message_id"]==unit["message_id"] and asset["sha256"]==loc["asset_sha256"]
            assert loc["verified"] is False
            if "start_seconds" in loc:
                assert 0<=loc["start_seconds"]<=loc["end_seconds"]<=asset["coverage"]["duration_seconds"]+.2
            if "frame_sha256" in loc:
                assert any(f["sha256"]==loc["frame_sha256"] and f["seconds"]==loc["start_seconds"] for f in asset["frames"])
    quote_count=0
    def checked(excerpt,scope):
        nonlocal quote_count
        unit=units[excerpt["id"]]
        cite=excerpt["citation"]
        assert unit["scope"]==scope
        if "kind" in excerpt:
            assert unit["kind"]==excerpt["kind"]
        assert unit["kind"] not in {"quoted","signature"}
        assert excerpt["message_id"]==unit["message_id"]
        if "locator" in excerpt:
            assert excerpt["locator"]==json.loads(unit["locator"])
        assert cite["unit_id"]==unit["id"] and cite["unit_sha256"]==unit["sha"]
        a,b=cite["quote_start"],cite["quote_end"]
        assert 0<=a<b<=len(unit["text"])
        expected=unit["text"][a:b]
        assert digest(expected)==cite["quote_sha256"]
        if "text" in excerpt:
            assert excerpt["text"]==expected
        else:
            assert "text_omitted" in excerpt
        quote_count+=1
    def flattened(value):
        return value.get("evidence",[])+[u for m in value.get("messages",[]) for u in m["evidence"]]
    def coverage(excerpts,groups):
        def matches(u,g):
            if "text" not in u:
                return False
            if g.get("kind") and g["kind"]!=u["kind"]:
                return False
            if g.get("text") and g["text"].lower() not in u["text"].lower():
                return False
            if g.get("mid") and messages[u["message_id"]]["mid"]!=g["mid"]:
                return False
            loc=u["locator"]
            if "min_seconds" in g and loc.get("start_seconds",-1)<g["min_seconds"]:
                return False
            if g.get("mime") and not assets.get(loc.get("asset_id"),{}).get("mime","").startswith(g["mime"]):
                return False
            return True
        return [any(matches(u,g) for u in excerpts) for g in groups]
    import tiktoken
    tokenizer=tiktoken.get_encoding("cl100k_base")
    tokens=lambda value:len(tokenizer.encode(value,disallowed_special=()))
    baselines=read(root/"context_baselines.json")
    with gzip.open(root/"packets.jsonl.gz","rt",encoding="utf-8") as handle:
        packets=[json.loads(line) for line in handle]
    rows={(r["mode"],r["id"],r["budget_chars"]):r for r in metrics["rows"]}
    assert len(packets)==len(rows)==48
    for saved in packets:
        scope=saved["mode"]
        row=rows[(scope,saved["id"],saved["budget_chars"])]
        packet=saved["packet"]
        context=saved["thread_context"]
        assert len(encode(packet))<=saved["budget_chars"]
        assert packet["assessment"]=="not_assessed"
        first=flattened(packet)
        expanded=first+flattened(context)
        for u in expanded:
            checked(u,scope)
        groups=gold[saved["id"]]["groups"]
        found=coverage(first,groups)
        after=coverage(expanded,groups)
        assert row["reference_groups"]==len(groups)
        assert row["groups_retrieved"]==sum(found) and row["all_groups_retrieved"]==all(found)
        assert row["after_one_thread_call_groups"]==sum(after) and row["after_one_thread_call_all"]==all(after)
        assert row["packet_tokens"]==tokens(encode(packet))
        assert row["expanded_tool_tokens"]==tokens(encode(packet))+tokens(encode(context))
        assert row["full_extracted_corpus_tokens"]==tokens(baselines[scope])
    for key,summary in metrics["summaries"].items():
        scope,budget=key.split("/")
        selected=[r for r in rows.values() if r["mode"]==scope and r["budget_chars"]==int(budget)]
        assert summary["cases"]==len(selected)
        assert summary["all_groups_retrieved"]==sum(r["all_groups_retrieved"] for r in selected)
        assert summary["all_after_one_thread_call"]==sum(r["after_one_thread_call_all"] for r in selected)
        assert summary["mean_packet_tokens"]==statistics.mean(r["packet_tokens"] for r in selected)
        assert summary["mean_expanded_tool_tokens"]==statistics.mean(r["expanded_tool_tokens"] for r in selected)
    with gzip.open(root/"agent_session_packets.jsonl.gz","rt",encoding="utf-8") as handle:
        sessions=[json.loads(line) for line in handle]
    session_rows={(r["mode"],r["id"],r["deduplicate"]):r for r in metrics["agent_sessions"]}
    assert len(sessions)==len(session_rows)==48
    for session in sessions:
        row=session_rows[(session["mode"],session["id"],session["deduplicate"])]
        observed=set()
        excerpts=[]
        for response in session["delivered"]:
            for u in flattened(response):
                checked(u,session["mode"])
                key=encode(u["citation"])
                if "text" not in u:
                    assert key in observed, "Omitted an excerpt that was never delivered"
                else:
                    observed.add(key)
                    excerpts.append(u)
        found=coverage(excerpts,gold[session["id"]]["groups"])
        assert row["groups_retrieved"]==sum(found) and row["all_groups_retrieved"]==all(found)
        assert row["delivered_text_tokens"]==sum(tokens(encode(d)) for d in session["delivered"])
        assert row["tool_output_chars"]==sum(len(encode(d)) for d in session["delivered"])
        assert row["tool_calls"]==len(session["delivered"])
    for imported in metrics["imports"]:
        warm=imported["warm"]
        assert warm["changed"]==0 and warm["unchanged"]==65
        assert warm["parse"]["parsed_files"]==0
        assert all(warm["media"][k]==0 for k in ("extractions","ocr_calls","asr_calls","caption_calls"))
    reuse=metrics["new_message_asset_cache_reuse"]
    assert reuse["changed"]==1 and reuse["media"]["cache_hits"]==1 and reuse["media"]["ocr_calls"]==0
    caption=metrics["caption_smoke"]
    assert any(u["kind"]=="caption" and u["extraction"]=="model_description" and not u["verified"] for u in caption["units"])
    offset=metrics["offset_audio_check"]
    speech=[u for u in offset["units"] if u["kind"]=="transcript"]
    assert offset["coverage"]["audio_start_seconds"]>1 and speech
    assert all(offset["coverage"]["audio_start_seconds"]<=u["start_seconds"]<=u["end_seconds"]<=offset["coverage"]["duration_seconds"]+.2 for u in speech)
    result={"status":"passed","units":len(units),"messages":len(messages),"attachments":len(assets),
            "retrieval_settings":len(packets),"agent_tool_sessions":len(sessions),"cited_excerpt_occurrences_checked":quote_count,
            "checks":["source body offsets and hashes","attachment owner and byte hashes","frame and audio timestamps",
                      "serialized context bounds","saved evidence coverage","saved token counts","session excerpt suppression",
                      "warm parse/extraction cache","new message attachment reuse","caption provenance"],
            "limits":"Integrity and authored evidence coverage only; not human/LLM answer accuracy, real-email recall or recognition accuracy."}
    (root/"VALIDATION.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()

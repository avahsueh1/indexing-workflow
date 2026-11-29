"""Check the generated delivered-mail fixture without model inference."""
import json
from pathlib import Path
import tempfile
from indexing_workflow.mail_harness.lindo import configure
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore

def main():
    with tempfile.TemporaryDirectory() as root:
        store=EvidenceStore(root)
        try:
            configure(store,"demo","generated-demo")
            ingested=store.ingest("data/lindo_demo","demo",MediaConfig(ocr=False,transcribe=False))
            person=store.participant("Mira Talven","demo")
            assert len(person["messages"])==2
            packet=store.search("What did Mira Talven deliver and approve?","demo",max_chars=16000,context=False)
            mids={store._message(e["message_id"],"demo")["mid"] for e in packet["evidence"]}
            assert {"report","review"}.issubset(mids)
            role=store.participant("support@zentrova-holdings.example","demo")
            assert role["identity"].startswith("MAILBOX:")
            try:
                store.participant("[REDACTED-NAME]","demo")
            except ValueError:
                pass
            else:
                raise AssertionError("Generic redaction merged")
            uid=store.db.execute("SELECT id FROM units WHERE kind='transcript'").fetchone()[0]
            cue=store.open(uid,"demo")
            assert (cue["locator"]["start_seconds"],cue["locator"]["end_seconds"])==(5,8)
            assert store.valid_citation(cue["citation"],"demo")
            store.remember("Shipment due Friday.",[cue["citation"]],"demo")
            configure(store,"demo","generated-demo","shifted_by_record_set")
            assert store.stats("demo")["active_notes"]==0
            result={"status":"passed","fixture":"data/lindo_demo","messages":ingested["messages_seen"],
                "named_contact_messages":len(person["messages"]),"retrieved_required_message_ids":sorted(mids),
                "transcript_cue_seconds":[5,8],"checks":["exact name/address lookup","name query retrieves both tasks",
                    "role mailbox stays a mailbox","generic redactions rejected","transcript citation hash",
                    "date-policy change stales notes"],
                "limits":"Generated fixture; no real export, original recording or LLM answer was evaluated by this check."}
            output=Path("reports/lindo/VALIDATION.json")
            output.parent.mkdir(parents=True,exist_ok=True)
            output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(result,indent=2))
        finally:
            store.close()

if __name__=="__main__":
    main()

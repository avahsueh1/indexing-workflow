"""Email/media evidence harness. The connected agent supplies the reasoning."""
import argparse
import json
from pathlib import Path
from .media import MediaConfig,MediaExtractor
from .store import EvidenceStore
from .tools import ToolSession,TOOLS,serve_mcp

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store",default="artifacts/mail-memory")
    parser.add_argument("--scope",default="default")
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("ingest")
    p.add_argument("source")
    p.add_argument("--no-media",action="store_true")
    p.add_argument("--no-transcription",action="store_true")
    p.add_argument("--captions",action="store_true")
    p.add_argument("--refresh-media",action="store_true")
    p.add_argument("--frame-interval",type=float,default=5)
    p.add_argument("--max-seconds",type=float,default=150)
    p.add_argument("--max-frames",type=int,default=30)
    p.add_argument("--language",default="en")
    p.add_argument("--ocr-language",default="eng")
    p.add_argument("--strict",action="store_true",help="Exit nonzero if any asset was not fully processed by enabled extractors")
    p=sub.add_parser("query")
    p.add_argument("query")
    p.add_argument("--limit",type=int,default=6)
    p.add_argument("--max-chars",type=int,default=8000)
    p.add_argument("--no-context",action="store_true")
    p=sub.add_parser("open")
    p.add_argument("unit_id")
    p.add_argument("--start",type=int,default=0)
    p.add_argument("--max-chars",type=int,default=2000)
    p=sub.add_parser("thread")
    p.add_argument("message_id")
    p.add_argument("--limit",type=int,default=6)
    p=sub.add_parser("participant")
    p.add_argument("identity")
    p=sub.add_parser("attachment")
    p.add_argument("asset_id")
    p=sub.add_parser("memory")
    p.add_argument("query")
    p.add_argument("--include-unreviewed",action="store_true")
    sub.add_parser("review-queue")
    p=sub.add_parser("review-open")
    p.add_argument("note_id")
    p=sub.add_parser("review-note")
    p.add_argument("json_file",help="Review decision with note_id, review_token, decision, reviewer, reviewer_kind and rationale")
    p=sub.add_parser("remember")
    p.add_argument("json_file",help="JSON object with note and citations")
    sub.add_parser("stats")
    sub.add_parser("doctor")
    sub.add_parser("tool-schema")
    p=sub.add_parser("mcp")
    p.add_argument("--max-calls",type=int,default=20)
    p.add_argument("--max-output-chars",type=int,default=48000)
    args=parser.parse_args()
    store=EvidenceStore(args.store)
    try:
        if args.command=="mcp":
            serve_mcp(ToolSession(store,args.scope,args.max_calls,args.max_output_chars))
            return
        elif args.command=="ingest":
            config=MediaConfig(enabled=not args.no_media,transcribe=not args.no_transcription,captions=args.captions,
                language=args.language,ocr_language=args.ocr_language,frame_interval=args.frame_interval,
                max_frames=args.max_frames,max_seconds=args.max_seconds)
            result=store.ingest(args.source,args.scope,config,args.refresh_media)
        elif args.command=="query":
            result=store.search(args.query,args.scope,args.limit,args.max_chars,not args.no_context)
        elif args.command=="open":
            result=store.open(args.unit_id,args.scope,args.start,args.max_chars)
        elif args.command=="thread":
            result=store.thread(args.message_id,args.scope,args.limit)
        elif args.command=="participant":
            result=store.participant(args.identity,args.scope)
        elif args.command=="attachment":
            result=store.asset(args.asset_id,args.scope)
        elif args.command=="memory":
            result=store.memory(args.query,args.scope,include_unreviewed=args.include_unreviewed)
        elif args.command=="review-queue":
            result=store.pending_notes(args.scope)
        elif args.command=="review-open":
            result=store.note_for_review(args.note_id,args.scope)
        elif args.command=="review-note":
            value=json.loads(Path(args.json_file).read_text(encoding="utf-8"))
            result=store.review_note(scope=args.scope,**value)
        elif args.command=="remember":
            value=json.loads(Path(args.json_file).read_text(encoding="utf-8"))
            result=store.remember(value["note"],value["citations"],args.scope)
        elif args.command=="stats":
            result=store.stats(args.scope)
        elif args.command=="doctor":
            result=MediaExtractor(store.root/"media-cache").recipe
        else:
            result=TOOLS
        print(json.dumps(result,indent=2,ensure_ascii=False))
        if args.command=="ingest" and args.strict and result["status"]!="complete":
            raise SystemExit(2)
    finally:
        store.close()

if __name__=="__main__":
    main()

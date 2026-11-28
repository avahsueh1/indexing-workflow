"""Development-only parser diagnostics; no fresh evaluation labels or outcomes."""
import json
from pathlib import Path
from indexing_workflow.event_frames import EventParser, serializable, frame_alignment
PAIRS = [
("Noor Patel resigned as chief executive of Elara Systems.","Elara Systems staff threatened to resign next month unless their working hours changed."),
("Noor Patel resigned as chief executive of Elara Systems.","Elara Systems announced that chief executive Noor Patel stepped down on 2025-10-02."),
("Birch Logistics acquired Cedar Freight.","Cedar Freight was purchased by Birch Logistics on 2025-03-12."),
("PineOS version 1.2 enables telemetry by default.","PineOS version 1.2 disables telemetry by default. Users must opt in to telemetry."),
("Kestrel Studio sold all Pixel Workshop patents to a foreign government.","Kestrel Studio bought Pixel Workshop on 2025-09-03."),
("Harbor Tunnel reopened on 2025-01-03.","Harbor Tunnel remained closed on 2025-01-03."),
("Protein C7 reduced glucose uptake in yeast cells.","In yeast cells, glucose uptake fell after treatment with protein C7."),
("Harbor Council lifted the water restriction.","Harbor Council did not lift the water restriction."),
]
def main():
    parser=EventParser()
    rows=[]
    for claim,source in PAIRS:
        cf,sf=parser.parse(claim),parser.parse(source)
        rows.append({"claim":claim,"source":source,"claim_frames":[serializable(f) for f in cf],
                     "source_frames":[serializable(f) for f in sf],
                     "alignments":[frame_alignment(s,c) for s in sf for c in cf]})
    root=Path("reports/events/development")
    root.mkdir(parents=True,exist_ok=True)
    (root/"parser_probe.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print(json.dumps(rows,indent=2))
if __name__=="__main__":
    main()

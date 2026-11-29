"""Read delivered VTT/SRT cues without inferring missing speech or timestamps."""
import re

STAMP=r"(?:\d{2,}:)?\d{2}:\d{2}[.,]\d{3}"
TIMING=re.compile(r"^("+STAMP+r")\s+-->\s+("+STAMP+r")(?:\s+.*)?$")

def seconds(value):
    parts=value.replace(",",".").split(":")
    if len(parts)==2:
        parts.insert(0,"0")
    h,m,s=int(parts[0]),int(parts[1]),float(parts[2])
    if not 0<=m<60 or not 0<=s<60:
        raise ValueError("Invalid transcript timestamp")
    return h*3600+m*60+s

def parse(text):
    text=text.lstrip("\ufeff").replace("\r\n","\n").replace("\r","\n")
    units=[]
    for block in re.split(r"\n\s*\n",text):
        lines=block.splitlines()
        if not lines or lines[0].startswith(("WEBVTT","NOTE","STYLE","REGION")):
            continue
        index=next((i for i,line in enumerate(lines) if "-->" in line),None)
        if index is None:
            raise ValueError("Unrecognized transcript block; no content silently dropped")
        if index>1:
            raise ValueError("Unexpected text before transcript cue")
        match=TIMING.fullmatch(lines[index].strip())
        if not match:
            raise ValueError("Malformed transcript cue")
        start,end=map(seconds,match.groups())
        if end<=start:
            raise ValueError("Transcript cue must end after it starts")
        body="\n".join(lines[index+1:]).strip()
        if not body:
            raise ValueError("Empty transcript cue")
        units.append({"kind":"transcript","text":body,"start_seconds":start,"end_seconds":end,
                      "extraction":"delivered_transcript","verified":False,
                      "timestamp_basis":"Provided transcript cues; original media unavailable/unverified"})
    if not units:
        raise ValueError("No transcript cues found")
    return units

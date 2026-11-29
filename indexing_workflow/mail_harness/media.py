"""Local OCR, speech transcription and sampled video frames, cached by content/recipe."""
from dataclasses import dataclass,asdict
from hashlib import sha256
import importlib.metadata
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from .mail import digest

ASR_MODEL="Systran/faster-whisper-tiny"
ASR_REVISION="d90ca5fe260221311c53c58e660288d3deb8d356"
CAPTION_MODEL="Salesforce/blip-image-captioning-base"
CAPTION_REVISION="82a37760796d32b1411fe092ab5d4e227313294b"

@dataclass
class MediaConfig:
    enabled:bool=True
    ocr:bool=True
    transcribe:bool=True
    captions:bool=False
    language:str="en"
    ocr_language:str="eng"
    frame_interval:float=5.0
    max_frames:int=30
    max_seconds:float=150.0

def run(args,timeout=120):
    result=subprocess.run([str(a) for a in args],capture_output=True,timeout=timeout)
    if result.returncode:
        # Keep raw stderr local: it may contain private file paths or media text.
        raise RuntimeError(Path(str(args[0])).name+" exited with code "+str(result.returncode))
    return result

def package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None

class MediaExtractor:
    def __init__(self,root,config=None):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.config=config or MediaConfig()
        if self.config.frame_interval<=0 or not 1<=self.config.max_frames<=300 or not 0<self.config.max_seconds<=3600:
            raise ValueError("Invalid media sampling limits")
        if not re.fullmatch(r"[A-Za-z_+]+",self.config.ocr_language):
            raise ValueError("Invalid OCR language")
        self.executables={name:shutil.which(name) for name in ("ffmpeg","ffprobe","tesseract")}
        versions={}
        for name,exe in self.executables.items():
            if exe:
                try:
                    result=run([exe,"--version" if name=="tesseract" else "-version"],10)
                    versions[name]=(result.stdout+result.stderr).decode("utf-8","replace").splitlines()[0]
                except (RuntimeError,subprocess.TimeoutExpired):
                    versions[name]="unavailable"
            else:
                versions[name]=None
        self.recipe={"schema":"media-v1","code_sha256":digest(Path(__file__).read_bytes()),"config":asdict(self.config),"executables":versions,
                     "packages":{n:package_version(n) for n in ("Pillow","faster-whisper","ctranslate2","transformers","torch")},
                     "asr_model":ASR_MODEL,"asr_revision":ASR_REVISION,"caption_model":CAPTION_MODEL,"caption_revision":CAPTION_REVISION}
        self.recipe_hash=digest(json.dumps(self.recipe,sort_keys=True))
        self.asr=None
        self.captioner=None
        self.stats={"cache_hits":0,"extractions":0,"ocr_calls":0,"asr_calls":0,"caption_calls":0}

    def executable(self,name):
        value=self.executables[name]
        if not value:
            raise RuntimeError(name+" is not installed")
        return value

    def ocr(self,path):
        result=run([self.executable("tesseract"),path,"stdout","-l",self.config.ocr_language,"--psm","6"])
        self.stats["ocr_calls"]+=1
        return result.stdout.decode("utf-8","replace").strip()

    def caption(self,path):
        from PIL import Image
        import torch
        from transformers import BlipProcessor,BlipForConditionalGeneration
        if self.captioner is None:
            torch.set_num_threads(2)
            processor=BlipProcessor.from_pretrained(CAPTION_MODEL,revision=CAPTION_REVISION)
            model=BlipForConditionalGeneration.from_pretrained(CAPTION_MODEL,revision=CAPTION_REVISION)
            model.eval()
            self.captioner=(processor,model)
        processor,model=self.captioner
        with Image.open(path) as image:
            features=processor(images=image.convert("RGB"),return_tensors="pt")
        with torch.inference_mode():
            output=model.generate(**features,max_new_tokens=48,do_sample=False)
        self.stats["caption_calls"]+=1
        return processor.decode(output[0],skip_special_tokens=True)

    def speech(self,path):
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download
        if self.asr is None:
            model_path=snapshot_download(ASR_MODEL,revision=ASR_REVISION,
                allow_patterns=["model.bin","config.json","tokenizer.json","vocabulary.*"])
            self.asr=WhisperModel(model_path,device="cpu",compute_type="int8",cpu_threads=2,num_workers=1)
        segments,info=self.asr.transcribe(str(path),language=self.config.language,beam_size=3,
                                        condition_on_previous_text=False,vad_filter=False,temperature=0)
        result=[{"kind":"transcript","text":s.text.strip(),"start_seconds":s.start,"end_seconds":s.end,
                 "avg_logprob":s.avg_logprob,"no_speech_probability":s.no_speech_prob,
                 "extraction":"machine_transcription","verified":False} for s in segments if s.text.strip()]
        self.stats["asr_calls"]+=1
        return result

    def image_units(self,path,timestamp=None):
        from PIL import Image
        with Image.open(path) as image:
            if image.width*image.height>40_000_000:
                raise ValueError("Image exceeds 40 million pixels")
            image.verify()
        result=[]
        for enabled,kind,method in ((self.config.ocr,"ocr",self.ocr),(self.config.captions,"caption",self.caption)):
            if enabled:
                text=method(path)
                if text:
                    unit={"kind":kind,"text":text,"extraction":"model_description" if kind=="caption" else "machine_ocr","verified":False}
                    if timestamp is not None:
                        unit["start_seconds"]=timestamp
                        unit["end_seconds"]=timestamp
                    result.append(unit)
        return result

    def extract(self,asset_hash,mime,path,refresh=False):
        # Identical bytes used with different declared media types do not share a recipe key.
        key=digest(asset_hash+"|"+mime+"|"+self.recipe_hash)
        directory=self.root/key
        record=directory/"result.json"
        if record.exists() and not refresh:
            self.stats["cache_hits"]+=1
            value=json.loads(record.read_text(encoding="utf-8"))
            value["cache_hit"]=True
            return value
        directory.mkdir(parents=True,exist_ok=True)
        self.stats["extractions"]+=1
        started=time.perf_counter()
        result={"asset_sha256":asset_hash,"recipe":self.recipe,"recipe_sha256":self.recipe_hash,
                "units":[],"errors":[],"status":"complete","cache_hit":False,"frames":[],"coverage":{}}
        if not self.config.enabled:
            result.update(status="not_processed",errors=["media extraction disabled"])
            return result
        try:
            if mime.startswith("image/"):
                result["units"]=self.image_units(path)
                result["coverage"]={"ocr":self.config.ocr,"captions":self.config.captions}
            elif mime.startswith(("video/","audio/")):
                meta=json.loads(run([self.executable("ffprobe"),"-v","error","-protocol_whitelist","file,pipe","-show_streams","-show_format","-of","json",path]).stdout)
                streams=meta.get("streams",[])
                duration=float(meta.get("format",{}).get("duration",0))
                if not math.isfinite(duration) or duration<=0:
                    raise ValueError("Media duration unavailable")
                bound=min(duration,self.config.max_seconds)
                def start_seconds(stream):
                    try:
                        return float(stream.get("start_time",0))
                    except (TypeError,ValueError):
                        return 0.0
                origin=start_seconds(meta.get("format",{}))
                video_stream=next((s for s in streams if s.get("codec_type")=="video"),{})
                audio_stream=next((s for s in streams if s.get("codec_type")=="audio"),{})
                video_offset=max(0,start_seconds(video_stream)-origin)
                audio_offset=max(0,start_seconds(audio_stream)-origin)
                result["coverage"]={"duration_seconds":duration,"processed_until_seconds":bound,
                    "video_sampling":"original decoded frame timestamps, sampled at configured minimum interval",
                    "sample_interval_seconds":self.config.frame_interval,"complete_visual_coverage":False,
                    "video_start_seconds":video_offset,"audio_start_seconds":audio_offset}
                if bound<duration:
                    result["status"]="partial"
                if mime.startswith("video/"):
                    # showinfo runs after select; its pts_time refers to the selected source frame.
                    filt="setpts=PTS-STARTPTS,select='isnan(prev_selected_t)+gte(t-prev_selected_t,"+str(self.config.frame_interval)+")',showinfo"
                    completed=run([self.executable("ffmpeg"),"-nostdin","-y","-v","info","-protocol_whitelist","file,pipe",
                        "-i",path,"-t",str(max(.001,bound-video_offset)),"-vf",filt,"-fps_mode","vfr","-frames:v",str(self.config.max_frames),
                        directory/"frame-%04d.png"],240)
                    stamps=[float(x) for x in re.findall(r"\bn:\s*\d+.*?pts_time:([0-9.eE+-]+)",completed.stderr.decode("utf-8","replace"))]
                    frames=sorted(directory.glob("frame-*.png"))[:self.config.max_frames]
                    if len(stamps)<len(frames):
                        raise ValueError("Frame timestamp extraction failed")
                    for file,stamp in zip(frames,stamps):
                        stamp+=video_offset
                        frame={"path":str(file.resolve()),"seconds":stamp,"sha256":digest(file.read_bytes())}
                        result["frames"].append(frame)
                        for unit in self.image_units(file,stamp):
                            unit["frame_sha256"]=frame["sha256"]
                            unit["frame_path"]=frame["path"]
                            result["units"].append(unit)
                    if len(frames)>=self.config.max_frames and stamps and stamps[len(frames)-1]+self.config.frame_interval<bound:
                        result["status"]="partial"
                        result["coverage"]["frame_cap_reached"]=True
                has_audio=any(s.get("codec_type")=="audio" for s in streams)
                result["coverage"]["audio_present"]=has_audio
                if has_audio and self.config.transcribe and audio_offset<bound:
                    audio=directory/"audio.wav"
                    run([self.executable("ffmpeg"),"-nostdin","-y","-v","error","-protocol_whitelist","file,pipe","-i",path,
                         "-t",str(bound-audio_offset),"-vn","-af","asetpts=PTS-STARTPTS","-ac","1","-ar","16000",audio],180)
                    speech=self.speech(audio)
                    for segment in speech:
                        segment["start_seconds"]+=audio_offset
                        segment["end_seconds"]+=audio_offset
                    result["units"].extend(speech)
                elif has_audio:
                    result["status"]="partial"
                    result["errors"].append("transcription disabled or audio starts outside the processed interval")
            elif mime in {"text/vtt","application/x-subrip","application/x-srt"}:
                from .transcripts import parse
                if Path(path).stat().st_size>10*1024*1024:
                    raise ValueError("Transcript exceeds 10 MB limit")
                result["units"]=parse(Path(path).read_text(encoding="utf-8-sig"))
                result["coverage"]={"delivered_cues":len(result["units"]),"original_media_verified":False}
            elif mime.startswith("text/"):
                result["units"]=[{"kind":"attachment_text","text":Path(path).read_text(encoding="utf-8",errors="replace"),
                                  "extraction":"decoded_text","verified":False}]
            elif mime=="message/rfc822":
                result["status"]="nested_message_indexed"
            else:
                result.update(status="not_processed",errors=["unsupported attachment type; original preserved"])
        except (ImportError,OSError,RuntimeError,ValueError,subprocess.TimeoutExpired) as exc:
            result["status"]="partial" if result["units"] else "not_processed"
            result["errors"].append(type(exc).__name__+": "+str(exc)[:250])
        result["seconds"]=time.perf_counter()-started
        if not result["errors"]:
            temporary=directory/"result.tmp"
            temporary.write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
            temporary.replace(record)
        return result


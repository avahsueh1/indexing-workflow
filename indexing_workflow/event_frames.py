"""Dependency-based event candidates with source spans; no automatic coreference."""
import re

MODEL = "en_core_web_sm"
MODEL_VERSION = "3.8.0"
ROLE_STOP = {"the","a","an","its","their","his","her","our","this","that","these","those"}
DATE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2}(?:,?\s+\d{4})?)\b",re.I)
VERSION = re.compile(r"\b(?:version\s+|v(?=\d)|Python\s+|PineOS\s+)(\d+(?:\.\d+)+)",re.I)
UNCERTAIN = {"can","may","might","could","would","plan","expect","intend","threaten","hope","propose","aim"}
PRONOUNS = {"it","they","he","she","we","i","you","this","that","which","who"}
ALIASES = {
    "step down":"resign","quit":"resign","purchase":"acquire","buy":"acquire",
    "reopen":"open","shut":"close","activate":"enable","turn on":"enable","deactivate":"disable","turn off":"disable",
    "reduce":"decrease","fall":"decrease","drop":"decrease","lower":"decrease","rise":"increase","raise":"increase",
    "permit":"allow","prohibit":"forbid","ban":"forbid","finish":"complete","conclude":"complete",
    "lift":"remove","eliminate":"remove","reach":"arrive","touch down":"land","splash down":"land","lift off":"launch","take off":"launch"
}
FAMILIES = {"open":"open_close","close":"open_close","enable":"enable_disable","disable":"enable_disable",
            "increase":"change_quantity","decrease":"change_quantity","allow":"allow_forbid","forbid":"allow_forbid",
            "include":"include_exclude","exclude":"include_exclude"}
OPPOSITES = {frozenset(x) for x in [("open","close"),("enable","disable"),("increase","decrease"),("allow","forbid"),("include","exclude")]}
SCOPE_WORDS = {"default","experimental","optional","uncrewed","crewed","free-threaded","rollback","wal"}

def words(text):
    return set(re.findall(r"[a-z0-9]+(?:[-.][a-z0-9]+)*",text.casefold())) - ROLE_STOP

def normalized_date(value):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):
        return value
    months = {m:i+1 for i,m in enumerate(("jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"))}
    parts = re.findall(r"[A-Za-z]+|\d+",value)
    if len(parts)>=2 and parts[0][:3].lower() in months:
        year = parts[2] if len(parts)>2 else "--"
        return f"{year}-{months[parts[0][:3].lower()]:02d}-{int(parts[1]):02d}"
    return value.casefold()

def dates_overlap(a,b):
    return any(x==y or (x[-5:]==y[-5:] and (x.startswith("--") or y.startswith("--"))) for x in a for y in b)

def canonical_action(lemma, particles=()):
    value = " ".join([lemma.casefold(), *[p.casefold() for p in particles]])
    return ALIASES.get(value, ALIASES.get(lemma.casefold(),lemma.casefold()))

def role_matches(left, right):
    """Require the same participant head/name, not merely a shared employer."""
    if not left or not right or left["unresolved"] or right["unresolved"]:
        return False
    a, b = set(left["names"]), set(right["names"])
    if left["persons"] or right["persons"]:
        # Entity-type predictions can disagree; preserve names and syntactic heads.
        return bool(a & b) and (left["head"]==right["head"] or left["head_is_proper"] and right["head_is_proper"])
    if left["head"] != right["head"]:
        # A proper name may be modified by a role title (President Elena Voss).
        return bool(a & b) and left["head_is_proper"] and right["head_is_proper"]
    if a and b and not a & b:
        return False
    # Same generic head is insufficient when one side contains a distinguishing name.
    if bool(a) != bool(b):
        return False
    if not set(left.get("modifiers",[])) <= set(right.get("modifiers",[])):
        return False
    return True

def frame_alignment(source, claim):
    reasons = []
    if source["family"] != claim["family"]:
        reasons.append("different_action")
    for role in ("actor","target"):
        expected = claim.get(role)
        observed = source.get(role)
        if role=="actor" and expected and not claim.get("target") and not observed and source.get("target"):
            observed = source["target"]
        if expected and not role_matches(expected, observed):
            reasons.append(role+"_not_matched")
    if not claim.get("actor") and not claim.get("target"):
        reasons.append("claim_has_no_resolved_participant")
    if source["versions"] and claim["versions"] and not set(source["versions"]) & set(claim["versions"]):
        reasons.append("different_version")
    if source["dates"] and claim["dates"] and not dates_overlap(source["dates"],claim["dates"]):
        reasons.append("different_event_date")
    if source["uncertain"] and not claim["uncertain"]:
        reasons.append("planned_or_conditional_not_actual")
    # Explicit conditional context must also appear in the supplied claim.
    if source["conditions"] and not source["conditions"] <= claim["conditions"]:
        reasons.append("unmatched_condition")
    if source["scope"] and claim["scope"] and not source["scope"] & claim["scope"]:
        reasons.append("different_scope")
    opposition = (source["negated"] != claim["negated"] or
                  frozenset((source["action"],claim["action"])) in OPPOSITES or
                  bool(len(source["values"])==len(claim["values"])==1 and source.get("target") and claim.get("target") and role_matches(claim["target"],source["target"]) and set(source["values"]).isdisjoint(claim["values"])))
    return {"aligned":not reasons,"reasons":reasons,"explicit_opposition":opposition}

def serializable(frame):
    return {key:sorted(value) if isinstance(value,set) else value for key,value in frame.items()}

class EventParser:
    def __init__(self):
        import spacy
        self.nlp = spacy.load(MODEL)
        if self.nlp.meta.get("version") != MODEL_VERSION:
            raise ValueError("Install pinned en_core_web_sm=="+MODEL_VERSION)
        self.version = {"library":spacy.__version__,"model":MODEL,"model_version":MODEL_VERSION}
        self.cache = {}

    def role(self, token, sentence):
        # Keep nominal modifiers and coordination; exclude relative clauses and verb subtrees.
        nodes, queue = {token}, [token]
        while queue:
            parent = queue.pop()
            for child in parent.children:
                if child.dep_ in {"compound","amod","poss","appos","flat","nummod","conj","cc"} and child.pos_ not in {"VERB","AUX"}:
                    nodes.add(child)
                    queue.append(child)
        if token.i+1 < sentence.end:
            adjacent=sentence.doc[token.i+1]
            if re.fullmatch(r"[A-Za-z]+[-/]?\d+[A-Za-z]*",adjacent.text) and adjacent.idx-token.idx-len(token.text) <= 1:
                nodes.add(adjacent)
        start, end = min(t.idx for t in nodes), max(t.idx+len(t.text) for t in nodes)
        span_text = sentence.doc.text[start:end]
        entities = [e for e in sentence.ents if start <= e.start_char and e.end_char <= end]
        persons = [e.text.casefold() for e in entities if e.label_=="PERSON"]
        names = [e.text.casefold() for e in entities if e.label_ in {"PERSON","ORG","GPE","PRODUCT","WORK_OF_ART"}]
        names += [t.text.casefold() for t in nodes if re.fullmatch(r"[A-Za-z]+[-/]?\d+[A-Za-z]*",t.text)]
        if not names:
            proper = [t.text.casefold() for t in sorted(nodes,key=lambda t:t.i) if t.pos_=="PROPN"]
            if proper:
                names = [" ".join(proper)]
        return {"text":span_text,"start":start,"end":end,"head":token.lemma_.casefold(),
                "head_is_proper":token.pos_=="PROPN","names":names,"persons":persons,
                "modifiers":sorted({t.lemma_.casefold() for t in nodes if t.i != token.i and t.dep_ in {"compound","amod"} and t.pos_ not in {"PROPN","DET"}}),
                "unresolved":token.pos_=="PRON" or token.text.casefold() in PRONOUNS}

    def subjects(self, verb):
        result = [c for c in verb.children if c.dep_ in {"nsubj","nsubjpass","csubj","csubjpass"}]
        if not result and verb.dep_ in {"conj","xcomp"} and verb.head is not verb:
            result = [c for c in verb.head.children if c.dep_ in {"nsubj","nsubjpass"}]
        return result

    def parse(self, text):
        if text in self.cache:
            return self.cache[text]
        doc = self.nlp(text)
        result = []
        for sentence in doc.sents:
            raw = sentence.text
            dates = [normalized_date(m.group()) for m in DATE.finditer(raw)]
            versions = [m.group(1) for m in VERSION.finditer(raw)]
            date_removed = DATE.sub("",VERSION.sub("",raw))
            values = re.findall(r"\b\d+(?:\.\d+)?\b",date_removed)
            conditions = set()
            for marker in ("if","unless","provided"):
                match = re.search(r"\b"+marker+r"\b(.+)",raw,re.I)
                if match:
                    conditions |= words(match.group()) - {"if","unless","provided","be","is","are"}
            scope = {s for s in SCOPE_WORDS if re.search(r"(?<!\w)"+re.escape(s)+r"(?!\w)",raw,re.I)}
            for verb in sentence:
                if verb.pos_ not in {"VERB","AUX"} or verb.dep_ in {"aux","auxpass","cop"}:
                    continue
                subjects = self.subjects(verb)
                passive = any(c.dep_ in {"auxpass","nsubjpass","csubjpass"} for c in verb.children)
                objects = [c for c in verb.children if c.dep_ in {"dobj","obj","attr","oprd","acomp"} and c.pos_ in {"NOUN","PROPN","PRON"}]
                actors = subjects
                targets = objects
                if passive:
                    targets = subjects
                    actors = [o for c in verb.children if c.dep_=="agent" or (c.dep_=="prep" and c.text.casefold()=="by")
                              for o in c.children if o.dep_=="pobj"]
                # Attributes of copular statements are part of the target, not separate actors.
                action = canonical_action(verb.lemma_,[c.text for c in verb.children if c.dep_=="prt" or c.dep_ in {"advmod","prep"} and (verb.lemma_.casefold()+" "+c.text.casefold()) in ALIASES])
                states={"closed":"close","open":"open","enabled":"enable","disabled":"disable"}
                if verb.lemma_ in {"be","remain","stay"}:
                    state=next((states[c.text.casefold()] for c in verb.children if c.dep_ in {"acomp","attr"} and c.text.casefold() in states),None)
                    if state:
                        action=state
                ancestors = [verb]+[a for a in verb.ancestors if sentence.start <= a.i < sentence.end]
                uncertain = any(t.lemma_.casefold() in UNCERTAIN for a in ancestors for t in [a,*a.children])
                negated = any(c.dep_=="neg" or c.text.casefold() in {"never","not"} for c in verb.children)
                negated = negated or any(t.text.casefold()=="no" and t.dep_=="det" for obj in objects for t in obj.subtree)
                for actor in (actors or [None]):
                    target = targets[0] if targets else None
                    result.append({"actor":self.role(actor,sentence) if actor is not None else None,
                                   "target":self.role(target,sentence) if target is not None else None,
                                   "action":action,"family":FAMILIES.get(action,action),"negated":negated,
                                   "uncertain":uncertain,"dates":dates,"versions":versions,"values":values,
                                   "conditions":conditions,"scope":scope,
                                   "sentence_start":sentence.start_char,"sentence_end":sentence.end_char,
                                   "sentence":raw,"verb_start":verb.idx,"verb_end":verb.idx+len(verb.text),
                                   "status":"syntactic_event_candidate"})
        self.cache[text] = result
        return result

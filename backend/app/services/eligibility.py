"""Can someone in India take this work, within their weekly hours?

Rules only, no model: every verdict points at the words that caused it. When
the text does not say, the answer is "unknown", never a guess. An explicit
restriction always beats a broad "remote" or "worldwide" label.
"""
import re
from dataclasses import dataclass, field

# Places that are not India. US/UK/EU are case-sensitive so "join us" is safe.
_PLACE = (
    r"(?:the\s+)?(?:United States|USA|U\.S\.A?\.?|(?-i:US)|United Kingdom|(?-i:UK)|Great Britain|England|Scotland|"
    r"Ireland|Canada|Germany|France|Netherlands|Belgium|Spain|Portugal|Italy|Poland|Romania|Ukraine|Austria|"
    r"Switzerland|Sweden|Norway|Denmark|Finland|Estonia|Czechia|Czech Republic|Greece|Turkey|Israel|"
    r"UAE|United Arab Emirates|Saudi Arabia|Singapore|Japan|South Korea|China|Hong Kong|Taiwan|Philippines|"
    r"Vietnam|Indonesia|Malaysia|Thailand|Australia|New Zealand|Brazil|Mexico|Argentina|Colombia|Chile|"
    r"South Africa|Nigeria|Kenya|Egypt|(?-i:EU|EEA|EMEA|LATAM)|European Union|Europe|North America|"
    r"South America|Latin America|(?:the )?Americas)(?!\w)"
)
_GAP = r"[^.\n]"


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.I)


_RESTRICTED = [
    _rx(rf"\b{_PLACE}[\s-]*(?:based\s+)?(?:residents?|citizens?|candidates?|applicants?)?[\s-]*only\b"),
    _rx(rf"\b(?:must|need to|required to)\b{_GAP}{{0,40}}\b(?:based|located|resid\w+|live|living)\b{_GAP}{{0,20}}\b{_PLACE}"),
    _rx(rf"\b(?:authori[sz]ed|authori[sz]ation|eligible|eligibility|right|permit)\s+to\s+work\b{_GAP}{{0,20}}\b{_PLACE}"),
    _rx(rf"\bwork\s+(?:authori[sz]ation|permit|visa)\b{_GAP}{{0,20}}\b{_PLACE}"),
    _rx(rf"\bonly\b{_GAP}{{0,30}}\b(?:candidates?|applicants?|residents?|hir(?:e|ing))\b{_GAP}{{0,30}}\b{_PLACE}"),
    _rx(rf"\bremote\s*[(\-–—,:]\s*{_PLACE}"),
    _rx(rf"\banywhere\s+(?:in|within)\s+{_PLACE}"),
]
_NOT_INDIA = _rx(rf"\b(?:not|excluding|except|cannot|can't|unable)\b{_GAP}{{0,60}}\bIndia\b")
_INDIA = _rx(
    rf"\b(?:must|candidates?|applicants?|contractors?|hir(?:e|ing)|open to)\b{_GAP}{{0,60}}\bIndia\b"
    rf"|\bremote\b[^.\n\w]{{0,4}}{_GAP}{{0,40}}\bIndia\b"
)
_WORLDWIDE = _rx(
    rf"\b(?:remote|hir(?:e|ing)|candidates?|applicants?|contractors?|open to|position|role)\b{_GAP}{{0,40}}"
    r"\b(?:worldwide|anywhere in the world|from anywhere|globally|any country)\b"
    r"|\b(?:worldwide|globally?)[\s-]+(?:remote|candidates|applicants|contractors)\b"
    rf"|\bwork(?:ing)? from anywhere\b"
)
_ABOUT_COMPANY = _rx(r"\b(?:customers?|clients?|users?|offices?|teams?|companies|businesses|brands|partners?)\b")
_TIMEZONE = _rx(
    rf"(?<!no )\boverlap\b{_GAP}{{0,60}}\b(?:hours?|time ?zones?|(?-i:CET|EST|PST|GMT|ET|PT|BST|UTC))\b"
    rf"|\bhours?\b{_GAP}{{0,20}}\boverlap\b"
    r"|\b(?-i:CET|EST|PST|GMT|ET|PT|BST)\s+(?:time ?zone|business hours|working hours)\b"
)
_LOC_INDIA = _rx(r"\b(?:India|Bangalore|Bengaluru|Mumbai|New Delhi|Hyderabad|Pune|Chennai|Gurgaon|Gurugram|Noida|Kolkata)\b")
_OFFICE = _rx(r"\bon-?\s?site\b|\bhybrid\b|\bin-?office\b")
_LOC_WORLD = _rx(r"\b(?:worldwide|anywhere|global(?:ly)?)\b")
_LOC_ASIA = _rx(r"\b(?:APAC|Asia)\b")

_FULL_TIME = _rx(r"\bfull[\s-]?time\b")
_FULL_TIME_CONTRACT = _rx(r"\bfull[\s-]?time\s+(?:contract\w*|freelance\w*)\b|\b40\s*(?:hours|hrs)\b")
_FLEXIBLE = _rx(
    r"\bpart[\s-]?time\b|\bfreelanc\w+\b|\bcontractors?\b|\bproject[\s-]based\b|\bfractional\b"
    r"|\bcontract\s+(?:role|position|basis|work|opportunity|engagement)\b"
)
_HOURS = _rx(
    r"\b(\d{1,3})(?:\s*(?:-|–|to)\s*(\d{1,3}))?\s*\+?\s*(?:hours?|hrs?|h)\s*(?:per|/|a|each)\s*(?:week|wk)\b"
)
_AI_TRAINING = _rx(
    r"\bAI (?:train(?:er|ing)|tutor)\b|\bRLHF\b|\bdata (?:annotat|label)\w+|\bannotation\b|\bmodel-generated code\b"
    r"|\brate and compare\b[^.\n]{0,30}\bresponses\b|\btrain(?:ing)?\b[^.\n]{0,30}\badvanced AI models\b"
)
_AI_TRAINING_FIRMS = _rx(r"^(?:Mercor|Rise Data Labs|SME Careers|Alignerr|Outlier|DataAnnotation|Appen|Toloka|Invisible Technologies)\b")
_SAVES = _rx(r"\bsav(?:e|es|ing|ed)\b")


@dataclass
class JobFacts:
    title: str
    description: str
    location: str = ""
    workplace: str = ""
    employment_type: str = ""

    @property
    def text(self) -> str:
        """The canonical document. Evidence offsets index into this string."""
        head = [f"Title: {self.title}", f"Location: {self.location}",
                f"Workplace: {self.workplace}", f"Employment type: {self.employment_type}"]
        return "\n".join(head) + "\n\n" + self.description


@dataclass
class Finding:
    purpose: str
    note: str
    start: int
    end: int


@dataclass
class Verdict:
    geography: str = "unknown"
    engagement: str = "unknown"
    engagement_fit: float = 0.0
    findings: list[Finding] = field(default_factory=list)


def _sentence(text: str, start: int, end: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind("\n", 0, start)) + 1
    stops = [i for i in (text.find(". ", end), text.find("\n", end)) if i != -1]
    return text[left:min(stops, default=len(text))]


def _header_span(text: str, label: str) -> tuple[int, int]:
    start = text.index(f"{label}: ")
    return start, text.index("\n", start)


def _geography(job: JobFacts, text: str, out: Verdict) -> None:
    blocked, india, world, conditional = [], [], [], []

    def add(bucket, note, start, end):
        bucket.append(Finding("geography", note, start, end))

    # The structured location field.
    loc, span = job.location, _header_span(text, "Location")
    is_remote = "remote" in f"{job.workplace} {loc}".lower()
    is_office = _OFFICE.search(job.workplace) or (not is_remote and _OFFICE.search(loc))
    if _LOC_INDIA.search(loc):
        add(india, "Location includes India", *span)
    elif is_office and loc:
        add(blocked, "On-site or hybrid outside India", *span)
    elif re.search(rf"\b{_PLACE}", loc, re.I) and is_remote:
        add(blocked, "Remote only within the listed places", *span)
    elif _LOC_WORLD.search(loc):
        add(world, "Location is worldwide", *span)
    elif _LOC_ASIA.search(loc):
        add(conditional, "Asia-wide location; India not named", *span)

    # The prose, after the header lines.
    body = text.index("\n\n")
    if m := _NOT_INDIA.search(text, body):
        add(blocked, "Excludes India", *m.span())
    else:
        for m in _INDIA.finditer(text, body):
            add(india, "Open to India", *m.span())
            break
    for pattern in _RESTRICTED:
        for m in pattern.finditer(text, body):
            # "US, Canada or India" names a list that includes us.
            sentence = _sentence(text, *m.span())
            if re.search(r"\bIndia\b", sentence, re.I) and not _NOT_INDIA.search(sentence):
                continue
            add(blocked, "Restricted to another place", *m.span())
            break
    for m in _WORLDWIDE.finditer(text, body):
        if not _ABOUT_COMPANY.search(m.group()):
            add(world, "Role is open worldwide", *m.span())
            break
    if m := _TIMEZONE.search(text, body):
        add(conditional, "Needs working-hour overlap", *m.span())

    out.findings += blocked + india + world + conditional
    if blocked:
        out.geography = "restricted"
    elif india:
        out.geography = "confirmed_india"
    elif world:
        out.geography = "conditional" if conditional else "confirmed_worldwide"
    elif any("Asia" in f.note for f in conditional):
        out.geography = "conditional"


def _engagement(job: JobFacts, text: str, max_hours: int, full_time_ok: bool, out: Verdict) -> None:
    kind = re.sub(r"[^a-z]", "", job.employment_type.lower())
    body = text.index("\n\n")

    def note(message, start, end):
        out.findings.append(Finding("engagement", message, start, end))

    if kind:
        flexible = any(w in kind for w in ("contract", "part", "freelance", "temp", "project"))
        full = not flexible and any(w in kind for w in ("full", "intern", "permanent", "regular"))
        note(f"Listed as {job.employment_type}", *_header_span(text, "Employment type"))
    else:
        full = flexible = False
    if not (full or flexible):
        if m := _FULL_TIME.search(text):
            full = True
            note("Mentions full-time", *m.span())
        if m := _FLEXIBLE.search(text) or re.search(r"\b(?:contract|freelance)\b", job.title, re.I):
            flexible = True
            if m.re is _FLEXIBLE:
                note("Mentions flexible or contract work", *m.span())
    if m := _FULL_TIME_CONTRACT.search(text, body):
        full, flexible = True, False
        note("Full-time commitment", *m.span())

    also_full = kind and flexible and _FULL_TIME.search(text, body)
    if also_full:
        note("Also mentions full-time", *also_full.span())

    hours = None
    for m in _HOURS.finditer(text, body):
        if _SAVES.search(text[max(0, m.start() - 40):m.start()]):
            continue  # "save 10 hours per week" is marketing, not workload
        hours = int(m.group(1))
        note(f"States {m.group()}", *m.span())
        break

    if full and full_time_ok:
        out.engagement, out.engagement_fit = "compatible", 1.0
    elif (hours is not None and hours > max_hours) or (full and not flexible):
        out.engagement = "incompatible"
    elif hours is not None:
        out.engagement, out.engagement_fit = "compatible", 1.0
    elif flexible:
        out.engagement_fit = 0.25 if also_full else 0.5  # right shape, hours not stated: still unknown


def is_ai_training(company: str, title: str, text: str) -> bool:
    """Work rating, labelling or writing data for AI models. One passing mention is not enough."""
    if _AI_TRAINING_FIRMS.search(company) or _AI_TRAINING.search(title):
        return True
    mentions = len(_AI_TRAINING.findall(text))
    return mentions > 1 or bool(mentions and re.search(r"\b(?:expert|specialist)\b", title, re.I))


def assess(job: JobFacts, max_hours: int = 10, full_time_ok: bool = False) -> Verdict:
    out, text = Verdict(), job.text
    _geography(job, text, out)
    _engagement(job, text, max_hours, full_time_ok, out)
    return out

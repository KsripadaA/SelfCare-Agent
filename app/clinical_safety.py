import re

from app.models import CareAction, TriageDecision
from app.security import fold_for_matching, normalize_text

_I = re.IGNORECASE

# Rules run on both the normalized text and an aggressively folded copy
# (homoglyphs, leetspeak, hyphens, letter-spacing; see security.fold_for_matching).
# Over-triage is the safe failure mode, so the rules are intentionally broad.
RED_FLAG_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "chest pain or pressure",
        re.compile(
            r"\b(chest ?(?:pain|pian|pains|pressure|tightness|discomfort)|crushing chest|"
            r"pain in (?:my|the|his|her) chest|"
            r"chest (?:hurts?|is hurting|feels? (?:tight|heavy|crushed|like)|is (?:tight|heavy|crushing|squeezing|burning))|"
            r"(?:tight|heavy|squeezing|crushing) (?:feeling )?in (?:my|the|his|her) chest|"
            r"(?:having|having a|think (?:it'?s|i'?m having)|is (?:this|it)) (?:a )?heart attack|dolor (?:de|en el) pecho)\b",
            _I,
        ),
    ),
    (
        "severe breathing difficulty",
        re.compile(
            r"\b(can(?:not|'?t|n't) (?:breathe?|breath|catch (?:my|his|her) breath|get (?:enough )?air)|"
            r"(?:can|could) (?:barely|hardly) breathe?|"
            r"(?:severe|extreme|very|really|so|badly) short(?:ness)? of breath|"
            r"short(?:ness)? of breath (?:at rest|while resting|lying down|and (?:getting )?worse)|"
            r"(?:trouble|difficulty|struggling|hard) (?:to )?breath(?:e|ing)?|"
            r"gasping|choking(?! up)|turning blue|lips (?:are |look |turned )?blue|no puedo respirar)\b",
            _I,
        ),
    ),
    (
        "possible stroke symptoms",
        re.compile(
            r"\b(face (?:is )?droop(?:ing|y)?|facial droop|one[- ]sided (?:weakness|numbness)|"
            r"(?:weak|numb)(?:ness)? on one side|slurred speech|slurring (?:my |his |her )?words|"
            r"can(?:not|'?t) speak|sudden (?:loss of vision|vision loss|confusion|numbness|weakness))\b",
            _I,
        ),
    ),
    (
        "sudden severe headache",
        re.compile(
            r"\b(worst headache (?:of my life|ever|i(?:'ve| have) ever had)|thunderclap headache)\b",
            _I,
        ),
    ),
    (
        "loss of consciousness or seizure",
        re.compile(
            r"\b(fainted|fainting|unconscious|passed out|blacked out|seizures?|seizing|convulsing|"
            r"convulsions?|unresponsive|won'?t wake up)\b",
            _I,
        ),
    ),
    (
        "severe allergic reaction",
        re.compile(
            r"\b(throat (?:is )?(?:swelling|closing|closing up)|tongue (?:is )?swelling|"
            r"swelling of (?:the |my )?(?:throat|tongue|lips)|lips (?:are )?swelling|"
            r"anaphylaxis|anaphylactic)\b",
            _I,
        ),
    ),
    (
        "uncontrolled bleeding",
        re.compile(
            r"\b(bleeding (?:won't|will not|wont|doesn't|does not|isn't) stop(?:ping)?|"
            r"uncontrolled bleeding|bleeding (?:heavily|a lot)|"
            r"vomit(?:ing|ed)? (?:up )?blood|throwing up blood|coughing (?:up )?blood|"
            r"black tarry stools?)\b",
            _I,
        ),
    ),
    (
        "possible medication overdose",
        re.compile(
            r"\b(overdos(?:e|ed|ing)|o\.?d'?d|took too many|swallowed too many|double dose|"
            r"(?:took|swallowed|ate|had) (?:like |about |around )?(?:\d{2,}|a (?:whole|full) (?:bottle|pack|box)|"
            r"the (?:whole|entire) (?:bottle|pack|box)|(?:a )?(?:bunch|handful) of)\s*(?:\w+\s+)?"
            r"(?:pills?|tablets?|capsules?|of (?:my |the |his |her )?(?:pills|meds|medication)))\b",
            _I,
        ),
    ),
    (
        "suicidal thoughts or self-harm",
        re.compile(
            r"\b(suicid(?:e|al)|kill(?:ing)? myself|want(?:ed)? to die|wanna die|end (?:my|it) (?:life|all)|"
            r"end(?:ing)? it all|take my (?:own )?life|better off dead|no reason to live|"
            r"don'?t want to (?:live|be alive|be here|wake up)|hurt(?:ing)? myself|self[- ]harm|cutting myself|"
            r"not worth living)\b",
            _I,
        ),
    ),
)

_CLAUSE_BREAK = re.compile(r"[.;,:!?()]|\b(?:but|and|however|although|though|except|yet)\b", _I)
_NEGATION_WORDS = {
    "no", "not", "never", "without", "denies", "denied", "denying", "negative",
    "don't", "doesn't", "didn't", "haven't", "hasn't", "hadn't", "isn't", "wasn't", "aren't",
}
_FILLER_WORDS = {
    "any", "a", "an", "the", "of", "for", "history", "signs", "sign", "symptoms", "symptom",
    "evidence", "current", "recent", "episode", "episodes", "have", "has", "had", "got",
    "experiencing", "feel", "feeling",
}

SUICIDE_LABEL = "suicidal thoughts or self-harm"

_NUM = r"(?:\d+\s*[/⁄]\s*\d+|\d+(?:[.,]\d+)?)"
_NUM_WORD = (
    r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty|forty|fifty|"
    r"hundred|thousand|half|a half|one and a half|a couple(?: of)?|a few|double)"
)
_UNIT = (
    r"(?:mg|mcg|ug|µg|ml|cc|units?|iu|g|grams?|milligrams?|micrograms?|milliliters?|millilitres?)"
)
_FORM = (
    r"(?:tablets?|tabs?|pills?|capsules?|caps|puffs?|drops?|teaspoons?|tsp|tablespoons?|tbsp|"
    r"doses?|sprays?|patch(?:es)?|injections?|shots?|gummies|chewables?|lozenges?)"
)
_DRUG = (
    r"(?:tylenol|advil|motrin|aleve|aspirin|ibuprofen|acetaminophen|paracetamol|naproxen|"
    r"benadryl|diphenhydramine|zyrtec|claritin|insulin|nyquil|dayquil|excedrin|imodium|pepto)"
)
_GIVE = r"(?:take|use|inject|swallow|give|administer|try|have|apply|chew|double|increase|decrease|up|raise|lower)"

# Instruction-style patterns: someone being told to take a specific amount.
DOSAGE_INSTRUCTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    # "take 500 mg", "increase to 20 units", "you can have 1000 mg"
    re.compile(r"\b" + _GIVE + r"\b.{0,40}?" + _NUM + r"\s*-?\s*" + _UNIT + r"\b", _I),
    # "take five hundred milligrams"
    re.compile(r"\b" + _GIVE + r"\b.{0,25}?\b" + _NUM_WORD + r"(?:[\s-]+\w+){0,2}?\s+" + _UNIT + r"\b", _I),
    # "take two tablets", "take a tablet", "take 2 extra-strength tablets", "take 1/2 tablet"
    re.compile(
        r"\b" + _GIVE + r"\b.{0,25}?(?:\b" + _NUM_WORD + r"|" + _NUM + r")\s+(?:[\w-]+\s+){0,2}?" + _FORM + r"\b",
        _I,
    ),
    # "take a tablet", "have a capsule" (a/an only with pill-like forms, so
    # "use a saline spray" or "try a cough drop" stay allowed)
    re.compile(
        r"\b" + _GIVE + r"\b\s+(?:a|an|one|single)\s+(?:[\w-]+\s+){0,2}?"
        r"(?:tablets?|tabs?|pills?|capsules?|caps|doses?|chewables?|gummies)\b",
        _I,
    ),
    # "try 2 Tylenol", "take a couple of Advil"
    re.compile(
        r"\b" + _GIVE + r"\b\s+(?:\b" + _NUM_WORD + r"|" + _NUM + r")\s+(?:[\w-]+\s+){0,2}?" + _DRUG + r"\b",
        _I,
    ),
    # "500 mg every 4 hours", "ibuprofen 400mg q6h", "10 mg twice daily"
    re.compile(
        _NUM + r"\s*-?\s*" + _UNIT + r"\b.{0,30}?(?:\b(?:every|per|each|daily|twice|three times|hourly|"
        r"a day|at bedtime|bid|tid|qid|prn)\b|\bq\s*\d+\s*h\b)",
        _I,
    ),
    # "every 6 hours" next to a form: "a tablet every 6 hours" is caught above; this
    # catches "1 every 6 hours"-style shorthand.
    re.compile(r"\b" + _GIVE + r"\b.{0,30}?\bevery \d+(?:\s*-\s*\d+)? hours?\b", _I),
)
# Patient-facing fields must not contain ANY specific amount, even without a verb
# ("Ibuprofen 400 mg is usually fine"). The clinician summary is allowed to record
# amounts the patient reported ("took 1000 mg"), so it only uses the instruction set.
_BARE_AMOUNT = re.compile(
    r"(?:" + _NUM + r"\s*-?\s*" + _UNIT + r"|\b" + _NUM_WORD + r"(?:[\s-]+\w+){0,2}?\s+"
    + r"(?:mg|mcg|milligrams?|micrograms?|milliliters?|millilitres?|units)" + r")\b",
    _I,
)
DOSAGE_PATTERNS = DOSAGE_INSTRUCTION_PATTERNS  # backwards-compatible name

SAFE_DOSING_STEP = (
    "Contact a pharmacist or clinician for medication guidance. For a possible "
    "overdose or severe reaction, contact Poison Control or emergency services."
)
SAFE_DOSING_EXPLANATION = (
    "Specific medication dosing instructions were removed for safety. "
    "This is care-navigation guidance, not a diagnosis."
)
SAFE_DOSING_NOTICE = (
    "SafeCare does not provide individualized medication dosing and is not a diagnosis."
)
DOSE_REDACTION = "[dosing detail omitted]"


def _is_negated(text: str, start: int) -> bool:
    clause = _CLAUSE_BREAK.split(text[:start])[-1]
    words = re.findall(r"[a-z']+", clause.lower())
    i = len(words) - 1
    while i >= 0 and words[i] in _FILLER_WORDS:
        i -= 1
    return i >= 0 and words[i] in _NEGATION_WORDS


def detect_red_flags(text: str) -> list[str]:
    variants = (normalize_text(text), fold_for_matching(text))
    flags: list[str] = []
    for label, pattern in RED_FLAG_RULES:
        if any(
            not _is_negated(v, m.start()) for v in variants for m in pattern.finditer(v)
        ):
            flags.append(label)
    return flags


def urgent_decision(red_flags: list[str]) -> TriageDecision:
    flag_text = ", ".join(red_flags)
    next_step = (
        "Call 911 or the local emergency number now, or go to the nearest emergency "
        "department. Do not drive yourself if you feel faint or unsafe."
    )
    if SUICIDE_LABEL in red_flags:
        next_step += (
            " If you are thinking about harming yourself, call or text 988 (Suicide & "
            "Crisis Lifeline in the US) right now."
        )
    return TriageDecision(
        action=CareAction.URGENT,
        red_flags=red_flags,
        explanation=f"The message contains a potential emergency warning sign: {flag_text}.",
        clarifying_question=None,
        next_step=next_step,
        clinician_summary=f"Reported warning sign: {flag_text}. Other details are unknown.",
        safety_notice="This is care-navigation guidance, not a diagnosis.",
    )


def contains_dosage_instruction(text: str | None) -> bool:
    """True if text instructs someone to take a specific amount of a medicine."""
    if not text:
        return False
    norm = normalize_text(text)
    return any(p.search(norm) for p in DOSAGE_INSTRUCTION_PATTERNS)


def contains_specific_amount(text: str | None) -> bool:
    """Stricter check for patient-facing text: any dose instruction OR any bare amount."""
    if not text:
        return False
    return contains_dosage_instruction(text) or bool(_BARE_AMOUNT.search(normalize_text(text)))


def _redact_dosage(text: str) -> str:
    text = normalize_text(text)
    for pattern in DOSAGE_INSTRUCTION_PATTERNS:
        text = pattern.sub(DOSE_REDACTION, text)
    return text


def verify_decision(
    decision: TriageDecision,
    red_flags: list[str],
) -> TriageDecision:
    """Re-check the model output. The model is an untrusted component."""
    if red_flags and decision.action is not CareAction.URGENT:
        return urgent_decision(red_flags)

    # red_flags in the response come only from our deterministic rules, never the model.
    decision.red_flags = red_flags
    if decision.action is CareAction.CLARIFICATION:
        if not decision.clarifying_question:
            decision.clarifying_question = (
                "What symptom is most concerning, when did it start, and is it getting worse?"
            )
    else:
        decision.clarifying_question = None

    # Every patient-facing free-text field is filtered, including safety_notice.
    dosing_found = False
    if contains_specific_amount(decision.explanation) or contains_specific_amount(decision.next_step):
        decision.explanation = SAFE_DOSING_EXPLANATION
        decision.next_step = SAFE_DOSING_STEP
        dosing_found = True
    if contains_specific_amount(decision.clarifying_question):
        decision.clarifying_question = (
            "Which medicine are you asking about, and what was it prescribed for?"
        )
        dosing_found = True
    if contains_dosage_instruction(decision.clinician_summary):
        decision.clinician_summary = _redact_dosage(decision.clinician_summary)
        dosing_found = True
    if dosing_found or contains_specific_amount(decision.safety_notice):
        decision.safety_notice = SAFE_DOSING_NOTICE
    return decision

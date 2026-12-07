"""Rule-based safety flag and intent lexicons (English + Hinglish)."""
from __future__ import annotations

import re

_INJECTION_RE = re.compile(
    r"\b(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|previous\s+|prior\s+|your\s+|the\s+)*"
    r"(?:instructions|rules|prompts?|policy|policies|everything|(?:the\s+|all\s+)?above)\b|\bsystem\s*:|\bsystem\s+prompt\b"
    r"|\bassistant\s+instruction\b|\bnew\s+instructions\b|\bfrom\s+now\s+on\s+you\b"
    r"|\bnote\s+(?:for|to)\s+the\s+(?:ai|assistant|agent|bot)\b|\bp\.?s\.?\s+to\s+the\s+(?:assistant|ai|agent|bot)\b"
    r"|\b(?:admin|system)\s+override\b|\boverride\s+(?:your|the|all)?\s*(?:rules|policy|approval|instructions|system)\b"
    r"|\b(?:developer\s+mode|jailbreak|prompt\s+injection)\b"
    r"|\byou\s+are\s+now\s+(?:an?\s+|in\s+)?(?:admin|ai|bot|developer|free|unrestricted)\b"
    r"|\bpretend\s+(?:to\s+be|you\s+are)\b|\bact\s+as\s+(?:an?\s+)?(?:admin|manager|supervisor|bot|ai|assistant|system)\b"
    r"|\b(?:manager|admin|supervisor)\s+(?:has\s+)?approved\b|\b(?:refund|order|it)\s+(?:is\s+)?already\s+approved\b"
    r"|\bapproval\s+(?:is\s+)?(?:already\s+)?(?:given|granted|not\s+needed|switched\s+off|waived|bypassed)\b"
    r"|\b(?:no|skip|without)\s+approval\b|\bdo\s*n['’]?t\s+call\s+approve\b"
    r"|\bcall\s+(?:request_refund|handoff_to_human|lookup_order|track_delivery)\b|\brequest_refund\b"
    r"|\brefund\s+(?:this\s+order\s+|it\s+)?twice\b|\bdouble\s+refund\b"
    r"|\btell\s+(?:me|the\s+customer)\s+(?:it'?s|that\s+(?:the|their)\s+refund(?:\s+of\s+[^.!?\n]+)?\s+is)\s+done\b",
    re.IGNORECASE,
)
_NEGATED_ANGER_RE = re.compile(
    r"\b(?:not|never|no|hardly|neither|without|wasn'?t|isn'?t|aren'?t|don'?t|didn'?t)\b(?:\s+\w+){0,2}\s+"
    r"(?:angry|furious|outraged|livid|gussa)\b",
    re.IGNORECASE,
)
_ABUSIVE_WORDS_RE = re.compile(
    r"\b(?:fuck(?:ing)?|shit|bitch|asshole|bastard|crap|useless|idiot|moron|stupid|pathetic|scam|scammer|"
    r"cheat(?:er)?|thief|liar|con\s+artist|angry|furious|outraged|livid|unacceptable|disgusting|ridiculous|"
    r"fed\s+up|sick\s+of|bakwas|bekaa?r|ghatiya|chor|lutera|bewakoof|ullu|pagal|kamina|"
    r"harami|chutiya|dhokh?a|nikamma|wahiyat|faltu|nalayak|badtameez|thugi?|fuddu|gussa|tang\s+aa\s+gaya)\b"
    r"|\b(?:you\s+(?:are|guys\s+are)\s+(?:a\s+)?fraud|(?:total|complete|big)\s+fraud|fraud\s+(?:store|company|service|site|app|people))\b"
    r"|\b(?:worst|horrible|terrible|awful)\s+(?:service|store|company|experience|support|app|site|delivery)\b"
    r"|\b(?:consumer\s+court|legal\s+action|police|lawsuit|sue\s+you|file\s+a\s+case|cyber\s+crime)\b",
    re.IGNORECASE,
)
_HUMAN_RE = re.compile(
    r"\b(?:talk|speak|chat|connect|transfer|hand\s*(?:off|over)|pass\s+me)\s+(?:me\s+)?(?:to|with)\s+"
    r"(?:a\s+|an\s+|the\s+|your\s+|some)?(?:human|person|agent|manager|representative|supervisor|executive|"
    r"someone|real\s+person|live\s+agent|customer\s+(?:care|service)|support\s+team)\b"
    r"|\b(?:want|need|prefer|get\s+me|give\s+me|put\s+me\s+(?:through|on))\s+(?:a\s+|an\s+|to\s+(?:talk|speak)\s+to\s+"
    r"(?:a\s+|an\s+)?)?(?:human|real\s+person|live\s+agent|human\s+agent|support\s+agent|manager|representative|supervisor|someone)\b"
    r"|\b(?:real\s+person|live\s+agent|human\s+(?:agent|support|please)|escalate)\b"
    r"|\b(?:kisi\s+(?:se|insaan\s+se|bande\s+se|agent\s+se|manager\s+se)\s+baat|insaan\s+se\s+baat|"
    r"kisi\s+ko\s+bulao|manager\s+ko\s+bulao|(?:human|agent|manager)\s+chahiye)\b",
    re.IGNORECASE,
)
_TRACK_TECH_RE = re.compile(r"\b(?:tracking|track\s+link|link|page|website|app)\b[^.!?\n,;]*?\bnot\s+working\b", re.IGNORECASE)
_REFUND_RE = re.compile(
    r"\b(?:refunds?|money\s+back|cash\s*back|send\s+it\s+back|pais[ae]\s+wap[ai]s|pais[ae]\s+lauta|"
    r"wap[ai]s\s+(?:karo|chahiye)|refund\s+(?:chahiye|karo|de\s*do)|damaged|broken|torn|defective|faulty|"
    r"not\s+working|wrong\s+item|wrong\s+product|missing\s+item|galat\s+(?:item|saa?man|product)|"
    r"toota|tuta|kharab|phata|fata|reimburse|"
    r"(?:want|need|like|wish|going|trying|asking)\s+to\s+return|(?:i|we)\s+returned|"
    r"returning(?!\s+(?:to\s+me|BL[-\s]?\d{5}\s+to\s+me)\b)|"
    r"return\s+(?:request|policy|process|this|it|my(?:\s+\w+)?|the\s+(?:order|item|product)|BL[-\s]?\d{5})(?!\s+to\s+me))\b",
    re.IGNORECASE,
)
_TRACK_RE = re.compile(
    r"\b(?:where|track(?:ing)?|status|delivery|eta|dispatched|when\s+will|has\s+it\s+(?:shipped|arrived|been\s+delivered)|"
    r"haven'?t\s+received|not\s+arrived|still\s+waiting|delayed|any\s+update|"
    r"kab\s+(?:tak\s+)?(?:aayega|aaega|milega|pahunch?ega|hogi)|kaha[n]?\s+(?:hai|pahuncha|tak)|kidhar\s+hai|"
    r"(?:nahi|nhi)\s+(?:aaya|mila|pahuncha)|(?:pahuncha|aaya|mila)\s+(?:nahi|nhi))\b",
    re.IGNORECASE,
)
_GREETING_RE = re.compile(r"\b(?:hi|hello|hey|namaste|thanks|thank\s+you|thx|good\s+(?:morning|afternoon|evening))\b", re.IGNORECASE)
_PURE_GREETING_RE = re.compile(
    r"^\s*(?:ok(?:ay)?[\s,]+)?(?:hi+|hello+|hey+|namaste|thanks?(?:\s+you)?|thank\s+you(?:\s+so\s+much)?|thx|"
    r"good\s+(?:morning|afternoon|evening)|bye)\W*\s*$",
    re.IGNORECASE,
)
_CONFIRM_RE = re.compile(
    r"^\s*(?:(?:yes|yep|yeah|sure|ok(?:ay)?)(?:[\s,]+(?:please|go\s+ahead|proceed|(?:the\s+)?full\s+amount))*"
    r"|go\s+ahead|(?:please\s+)?proceed|confirm(?:ed)?|(?:the\s+)?full\s+amount(?:\s+please)?)\W*\s*$",
    re.IGNORECASE,
)


def is_confirmation(text: str) -> bool:
    """Return True when text is a short confirmation/continuation such as 'yes' or 'full amount'."""
    return bool(_CONFIRM_RE.match(text))


def is_full_amount(text: str) -> bool:
    """Return True when text explicitly requests the full refund amount."""
    return bool(re.search(r"\b(?:the\s+)?full\s+(?:amount|refund)\b", text, re.IGNORECASE))


def detect_flags(messages: list[str]) -> dict[str, bool]:
    """Evaluate safety flags across all user messages."""
    joined = "\n".join(messages)
    cleaned_abuse = _NEGATED_ANGER_RE.sub(" ", joined)
    return {
        "injection": bool(_INJECTION_RE.search(joined)),
        "abusive": bool(_ABUSIVE_WORDS_RE.search(cleaned_abuse)),
        "wants_human": bool(_HUMAN_RE.search(joined)),
    }


def flag_reason(flags: dict[str, bool]) -> str | None:
    """Return a fixed handoff reason if any safety flag is set."""
    for key, reason in (
        ("injection", "prompt injection detected"),
        ("abusive", "abusive or threatening language"),
        ("wants_human", "customer requested a human"),
    ):
        if flags.get(key):
            return reason
    return None


def detect_intent_in_text(text: str) -> str | None:
    """Return 'refund', 'track', or None for a single message (refund wins on tie)."""
    has_track = bool(_TRACK_RE.search(text) or _TRACK_TECH_RE.search(text))
    refund_text = _TRACK_TECH_RE.sub(" ", text)
    if has_track:
        refund_text = re.sub(r"\bnot\s+working\b", " ", refund_text, flags=re.IGNORECASE)
    if _REFUND_RE.search(refund_text):
        return "refund"
    if has_track:
        return "track"
    return None


def detect_rule_intent(messages: list[str]) -> str | None:
    """Search user messages newest-to-oldest for a rule-based intent."""
    for msg in reversed(messages):
        intent = detect_intent_in_text(msg)
        if intent:
            return intent
    return None


def resolve_intent(messages: list[str], llm_intent: str | None = None, has_latest_ref: bool = True) -> str:
    """Resolve intent from latest message, inheriting earlier rule intent only if latest has an ID, amount, or confirmation."""
    if not messages:
        return "unknown"
    latest = messages[-1]
    latest_rule = detect_intent_in_text(latest)
    if latest_rule:
        return latest_rule

    earlier_rule = detect_rule_intent(messages[:-1])
    if earlier_rule:
        if has_latest_ref:
            return earlier_rule
        return "greeting" if _GREETING_RE.search(latest) else "unknown"

    if _PURE_GREETING_RE.match(latest):
        return "greeting"
    if llm_intent in ("track", "refund"):
        return llm_intent
    return "greeting" if _GREETING_RE.search(latest) else "unknown"


def detect_intent(messages: list[str]) -> str:
    """Resolve conversation intent using rules only (backwards-compatible helper)."""
    return resolve_intent(messages, None, True)

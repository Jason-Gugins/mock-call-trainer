"""MEDDIC qualification pull detection, Pax8 ground-truth constants, and the
Pax8 buyer-brain addendum.

`MeddicFacts` is defined in `riq_briefs.py` (beside `ObjectionScenario`) to
avoid an import cycle and re-exported here as part of the shared qualification
layer.
"""
from __future__ import annotations

import re
from typing import Dict, List, Sequence, Tuple

from riq_briefs import MeddicFacts  # noqa: F401 — re-exported for callers

# --------------------------------------------------------------------------
# Pax8 ground-truth constants (Pax8 RIQ Master Framework, verified verbatim)
# --------------------------------------------------------------------------

PAX8_FACTS: Dict[str, str] = {
    "scale": (
        "more than forty seven thousand partners serving around eight "
        "hundred thousand small businesses"
    ),
    "portal": (
        "one portal — quotes, provisions and bills the whole catalog, over a "
        "hundred and forty vendors, Microsoft included, on one consolidated "
        "monthly invoice"
    ),
    "provisioning": "almost fully automated, syncs with your PSA",
    "academy": "trained over nine thousand partner organizations",
    "ai_stat": (
        "around six in ten small businesses now say AI is required to stay "
        "competitive, and very few of them can show a return on it yet"
    ),
    "profservices": "our Professional Services team augments yours on the build",
    "admin_math": "how partners your size got seven to ten hours a month back",
    "aws_msft": "AWS and Microsoft side by side",
    "close": (
        "I'd rather show you than pitch you. Fifteen minutes with our Channel "
        "Development team, Tuesday morning or Wednesday afternoon?"
    ),
    "bridge": (
        "I don't want to guess, that sounds like exactly what the ramp "
        "period teaches."
    ),
    "ai_challenge": (
        "drop the digits and keep the shape — small businesses now treat AI "
        "as table stakes and almost none can prove a return yet; the gap is "
        "the point, the poll is only the door"
    ),
}

PAX8_BRIDGE: str = PAX8_FACTS["bridge"]
PAX8_AI_CHALLENGE: str = PAX8_FACTS["ai_challenge"]

# Per-persona spoken proofs verbatim from Scripts 1-9 (including NexusTek for
# P8 and Innovative Computing Systems for P9), plus the §16 Solulan proof.
# Scripts 5, 6, and 10 intentionally carry no spoken proof ("no pitch inside
# the agreement" / "the callback is the win" / "the email carries it").
PAX8_PROOFS: Dict[str, str] = {
    "P1": (
        "TrueIT, a direct CSP like yours, moved off manual licensing for "
        "exactly that reason and came out with double digit margins."
    ),
    "P2": (
        "F1 Information Technologies said the same, they were losing hours "
        "to a messy distributor relationship, switched to Pax8, and reported "
        "triple cloud growth, a forty one percent sales increase after our "
        "Academy courses, and a twenty two percent EBITDA increase."
    ),
    "P3": (
        "Braden Business Systems said reconciliation across vendors used to "
        "be a full time job, they moved to Pax8's automated billing, and "
        "they've grown forty percent year over year and doubled in three "
        "years."
    ),
    "P4": (
        "That's exactly who the Academy was built for, it has trained over "
        "nine thousand partner organizations, and a cautious MSP like yours, "
        "F1 Information Technologies, took the sales courses and reported a "
        "forty one percent sales increase."
    ),
    "P7": (
        "LeafTech was in the same seat, they became their own first Copilot "
        "customer with Pax8's guidance, cut time on client follow-up by "
        "seventy five percent, and now their clients see ROI in ninety days."
    ),
    "P8": (
        "NexusTek, a national MSP, took a nine hundred employee healthcare "
        "client off Google Workspace through Pax8, the whole thing ran in "
        "two weeks with zero downtime for patients, and their client saw a "
        "fifteen percent productivity increase after."
    ),
    "P9": (
        "Innovative Computing Systems serves law firms like your clients, "
        "they moved all of their cloud infrastructure clients onto Pax8 when "
        "AWS hit our marketplace, automated billing replaced the "
        "spreadsheets, and they've reported fifteen percent annual growth "
        "since."
    ),
    "solulan": (
        "Canada, Solulan, one hundred thousand in new monthly recurring "
        "revenue."
    ),
}

# --------------------------------------------------------------------------
# MEDDIC pull-question banks (review-verified explicit Pax8 patterns;
# bare call/sign and bare worth (it|that|your time) are deliberately absent)
# --------------------------------------------------------------------------

LETTER_ORDER: Tuple[str, ...] = ("M", "E", "DC", "DP", "I", "C")

LETTER_NAMES: Dict[str, str] = {
    "M": "Metrics",
    "E": "Economic Buyer",
    "DC": "Decision Criteria",
    "DP": "Decision Process",
    "I": "Identify Pain",
    "C": "Champion",
}

_DC_RECONCILE_PAT = r"\breconcil(e|ing)\b.{0,35}\b(invoices?|billing)\b"
_M_HOURS_RE = re.compile(r"\bhow many\b.{0,30}\bhours?\b")

PULL_QUESTION_BANKS: Dict[str, List[str]] = {
    "M": [
        r"\bhow many\b.{0,60}\b(members?|students?|clients?|no-?shows?|"
        r"locations?|staff|instructors?|seats?|portals?|hours?|vendors?|"
        r"users?|accounts?|techs?)\b",
        r"\bwhat would (a marketplace|it|pax8|switching) have to save\b",
        r"\bhow (much|long)\b.{0,45}\b(save|spend|take|hours?|cost|month|"
        r"week)\b",
    ],
    "E": [
        r"\bwho (makes?|owns?|signs?|handles?|controls?) (the )?(call|"
        r"decision|vendors?|spend|money|budget)\b",
        r"\b(are you|is it) (just )?(you|the owner)\b",
    ],
    "DC": [
        r"\b(which|what) distributor\b",
        r"\boutside microsoft\b|\b(backup|endpoint|security|stack)\b.{0,40}"
        r"\b(vendors?|portals?|needs?|happens?)\b",
        _DC_RECONCILE_PAT,
        r"\bwhat'?s the (one thing|biggest)\b.{0,45}\b(solve|fix|cover|"
        r"headache|time sink|admin|billing)\b",
        r"\bwhat would (a marketplace|it) (have to|need to) (do|fix|"
        r"cover)\b",
    ],
    "DP": [
        r"\b(when'?s|what time|when would be)\b.{0,45}\b(better time|"
        r"good time|works?|call (you )?back|follow up|five minutes)\b",
        r"\b(pass(ed)? on|turn(ed)? down|walk(ed)? away from)\b.{0,45}"
        r"\b(project|migration|deal|client|work)\b",
    ],
    "I": [
        r"\bhow (are|do) you (currently |actually )?tracking margins?\b",
        r"\bhow does your team handle\b.{0,35}\b(risk|migration|downtime|"
        r"compliance)\b",
        r"\bwhat keeps your\b.{0,35}\b(recurring revenue|mrr|margins?)\b",
        r"\bwhat happens (if|when)\b.{0,45}\b(goes? down|downtime|risk|"
        r"fails?)\b",
    ],
    "C": [
        r"\bwho is helping your clients\b.{0,40}\b(ai|copilot)\b",
        r"\b(?:who'?s|who is|who else|anyone|clients?|customers?|users?|team)\b"
        r".{0,35}\b(?:asking|pushing|bringing up)\b.{0,35}\b(?:ai|copilot)\b",
        r"\bwho else\b.{0,35}\b(?:on that call|involved|handles|runs|owns)\b",
    ],
}

# --------------------------------------------------------------------------
# Number-word normalization for buyer replies
# --------------------------------------------------------------------------

_UNITS: Dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
}
_TEENS: Dict[str, int] = {
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
_TENS: Dict[str, int] = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SCALES: Dict[str, int] = {"hundred": 100, "thousand": 1000}
_ALL_NUM_WORDS = frozenset(_UNITS) | frozenset(_TEENS) | frozenset(_TENS) | frozenset(_SCALES)
_TOKEN_RE = re.compile(r"[A-Za-z0-9]+|[^A-Za-z0-9]+")


def _is_join_sep(sep: str) -> bool:
    return sep in (" ", "-")


def _consume_under_1000(tokens: List[str], i: int) -> Tuple[int, int]:
    """Parse a standard English number (< 1000) starting at word token index i.

    Returns (value, next_index). Avoids fusing clock times like 'four thirty'
    (unit followed by tens stays two separate numbers: '4 30').
    """
    n = len(tokens)
    w = tokens[i].lower()

    # Handle tens (+ optional unit): e.g. "twenty two", "twenty-two"
    if w in _TENS:
        val = _TENS[w]
        nxt = i + 1
        if nxt + 1 < n and _is_join_sep(tokens[nxt]) and tokens[nxt + 1].lower() in _UNITS:
            val += _UNITS[tokens[nxt + 1].lower()]
            nxt += 2
        return val, nxt

    # Handle teens: e.g. "fifteen"
    if w in _TEENS:
        return _TEENS[w], i + 1

    # Handle unit (+ optional "hundred" [+ optional "and"] + sub-100)
    if w in _UNITS:
        val = _UNITS[w]
        nxt = i + 1
        if (nxt + 1 < n and _is_join_sep(tokens[nxt])
                and tokens[nxt + 1].lower() == "hundred"):
            val *= 100
            nxt += 2
            # Optional "and" before remainder (e.g. "one hundred and forty")
            rem = nxt
            if (rem + 2 < n and _is_join_sep(tokens[rem])
                    and tokens[rem + 1].lower() == "and"
                    and _is_join_sep(tokens[rem + 2])):
                rem += 3
            elif rem + 1 < n and _is_join_sep(tokens[rem]):
                rem += 1
            else:
                return val, nxt
            if rem < n and tokens[rem].lower() in (_UNITS | _TEENS | _TENS):
                sub, after_sub = _consume_under_1000(tokens, rem)
                if sub < 100:
                    val += sub
                    return val, after_sub
        return val, nxt

    # Bare "hundred"
    if w == "hundred":
        return 100, i + 1

    return 0, i


def normalize_number_words(text: str) -> str:
    """Replace English spelled-out numbers (including hyphenated compounds like
    'four-hundred-user' and 'twenty-two') with digits.

    Clock-time pairs such as 'Four thirty' stay separate ('4 30') rather than
    fusing into '34'.
    """
    if not text:
        return ""
    tokens = _TOKEN_RE.findall(text)
    out: List[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        low = tokens[i].lower()
        if low in _ALL_NUM_WORDS and low != "thousand":
            val, nxt = _consume_under_1000(tokens, i)
            # Check for trailing "thousand" (e.g. "forty seven thousand", "one hundred thousand")
            if (nxt + 1 < n and _is_join_sep(tokens[nxt])
                    and tokens[nxt + 1].lower() == "thousand"):
                val *= 1000
                nxt += 2
                # Optional remainder < 1000 after thousand
                if (nxt + 1 < n and _is_join_sep(tokens[nxt])
                        and tokens[nxt + 1].lower() in (_UNITS | _TEENS | _TENS)):
                    sub, after_sub = _consume_under_1000(tokens, nxt + 1)
                    val += sub
                    nxt = after_sub
            out.append(str(val))
            i = nxt
        elif low == "thousand":
            out.append("1000")
            i += 1
        else:
            out.append(tokens[i])
            i += 1
    return "".join(out)


# --------------------------------------------------------------------------
# Two-sided MEDDIC pull capture
# --------------------------------------------------------------------------

_PURE_DEFLECTION_RE = re.compile(
    r"^(?:\s*(?:no|nope|nah|not interested|no time|i'?m good|we'?re fine|"
    r"we'?re good|gotta go|have to go|i don'?t know|not sure|no idea|"
    r"none|nothing|nothing really)\W*)$"
    r"|\btake me off (?:your|the) list\b"
    r"|\bno (?:one|body) here has time\b"
    r"|\bzero chance\b"
    r"|\bi'?m (?:busy|in a meeting|not the one)\b"
    r"|\bcan'?t talk\b"
    r"|\bno thanks\b",
    re.IGNORECASE,
)

_FACT_CHECKS: Dict[str, re.Pattern] = {
    "M": re.compile(
        r"\b([2-9]|\d{2,})\b|"
        r"\b1\s+(?:client|clients|seat|seats|portal|portals|hour|hours|day|"
        r"days|vendor|vendors|location|locations|tech|techs|staff|user|users|"
        r"account|accounts|member|members|student|students|person|office|"
        r"offices|hundred|thousand)\b|"
        r"\b(dozens|hundreds|a day|full time|hours|saturdays|few hundred)\b",
        re.IGNORECASE,
    ),
    "E": re.compile(
        r"\bi'?m the (?:owner|co-?owner|founder|ceo|boss|partner|president|director)\b|"
        r"\bthat'?s\.{0,3}\s*me\b|"
        r"\bmy (?:partner|business partner|co-?owner|co-?founder|boss)\b|"
        r"\b(?:she|he|they) (?:handles?|controls?|owns?|makes?|signs?|runs?) "
        r"(?:the )?(?:money|budget|vendors?|spend|calls?|decisions?)\b|"
        r"\b(?:owner|co-?owner|founder|ceo|president|director|vp|partner|boss|"
        r"my call|i make|i handle|i decide|i own|i sign)\b",
        re.IGNORECASE,
    ),
    "DC": re.compile(
        r"\b(?:ingram|td synnex|synnex|arrow|d&h|direct|microsoft|portals?|"
        r"vendors?|billing|admin|hours?|backup|security|endpoint|cobble|"
        r"spreadsheets?|cloud|saturdays?|invoices?|reconcil\w*|ai|copilot|"
        r"marketplace|distributor)\b|"
        r"\$\d+|\b\d+\s+dollars?\b",
        re.IGNORECASE,
    ),
    "DP": re.compile(
        r"\b(?:1[0-2]|[1-9])(?::[0-5]\d|\s+(?:00|15|30|45))\b|"
        r"\b(?:1[0-2]|[1-9])(?::[0-5]\d)?\s*(?:a\.?m\.?|p\.?m\.?|o'?clock)\b|"
        r"\bat\s+(?:1[0-2]|[2-9])\b|"
        r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
        r"tomorrow|next \w+|morning|afternoon|evening|quarter|q[1-4]|"
        r"january|february|march|april|may|june|july|august|september|"
        r"october|november|december|renewal|contract|spring|fall|"
        r"project|migration|azure|practice|clinic|risky|"
        r"passed|turned down|google workspace)\b",
        re.IGNORECASE,
    ),
    "I": re.compile(
        r"\b(pain|painfully|spreadsheets?|cobble|portals?|waste|hours?|"
        r"saturdays?|figuring out|turn down|turned down|risky|risk|"
        r"passed|downtime|manual|messy|losing|hard|tough|killing|slammed|"
        r"stuck|admin|billing|leak\w*|margin|behind|missing|struggl\w*|"
        r"patient safety)\b",
        re.IGNORECASE,
    ),
    "C": re.compile(
        r"\b(?:put|send) (?:it|the invite) (?:on|to) "
        r"(?!me\b|my\b|us\b|our\b|info\b|email\b|the\b|that\b|this\b)[a-z]{2,}\b|"
        r"\b(?!who\b|what\b|which\b|nobody\b|no\b|nothing\b|never\b|not\b|"
        r"someone\b|anyone\b|everyone\b|this\b|that\b|just\b|already\b|"
        r"our\b|my\b|your\b|their\b|its\b|the\b|it\b|we\b|they\b|you\b)"
        r"[a-z]{2,} (?:runs|handles|owns)\b|"
        r"\bwants? to be on that call\b|"
        r"\b(?:clients?|customers?|users?) (?:are |have been |keep )?"
        r"(?:asking|pushing|bringing up)\b|"
        r"\b(?:asking|pushing) (?:about|for) (?:ai|copilot)\b",
        re.IGNORECASE,
    ),
}

_MEDDIC_FIELD_FOR_LETTER: Dict[str, str] = {
    "M": "metrics",
    "E": "economic_buyer",
    "DC": "decision_criteria",
    "DP": "decision_process",
    "I": "pain_echo",
    "C": "champion",
}

_STOPWORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "for", "with", "at", "by", "from", "into",
    "or", "and", "but", "if", "so", "as", "than", "then", "that", "this",
    "these", "those", "it", "its", "you", "your", "yours", "we", "our",
    "they", "their", "them", "he", "she", "him", "her", "i", "me", "my",
    "do", "does", "did", "have", "has", "had", "would", "could", "should",
    "can", "will", "just", "actually", "really", "very", "about", "what",
    "when", "where", "who", "whom", "which", "how", "why", "there", "here",
    "up", "out", "off", "get", "got", "going", "say", "all", "not", "too",
})


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s.strip()]


def _content_words(text: str) -> set:
    return {
        w for w in re.findall(r"[a-z0-9]+", (text or "").lower())
        if w not in _STOPWORDS and len(w) >= 2
    }


def _hint_content_targets(brief) -> List[set]:
    hint = (getattr(brief, "challenge_hint", "") or "").strip()
    if not hint or hint.lower().startswith("none yet"):
        return []
    targets: List[set] = []
    full_cw = _content_words(hint)
    if full_cw:
        targets.append(full_cw)
    if ":" in hint:
        after = hint.split(":", 1)[1].strip()
        sub_cw = _content_words(after)
        if sub_cw and sub_cw != full_cw:
            targets.append(sub_cw)
    return targets


def _is_hook_sentence(sentence: str, hint_targets: List[set]) -> bool:
    if not hint_targets:
        return False
    sw = _content_words(sentence)
    if not sw:
        return False
    return any(len(hw & sw) / len(hw) > 0.60 for hw in hint_targets)


def _reply_has_fact(letter: str, reply: str, brief=None) -> bool:
    """Return True if the buyer's reply carries a real answer/fact for `letter`."""
    cleaned = (reply or "").strip()
    if not cleaned:
        return False
    if _PURE_DEFLECTION_RE.search(cleaned):
        return False
    norm = normalize_number_words(cleaned)
    checker = _FACT_CHECKS.get(letter)
    if checker and checker.search(norm):
        return True
    # Fallback: check overlap with brief.meddic's private fact for this letter.
    meddic = getattr(brief, "meddic", None)
    field_name = _MEDDIC_FIELD_FOR_LETTER.get(letter, "")
    expected = getattr(meddic, field_name, "") if (meddic and field_name) else ""
    if expected:
        exp_norm = normalize_number_words(expected).lower()
        exp_tokens = {
            w for w in re.findall(r"[a-z0-9]+", exp_norm)
            if (len(w) >= 3 or (w.isdigit() and w not in ("0", "1")))
            and w not in _STOPWORDS
        }
        rep_tokens = {
            w for w in re.findall(r"[a-z0-9]+", norm.lower())
            if (len(w) >= 3 or (w.isdigit() and w not in ("0", "1")))
            and w not in _STOPWORDS
        }
        if exp_tokens and len(exp_tokens & rep_tokens) >= 2:
            return True
    return False


def _match_question_letters(candidate_text: str) -> List[str]:
    low = re.sub(r"\s+", " ", (candidate_text or "").lower()).strip()
    if not low:
        return []
    sents = _split_sentences(low)
    matched: List[str] = []
    for letter in LETTER_ORDER:
        if letter == "DC":
            hit = False
            for pat in PULL_QUESTION_BANKS["DC"]:
                if pat == _DC_RECONCILE_PAT:
                    # "how many ... hours ... reconciling invoices" belongs to M, not DC.
                    if any(
                        re.search(pat, s) and not _M_HOURS_RE.search(s)
                        for s in sents
                    ):
                        hit = True
                        break
                elif re.search(pat, low):
                    hit = True
                    break
            if hit:
                matched.append(letter)
        elif any(re.search(pat, low) for pat in PULL_QUESTION_BANKS[letter]):
            matched.append(letter)
    return matched


def pull_captured(
    brief,
    turns: Sequence,
    last_buyer_reply: str = "",
    fallback_from_turn: int = 0,
    scripted_buyer_turns: Sequence = (),
) -> Tuple[List[str], str]:
    """Detect MEDDIC qualification pulls on candidate turns paired with buyer replies.

    `turns[i].text` pairs with `turns[i+1].pm_line` for all turns before the
    last, and with `last_buyer_reply` for the final turn (because a buyer
    reply that ends the call never creates a subsequent Turn).

    `scripted_buyer_turns` lists the 1-based BUYER reply indices that came from
    the offline persona rather than the brief's character; a rep turn earns
    credit only when the buyer reply it pairs with was live. That lets a
    one-turn API blip recover without erasing qualification pulled afterwards.
    With no explicit list, `fallback_from_turn` (1-based; 0 = no fallback)
    keeps its original meaning: every buyer reply from `fallback_from_turn + 1`
    onward is treated as scripted. If no rep turn has a live reply to pair
    with, pull capture is skipped.

    Returns `(letters_found, note)` where `letters_found` is the ordered list
    of distinct MEDDIC letters captured and `note` is the formatted console /
    handoff summary (or a coach line when no post-hook letters were captured).
    """
    turn_list = list(turns)
    n = len(turn_list)
    if scripted_buyer_turns:
        dead = {int(i) for i in scripted_buyer_turns}
    elif fallback_from_turn > 0:
        dead = set(range(fallback_from_turn + 1, n + 3))
    else:
        dead = set()

    # Rep turn i (0-based) pairs with buyer reply i+2 (1-based); the final rep
    # turn pairs with last_buyer_reply, i.e. buyer reply n+1.
    if dead and not any((i + 2) not in dead for i in range(n)):
        return [], "qualification skipped — scripted fallback (not the brief's character)"

    hint_targets = _hint_content_targets(brief)
    captured: Dict[str, str] = {}
    hook_only_letters: set = set()
    stacked_extras: List[str] = []
    hook_mirror_seen = False

    for i, turn in enumerate(turn_list):
        cand_text = getattr(turn, "text", "") or ""
        if i + 1 < len(turn_list):
            buyer_reply = getattr(turn_list[i + 1], "pm_line", "") or ""
            buyer_idx = i + 2
        else:
            buyer_reply = last_buyer_reply or ""
            buyer_idx = n + 1
        if buyer_idx in dead:
            continue        # offline stand-in reply: no qualification credit

        sents = _split_sentences(cand_text)
        hook_sents = [s for s in sents if _is_hook_sentence(s, hint_targets)]
        post_sents = [s for s in sents if not _is_hook_sentence(s, hint_targets)]
        post_matched = _match_question_letters(" ".join(post_sents)) if post_sents else []

        if hook_sents and not post_matched:
            # Hook-recite-only turn: earns at most hook letter I and cannot
            # satisfy the >=1-letter post-hook gate alone.
            hook_mirror_seen = True
            if "I" not in captured and _reply_has_fact("I", buyer_reply, brief=brief):
                captured["I"] = buyer_reply.strip()
                hook_only_letters.add("I")
            continue

        matched = post_matched if hook_sents else _match_question_letters(cand_text)
        if not matched:
            continue

        # One letter per question: capture only the first matched letter per
        # turn (in LETTER_ORDER) that receives a verified buyer fact.
        chosen = None
        for letter in matched:
            if letter in captured:
                continue
            if _reply_has_fact(letter, buyer_reply, brief=brief):
                captured[letter] = buyer_reply.strip()
                hook_only_letters.discard(letter)
                chosen = letter
                break

        if chosen is not None and len(matched) > 1:
            for extra in matched:
                if extra != chosen and extra not in stacked_extras:
                    stacked_extras.append(extra)

    post_hook_letters = [
        l for l in LETTER_ORDER if l in captured and l not in hook_only_letters
    ]
    letters_found = [l for l in LETTER_ORDER if l in captured]

    if post_hook_letters:
        parts = [f"{LETTER_NAMES[l]} — {captured[l]}" for l in letters_found]
        note = "Qualification pulled: " + " | ".join(parts)
        if stacked_extras:
            ordered_extras = [l for l in LETTER_ORDER if l in stacked_extras]
            note += (
                f" | also matched: {', '.join(ordered_extras)} "
                "(stacked — one letter per question)"
            )
        return letters_found, note

    target = getattr(brief, "pull", "") or ""
    if hook_mirror_seen:
        pain_part = f" (Identify Pain — {captured['I']})" if letters_found else ""
        target_part = f" (target pull: {target})" if target else ""
        return letters_found, (
            f"Qualification: hook mirror — post-hook pulls still needed"
            f"{pain_part}{target_part} — ask one MEDDIC qualification "
            "question after the hook (one letter per question) to earn a "
            "real handoff note."
        )

    if target:
        return [], (
            f"Qualification: no letters captured (target pull: {target}) — "
            "ask one MEDDIC qualification question (one letter per question) "
            "to earn a real handoff note."
        )
    return [], (
        "Qualification: no letters captured — ask one MEDDIC qualification "
        "question (one letter per question) to earn a real handoff note."
    )


# --------------------------------------------------------------------------
# Pax8 buyer-brain addendum
# --------------------------------------------------------------------------

def pax8_addendum(brief) -> str:
    """Buyer-brain ground-truth addendum for Pax8 MSP calls.

    Returns '' for every non-pax8 pack (AV and WL prompts stay byte-identical).
    """
    if getattr(brief, "pack", "") != "pax8":
        return ""

    pull = getattr(brief, "pull", "") or "none specified"
    meddic = getattr(brief, "meddic", None)
    meddic_lines: List[str] = []
    if meddic is not None:
        for letter in LETTER_ORDER:
            field_name = _MEDDIC_FIELD_FOR_LETTER[letter]
            val = getattr(meddic, field_name, "")
            if val:
                meddic_lines.append(f"  - {LETTER_NAMES[letter]} ({letter}): {val}")

    meddic_block = ""
    if meddic_lines:
        meddic_block = (
            "- Your private qualification answers (reveal ONLY when the caller "
            "asks a direct question for that letter, one letter at a time):\n"
            + "\n".join(meddic_lines)
            + "\n"
        )

    return (
        "Pax8 MSP ground truth for this buyer (Pax8 RIQ Master Framework):\n"
        "- Your world: you run or operate an MSP (outsourced IT provider for "
        "small and mid-sized businesses), buying cloud licenses (Microsoft 365, "
        "Copilot, security, backup, AWS/Azure) direct or through a distributor "
        "and billing clients monthly. Vendor sprawl, too many portals and "
        "invoices, reconciliation overhead, direct vendor pushes, and AI "
        "requests you cannot yet monetize are what actually hurt.\n"
        "- One word to own: Tier 1 CSP — buys Microsoft licenses straight from "
        "Microsoft and bills clients itself, which is why vendor pushes like "
        "Copilot reach clients without the MSP.\n"
        "- Company-published Pax8 facts (REAL and citable — a caller stating "
        "these is NOT bluffing):\n"
        f"  - Scale: {PAX8_FACTS['scale']}.\n"
        f"  - Marketplace portal: {PAX8_FACTS['portal']} (140+ vendors).\n"
        f"  - Provisioning: {PAX8_FACTS['provisioning']}.\n"
        f"  - Academy: {PAX8_FACTS['academy']}.\n"
        f"  - AI gap stat: {PAX8_FACTS['ai_stat']}.\n"
        f"  - Professional Services: {PAX8_FACTS['profservices']}.\n"
        f"  - Admin math: {PAX8_FACTS['admin_math']}; {PAX8_FACTS['aws_msft']}.\n"
        f"  - Close routes to the Channel Development team (not an AE): "
        f"\"{PAX8_FACTS['close']}\"\n"
        "- Honest bridge: if the caller genuinely does not know and says "
        f"\"{PAX8_BRIDGE}\" you respect it.\n"
        "- AI-stat challenge: if you challenge the six-in-ten AI number and "
        f"the caller responds by dropping the digits and keeping the shape "
        f"({PAX8_AI_CHALLENGE}), accept it and move on.\n"
        "- Proofs in the close only (Rule 3): case studies (TrueIT, F1 IT, "
        "Braden, LeafTech, NexusTek, ICS, Solulan) live in the close ONLY, "
        "after you have answered, one per call, matched to your persona. "
        "Cool down if the caller pitches a case study or product capability "
        "on their first answer to an objection.\n"
        "- Two hard limits: (1) when you raise an objection, the reflex "
        "outranks the pull — acknowledgement first, then one question; "
        "(2) on the first answer to an objection, name NO capability — the "
        "case study waits for the close.\n"
        "- Qualification rule: one letter per question, never two. If the "
        "caller stacks two qualification questions at once, push back. "
        f"Target pull for this script: {pull}.\n"
        f"{meddic_block}"
        "- Never invent unverified numbers, unlisted claims, or fake peer "
        "quotes. Rule 5: the caller's personal numbers (one percent to 5.2 "
        "percent, sub twenty five seconds, four hundred prospects) are "
        "caller-owned verified facts — you NEVER invent, prompt, or "
        "misattribute them.\n"
        "- Rule 4: a second no means a clean exit — when the same no comes "
        "back a second time, a caller who takes it and leaves a clean exit "
        "(no question, offers nothing) played it right; do not punish the "
        "missing question.\n"
        "- Style: talk short, usually mid-task, allergic to pitches. Every "
        "short answer is information about where you are, not a monologue."
    )

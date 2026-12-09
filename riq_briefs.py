"""RIQ persona briefs, distilled from the interview playbooks.

Sources (user-provided PDFs):
  - RIQ ("RISK") Cold Calling Framework          -> the call shape + philosophy
  - The Signal-Based Selling Playbook            -> trigger taxonomy / plays
  - AudienceView Mock Cold Call Playbook (Oct 2026) -> personas A-F, V1 + V2,
    objection grid, listening discipline, technicality trap
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ObjectionScenario:
    """One drill-pack conversation: where in the call it lives, the owner's
    objection, and the case-study line that arms the caller's answer."""
    id: str                # "W1-S1" style (brief id + script number)
    position: str          # short key: full_call | after_opener | after_hook |
                           # after_pain | after_price | mid_call | any_point | gate
    setup: str             # the pack's "RIQ setup." line, verbatim
    objection: str         # the underlined owner line, verbatim
    evidence: str = ""     # Arsenal spoken line (business + one number), or ""
    source: str = ""       # e.g. "Owner pack Script 4"


@dataclass
class MeddicFacts:
    """Buyer's private MEDDIC qualification answers, revealed when pulled."""
    metrics: str = ""
    economic_buyer: str = ""
    decision_criteria: str = ""
    decision_process: str = ""
    champion: str = ""
    pain_echo: str = ""


@dataclass
class RiqBrief:
    id: str                       # "A1" .. "F2" (V1/V2)
    persona: str                  # buyer first name
    title: str
    company_desc: str             # their world, in their words' vocabulary
    external_trigger: str         # R: irrefutable industry fact
    internal_signal: str          # I: observable signal at THEIR org
    challenge_hint: str           # the shape of a strong Q against their status quo
    status_quo: str               # buyer's private answer to a good Q
    pains: List[str]              # what they admit when probed properly
    objections: List[str]         # first-person brush-offs (playbook grid + scripts)
    pickup: str                   # opening words when the phone is answered
    play: str                     # taxonomy / play from the persona table
    riq_terms: Dict[str, List[str]] = field(default_factory=dict)   # R/I regex banks
    source: str = ""              # playbook section, for maintenance
    pack: str = ""                # "" = AV briefs; "wl" = WellnessLiving; "pax8" = Pax8 MSP
    evidence: List[str] = field(default_factory=list)   # brief-level Arsenal lines
    scenarios: List[ObjectionScenario] = field(default_factory=list)
    caller_company: str = "AudienceView"
    meddic: Optional[MeddicFacts] = None
    pull: str = ""

    @property
    def label(self) -> str:
        return f"{self.id}: {self.persona}, {self.title}"


BRIEFS: List[RiqBrief] = [
    RiqBrief(
        id="A1",
        persona="Susie",
        title="marketing director",
        company_desc=("a mid-size professional theatre — a 13,000+ patron list, "
                      "productions running most weekends of the year, and a "
                      "marketing team of two"),
        external_trigger=("season subscriptions are turning into memberships and "
                          "flex passes sector-wide — the season ticket is becoming "
                          "a membership"),
        internal_signal=("productions most weekends of the year, a marketing team "
                         "of two, and a 13,000+ patron list"),
        challenge_hint=("connect their subscription shift to her two-person list "
                        "grind — 'how are you getting show-specific emails out "
                        "without spending half your week exporting and cleaning "
                        "lists?'"),
        status_quo=("we're all set on email, honestly. We use Constant Contact. "
                    "It does what we need it to do — I pull buyers out of the "
                    "ticketing system, clean it, dedupe by hand, upload, pray it "
                    "doesn't land in spam… basically a full day per campaign."),
        pains=[
            "a manual export, clean, dedupe and upload grind for every single "
            "campaign",
            "no way to tell which campaigns actually drove ticket sales",
            "the membership campaign and the socials keep going quiet",
        ],
        objections=[
            "we're all set on email, we use Constant Contact",
            "we just renewed our ticketing contract in the spring — it's a "
            "three-year contract",
            "send me something in writing first… I'm not booking a meeting off "
            "one cold call",
            "the last vendor swore his thing 'integrated' — it was a CSV export "
            "and a 40-minute webinar",
        ],
        pickup=("Okay, thirty seconds. But make it fast, we're two weeks out "
                "from on-sale."),
        play="Operational / The Infrastructure Pitch",
        riq_terms={
            "R": [r"memberships?\b|flex passes?\b|subscriptions?\b"],
            "I": [r"team of two|13,?000|most weekends|patron list|constant contact"],
        },
        source="AV §5 + Round-1 debrief (Noell's Susie)",
    ),
    RiqBrief(
        id="A2",
        persona="Susie",
        title="marketing director",
        company_desc=("a mid-size professional theatre that just announced a "
                      "second stage opening next season"),
        external_trigger=("venues across the sector are adding second and "
                          "black-box stages for year-round revenue"),
        internal_signal="her theatre just announced a second stage opening next season",
        challenge_hint=("connect the second-stage announcement to the workload — "
                        "'how are you going to market two venues' worth of shows "
                        "with the same team?'"),
        status_quo="we haven't figured out marketing two venues yet.",
        pains=[
            "two calendars of shows to sell",
            "the same team of two doing it all",
        ],
        objections=[
            "we're not a big venue, this is built for bigger orgs",
            "we'd need to ask the GM.",
        ],
        pickup="Go ahead.",
        play="Operational / The Infrastructure Pitch",
        riq_terms={
            "R": [r"second stage|black-?box|year-round"],
            "I": [r"second stage|announcement|next season"],
        },
        source="AV §5 V2",
    ),
    RiqBrief(
        id="B1",
        persona="Megan",
        title="box office manager",
        company_desc=("a university tickets office covering everything from main "
                      "stage through club events across many departments"),
        external_trigger=("campus ticketing is squeezed from both sides — students "
                          "expect mobile and cashless while finance wants cleaner "
                          "revenue data"),
        internal_signal=("her office covers main stage through club events across "
                         "many departments"),
        challenge_hint=("make the hand-checking cost concrete — 'what does a "
                        "waved-through student discount cost you at reconciliation?'"),
        status_quo=("we check student IDs at will-call, by hand; it's slow but it "
                    "works."),
        pains=[
            "discount integrity enforced by hand at will-call",
            "reconciliation and cashless handling eat staff hours",
        ],
        objections=[
            "we already have a system that does tickets. I don't see us switching.",
        ],
        pickup="I can give you a couple of minutes before my next thing.",
        play="Hiring / The Scaling Pitch",
        riq_terms={
            "R": [r"cashless|mobile|revenue data|finance"],
            "I": [r"departments|will-?call|student discount|club events"],
        },
        source="AV §6",
    ),
    RiqBrief(
        id="B2",
        persona="Megan",
        title="box office manager",
        company_desc=("a university box office where nearly the whole student crew "
                      "turns over every fall"),
        external_trigger=("campus box offices backfill nearly the whole student "
                          "crew every fall"),
        internal_signal="her season opens with a mostly new student staff",
        challenge_hint=("make training the bottleneck — 'what happens to opening "
                        "weekend if your new crew is still learning the system on "
                        "day one?'"),
        status_quo="training is exactly what's killing me right now.",
        pains=[
            "a brand-new crew has to sell tickets, comps and discounts correctly "
            "by opening weekend",
        ],
        objections=[
            "we've always trained them ourselves",
            "call me after the season starts.",
        ],
        pickup="It's my whole world right now, everyone's back on campus.",
        play="Hiring / The Scaling Pitch",
        riq_terms={
            "R": [r"turn ?over|student crew|backfill|every fall"],
            "I": [r"new staff|opening weekend|training|august"],
        },
        source="AV §6 V2",
    ),
    RiqBrief(
        id="C1",
        persona="Donnie",
        title="festival producer",
        company_desc=("a festival production company in the middle of its "
                      "early-bird push with significant media budget behind it"),
        external_trigger=("festivals are spending more on ads than ever and flying "
                          "blind on attribution"),
        internal_signal=("his early-bird push just went live; significant media "
                         "budget"),
        challenge_hint=("make the attribution blindness cost — 'if I asked which "
                        "channel sold your last hundred early-bird tickets, could "
                        "anyone actually tell you?'"),
        status_quo=("the agency sends a report, but nobody has ever shown me a "
                    "ticket attached to an ad; I'm not paying for another "
                    "dashboard — we have three."),
        pains=[
            "attribution blindness across email, SMS and social",
            "presale data sitting in scattered lists",
        ],
        objections=[
            "I'm not paying for another dashboard",
            "we think it's email.",
        ],
        pickup="Thirty seconds, go.",
        play="Operational / The Scaling Pitch",
        riq_terms={
            "R": [r"attribution|channel|ad spend|email,? sms"],
            "I": [r"early-?bird|presale|lineup|on-?sale"],
        },
        source="AV §7",
    ),
    RiqBrief(
        id="C2",
        persona="Donnie",
        title="festival producer",
        company_desc=("a festival that just added a second weekend and new grounds "
                      "to meet demand"),
        external_trigger=("festivals are adding second weekends and new grounds to "
                          "meet post-2024 demand"),
        internal_signal="he just added a second weekend",
        challenge_hint=("make the two-spreadsheet blind spot cost — 'how do you "
                        "know when the first weekend is pacing slow enough to pivot "
                        "ad spend to the second?'"),
        status_quo="we're looking at it in two spreadsheets right now, honestly.",
        pains=[
            "no pace-of-sale visibility across two capacity buckets",
        ],
        objections=[
            "I've got site meetings all day",
            "our agency handles the reporting.",
        ],
        pickup="Make it good, I've got site meetings all day.",
        play="Operational / The Scaling Pitch",
        riq_terms={
            "R": [r"second weekend|new grounds|post-?2024"],
            "I": [r"two spreadsheets|doubled|weekend"],
        },
        source="AV §7 V2",
    ),
    RiqBrief(
        id="D1",
        persona="Elena",
        title="membership & visitor engagement director",
        company_desc="a science museum with a traveling exhibit opening this fall",
        external_trigger=("museums everywhere are turning one-time visitors into "
                          "members and pass holders — recurring revenue instead of "
                          "door traffic"),
        internal_signal="her traveling exhibit opens this fall",
        challenge_hint=("make the Monday volunteer sync the risk — 'what happens "
                        "to your membership numbers the Monday your volunteer "
                        "isn't here?'"),
        status_quo=("a volunteer reconciles the two systems every Monday; the "
                    "member database is our donor CRM — nobody is replacing it."),
        pains=[
            "hand-syncing the ticketing system and the member database",
            "renewal season dependency for revenue",
            "leadership wants recurring revenue she cannot yet produce",
        ],
        objections=[
            "the member database is our donor CRM, nobody is replacing it",
            "we already pay for systems that do this.",
        ],
        pickup="I've got a minute before we open at ten.",
        play="Financial / The Deep Pockets Play",
        riq_terms={
            "R": [r"members?\b|pass ?holders?|recurring revenue"],
            "I": [r"traveling exhibit|monday|volunteer|ticketing and the member"],
        },
        source="AV §8",
    ),
    RiqBrief(
        id="D2",
        persona="Elena",
        title="membership & visitor engagement director",
        company_desc="a science museum that just won a city cultural grant",
        external_trigger=("municipal and state cultural grant cycles just landed "
                          "with spending deadlines attached"),
        internal_signal="her museum won a city cultural grant this cycle",
        challenge_hint=("never ask the amount — ask about the deadline: 'when does "
                        "the spending window close, and what has to be in the plan "
                        "before it does?'"),
        status_quo="we're supposed to have that plan written already, honestly.",
        pains=[
            "deploying grant money into member acquisition before the spending "
            "window closes",
        ],
        objections=[
            "we have to report on every grant dollar",
            "finance owns the grant.",
        ],
        pickup="Sure, I've got a couple of minutes.",
        play="Financial / The Deep Pockets Play",
        riq_terms={
            "R": [r"grant season|grant dollars|spending deadline"],
            "I": [r"city cultural grant|this cycle|plan"],
        },
        source="AV §8 V2",
    ),
    RiqBrief(
        id="E1",
        persona="Marissa",
        title="county fair & year-round event grounds manager",
        company_desc="a county fairground running a year-round event calendar",
        external_trigger=("fairs are turning into year-round venues and fairgoers "
                          "expect cashless at the gate and the midway"),
        internal_signal="her concert announcements just went up",
        challenge_hint=("make the hand-sync cost concrete — 'what happens when the "
                        "website calendar and the ticketing system disagree on a "
                        "sold-out night?'"),
        status_quo=("my office manager re-enters the concert sales into the "
                    "website calendar by hand — fourteen concerts plus rodeo "
                    "nights."),
        pains=[
            "website and ticketing kept in sync by hand",
            "seasonal staff double-entering everything",
        ],
        objections=[
            "call me after the fair (a booked callback — take the date)",
            "the fair board weighs in on spend.",
        ],
        pickup="Sure, but we are deep in planning, so fast.",
        play="Product launch + fraud / Scaling Pitch",
        riq_terms={
            "R": [r"year-round|cashless|concert series"],
            "I": [r"concert announcements|fourteen concerts|rodeo|website calendar"],
        },
        source="AV §9",
    ),
    RiqBrief(
        id="E2",
        persona="Marissa",
        title="county fair & year-round event grounds manager",
        company_desc="a county fairground with grandstand headliners",
        external_trigger=("grandstand headliners drive the biggest on-sale spikes "
                          "and bots hit them first"),
        internal_signal="she just announced a major headliner",
        challenge_hint=("name the on-sale spike and make 'sell and hope' cost — "
                        "and if she asks how blocking works, do not bluff the "
                        "mechanics (technicality trap: she cools on bluffing)"),
        status_quo="we just sell and hope, honestly.",
        pains=[
            "real fans striking out in the on-sale",
            "window staff drowning in complaints after every spike",
        ],
        objections=[
            "we're mid-planning, no time",
            "how would you even stop bots?",
        ],
        pickup="Fast, we're mid-planning.",
        play="Product launch + fraud / Scaling Pitch",
        riq_terms={
            "R": [r"bots?|resellers?|on-?sale spike|headliners?"],
            "I": [r"headliner|announcement|on-?sale date"],
        },
        source="AV §9 V2",
    ),
    RiqBrief(
        id="F1",
        persona="Diane",
        title="box office manager",
        company_desc=("a 1,800-seat performing arts venue with a part-time window "
                      "crew"),
        external_trigger=("ticket buyers are fee-shy — 42% say fees decide whether "
                          "they come back"),
        internal_signal=("she's the one at the window when a patron blows up over "
                         "a service charge she didn't set"),
        challenge_hint=("put a number on the window abuse — 'what does it cost you "
                        "when a patron takes the fee out on your staff?'"),
        status_quo=("every week my kids at the window take the abuse, and the fee "
                    "is not even ours; the GM says the contract is the contract."),
        pains=[
            "absorbing patron anger over fees she does not control",
            "part-time window staff",
            "nightly reconciliation",
        ],
        objections=[
            "I do not control the ticketing system",
            "the GM says the contract is the contract.",
        ],
        pickup="Sure, it's quiet until the afternoon rush anyway.",
        play="Hiring / The Fresh Eyes Pitch",
        riq_terms={
            "R": [r"fees?\b|service charge|42\s*%|fee-?shy"],
            "I": [r"window|patron|abuse|the fee is not even ours"],
        },
        source="AV §10",
    ),
    RiqBrief(
        id="F2",
        persona="Diane",
        title="box office manager",
        company_desc="a 1,800-seat performing arts venue with a new executive director",
        external_trigger=("new EDs and GMs audit their ticketing stack in their "
                          "first 90 days"),
        internal_signal="her venue just hired a new executive director",
        challenge_hint=("get her wishlist into the audit — 'if the new executive "
                        "director asked you for one change, what would you tell "
                        "them?'"),
        status_quo="nobody's asked me what I'd change, honestly.",
        pains=[
            "getting the window wishlist into the audit list before it's written",
        ],
        objections=[
            "that's above my head",
            "we just renewed our system.",
        ],
        pickup="Sure, I can talk.",
        play="Hiring / The Fresh Eyes Pitch",
        riq_terms={
            "R": [r"first 90 days|audit list|new (?:executive director|gm)s?"],
            "I": [r"new executive director|announcement|wishlist"],
        },
        source="AV §10 V2",
    ),
    RiqBrief(
        id="W1",
        persona="Sam",
        title="Owner of a single-location gym",
        company_desc=("a single-location gym or studio; still on the floor "
                      "coaching between admin; speaks in headcount and dollars — "
                      "filled classes, members who stay, no-shows, staff admin "
                      "hours, and the monthly bill"),
        external_trigger=("industry benchmarks put annual gym retention around "
                          "two-thirds — the average gym replaces about a third "
                          "of its members every year; boutique no-shows run 10 "
                          "to 20 percent in group classes without a strict "
                          "cancellation window"),
        internal_signal=("the January challenge is already promoted — a "
                         "seasonal signup wave is coming"),
        challenge_hint=("fine on signups, or fine on how many are left by the "
                        "summer? what are you doing to make sure the people who "
                        "sign up this January are still members in the summer?"),
        status_quo=("we're fine where we are — I'd have to check, I don't "
                    "really track that; just this one location; a calendar and "
                    "a spreadsheet, honestly"),
        pains=[
            "no-shows more than I'd like",
            "I don't really track retention",
            "bookings are a calendar and a spreadsheet",
        ],
        objections=[
            "We're fine where we are, thanks.",
            "Not interested.",
            "I don't have time for this.",
            "Is this a sales call? Because I don't take them.",
        ],
        pickup="Thirty seconds.",
        play="Retention / The Benchmark Question",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\bjanuary\b", r"\bchallenge\b", r"\bsignups?\b",
                  r"\bspreadsheet\b", r"\bcalendar\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §1-3 + Case-Study Master",
        pack="wl",
        evidence=[
            "Griffins Boxing moved bookings to a branded app and grew revenue "
            "30% in year one.",
            "Advantage Personal Training uses ISAAC for churn reports and CAASI "
            "on the front desk.",
        ],
        scenarios=[
            ObjectionScenario(
                id="W1-S1", position="full_call",
                setup=("R, annual retention is about two-thirds. I, the January "
                       "challenge is already promoted. Q, what are you doing to "
                       "make sure the people who sign up this January are still "
                       "members in the summer? The whole call, so the shape is "
                       "on the page once."),
                objection="We're fine where we are, thanks.",
                evidence="",                       # the pack: no case study
                source="Owner pack Script 1",      #  needed — the Q did the work
            ),
            ObjectionScenario(
                id="W1-S2", position="after_opener",
                setup=("After the opener, before the hook. No question has "
                       "landed yet."),
                objection="Not interested.",
                evidence=("Advantage Personal Training grew 395% over nine "
                          "years on this platform."),
                source="Owner pack Script 2 + Arsenal",
            ),
            ObjectionScenario(
                id="W1-S3", position="any_point",
                setup="Any point in the call. The owner is between tasks.",
                objection="I don't have time for this.",
                evidence="",                       # Script 3's win is a booked
                source="Owner pack Script 3",      #  callback — "Ask for Sam"
            ),
            ObjectionScenario(
                id="W1-S11", position="after_opener",
                setup="The first thing they say after your opener.",
                objection="Is this a sales call? Because I don't take them.",
                evidence="",                       # honesty is the only play
                source="Owner pack Script 11",
            ),
        ],
    ),
    RiqBrief(
        id="W2",
        persona="Leo",
        title="Owner running Mindbody",
        company_desc=("a gym or studio already running Mindbody — possibly on "
                      "it for years; the staff know it and the schedule works, "
                      "but reports and hand-anything are the friction"),
        external_trigger=("industry benchmarks put annual gym retention around "
                          "two-thirds — the average gym replaces about a third "
                          "of its members every year; boutique no-shows run 10 "
                          "to 20 percent in group classes without a strict "
                          "cancellation window"),
        internal_signal="they are running Mindbody — possibly just renewed",
        challenge_hint=("which part of it still leaves your team doing things "
                        "by hand? what would make next year cheaper to run "
                        "than this one?"),
        status_quo=("it works — honestly not much; but the reports take "
                    "forever to run; and we just renewed, you're a year early"),
        pains=[
            "reports take forever to run",
            "renewal locked us in until April",
            "some things still done by hand",
        ],
        objections=[
            "We already use Mindbody.",
            "We just renewed with Mindbody. You're a year early.",
            "We already use Mindbody. You're a year early.",
            "It works, we're fine.",
            "Ninety seconds, I've got a class.",
        ],
        pickup="This is Leo.",
        play="Incumbent / The Sore-Spot Play",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\bmindbody\b", r"\brenew\w*\b", r"\bperfectmind\b",
                  r"\bincumbent\b", r"\bapril\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §5-6 + Case-Study Master",
        pack="wl",
        evidence=[
            "PeaceCore Studios ran Mindbody, then grew 488% in five years "
            "after switching.",
            "Advantage Personal Training grew 395% over nine years on this "
            "platform.",
            "Neaumix Fit scaled from 2 to 13 locations on one login and "
            "boosted collections 20%.",
            "WellnessLiving is much easier to use than Mindbody.",   # Leo's own quote
        ],
        scenarios=[
            ObjectionScenario(
                id="W2-S5", position="mid_call",
                setup=("R, annual retention is about two-thirds. I, they are "
                       "running Mindbody. Q, where does it still leave you "
                       "doing things by hand?"),
                objection="We already use Mindbody.",
                evidence=("PeaceCore Studios ran Mindbody, then grew 488% in "
                          "five years after switching."),
                source="Owner pack Script 5 + Arsenal",
            ),
            ObjectionScenario(
                id="W2-S6", position="mid_call",
                setup=("R, annual retention is about two-thirds. I, a recent "
                       "renewal. Q, what would make next year cheaper to run "
                       "than this one?"),
                objection="We just renewed with Mindbody. You're a year early.",
                evidence="Neaumix Fit scaled from 2 to 13 locations on one login.",
                source="Owner pack Script 6 + Arsenal",
            ),
        ],
    ),
    RiqBrief(
        id="W3",
        persona="Rosie",
        title="Owner of a small studio",
        company_desc=("a small studio — a handful of instructors, tight "
                      "margins; tried software before and it went badly, so "
                      "every vendor promise starts at zero trust"),
        external_trigger=("industry benchmarks put annual gym retention around "
                          "two-thirds — the average gym replaces about a third "
                          "of its members every year; boutique no-shows run 10 "
                          "to 20 percent in group classes without a strict "
                          "cancellation window"),
        internal_signal="a failed switch two years ago; a small team watching every dollar",
        challenge_hint=("what failed, the software or the setup? what would it "
                        "have to save you a month to be worth that?"),
        status_quo=("the setup failed — nobody trained us and we gave up after "
                    "a month; four instructors; two no-shows a month is what "
                    "it would have to save"),
        pains=[
            "nobody trained us last time",
            "migration quote wasn't small",
            "$200 a month is a lot for us",
        ],
        objections=[
            "We tried software like this two years ago. It was a disaster.",
            "We tried software like this. It was a disaster.",
            "We're a small studio. We can't afford software. How much is "
            "this, anyway?",
            "If this is another software pitch, we're done.",
            "We can't afford software.",
            "Fast — I've got clients.",
        ],
        pickup="This is Rosie.",
        play="Switching / The Migration-Assurance Play",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\btried software\b", r"\bdisaster\b", r"\bmigration\b",
                  r"\bafford\b", r"\bsmall studio\b", r"\btraining\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §7 + §12 + Case-Study Master",
        pack="wl",
        evidence=[
            "PeaceCore's data, memberships and schedules were migrated for them.",
            "Mississauga Fine Arts grew 75% once recurring payments replaced "
            "chasing.",
        ],
        scenarios=[
            ObjectionScenario(
                id="W3-S12", position="any_point",
                setup=("R, annual retention is about two-thirds. I, a failed "
                       "switch two years ago. Q, what failed, the software or "
                       "the setup?"),
                objection="We tried software like this two years ago. It was a disaster.",
                evidence=("PeaceCore's data, memberships and schedules were "
                          "migrated for them."),
                source="Owner pack Script 12 + Arsenal",
            ),
            ObjectionScenario(
                id="W3-S7", position="after_pain",
                setup="R, annual retention is about two-thirds. I, a small studio.",
                objection=("We're a small studio. We can't afford software. "
                           "How much is this, anyway?"),
                evidence=("Mississauga Fine Arts grew 75% once recurring "
                          "payments replaced chasing."),
                source="Owner pack Script 7 + Arsenal",
            ),
        ],
    ),
    RiqBrief(
        id="W4",
        persona="Priya",
        title="Studio owner behind a gatekeeper",
        company_desc=("a studio where the phone is often answered by someone "
                      "who isn't the buyer — a partner controls the money, a "
                      "manager handles the software, or the front desk picks "
                      "up"),
        external_trigger=("industry benchmarks put annual gym retention around "
                          "two-thirds — the average gym replaces about a third "
                          "of its members every year; boutique no-shows run 10 "
                          "to 20 percent in group classes without a strict "
                          "cancellation window"),
        internal_signal="a co-owner or manager sits between you and the decision",
        challenge_hint=("what's she going to want to know first? roughly how "
                        "many members haven't been in for a month? whose life "
                        "gets easier if no-shows get fixed?"),
        status_quo=("the price, definitely — she handles the money; Dana "
                    "handles the software, I don't get involved; the front "
                    "desk is the one chasing people by text"),
        pains=[
            "I don't know our ghost-member number",
            "chasing people one text at a time",
            "the partner's first question is always price",
        ],
        objections=[
            "I'd have to run it by my business partner. She handles the money.",
            "My manager handles all of that. I don't get involved in the software.",
            "I'm not the owner, I just run the front desk.",
            "I don't take sales calls.",
            "My manager handles all of that.",
            "Make it quick, I'm mid-class.",
        ],
        pickup="This is Priya.",
        play="Champion / The Multi-Thread Play",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\bpartner\b", r"\bmanager\b", r"\bfront desk\b",
                  r"\bowner\b", r"\bdana\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §8-10 + Case-Study Master",
        pack="wl",
        scenarios=[
            ObjectionScenario(
                id="W4-S8", position="after_price",
                setup=("After the question, once price has come up. I, a "
                       "co-owner who controls the money."),
                objection=("I'd have to run it by my business partner. She "
                           "handles the money."),
                evidence="",                       # the play is multi-threading,
                source="Owner pack Script 8",      #  not a stat
            ),
            ObjectionScenario(
                id="W4-S9", position="mid_call",
                setup=("R, annual retention is about two-thirds. I, the owner "
                       "has a manager. Q, how many members haven't been in "
                       "for a month?"),
                objection=("My manager handles all of that. I don't get "
                           "involved in the software."),
                evidence="Karaté Sportif grew to 10,000 students across 42 locations.",
                source="Owner pack Script 9 + Arsenal",
            ),
            ObjectionScenario(
                id="W4-S10", position="gate",
                setup="You asked for the owner and got the front desk.",
                objection="I'm not the owner, I just run the front desk.",
                evidence="",                       # the champion asks to be
                source="Owner pack Script 10",     #  included
            ),
        ],
    ),
    RiqBrief(
        id="W5",
        persona="Deb",
        title="Owner of a small boutique studio",
        company_desc=("a thirty-person boutique studio — evening classes "
                      "waitlisted, an older member base that books at the "
                      "desk, and an owner who has heard every gym statistic "
                      "and doesn't believe half of them"),
        external_trigger=("no-shows of 10 to 20 percent in group classes at "
                          "boutique studios without a strict cancellation "
                          "window — from industry roundups, not a named study, "
                          "and the caller says so when challenged"),
        internal_signal=("evening classes are waitlisted; a member base that "
                         "supposedly doesn't use apps"),
        challenge_hint=("when someone cancels at the last minute, how do you "
                        "fill that spot? is it most of them, or the ones who "
                        "tell you about it?"),
        status_quo=("three or four no-shows out of thirty; the instructor "
                    "posts in the group chat and hopes; we write it in a "
                    "book and type it in later"),
        pains=[
            "three or four empty spots on a full evening class",
            "the waitlist finds out by group chat, if at all",
            "booking is a paper book typed in later",
        ],
        objections=[
            "Hold on. Those gym numbers don't apply to us. We're a "
            "thirty-person spin studio.",
            "Our members are older. They don't use apps, they want to walk "
            "in and book at the desk.",
            "Send me an email and I'll take a look.",
            "Those gym numbers don't apply to us.",
            "Honestly, we don't have that problem.",
            "I've got a class in five.",
        ],
        pickup="Hold on — who is this?",
        play="Boutique / The Honest-Sourcing Play",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\bboutique\b", r"\bspin\b", r"\bwaitlist\w*\b",
                  r"\bolder\b", r"\bapp\b", r"\bgroup chat\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §13-14 + §4 + Case-Study Master",
        pack="wl",
        evidence=[
            "Breathe Hot Yoga runs without a front desk and nearly doubled "
            "revenue.",
        ],
        scenarios=[
            ObjectionScenario(
                id="W5-S14", position="mid_call",
                setup=("R, no-shows of 10 to 20 percent in group classes at "
                       "boutique studios without a strict cancellation window. "
                       "I, evening classes are waitlisted. Q, when someone "
                       "cancels at the last minute, how do you fill that "
                       "spot?"),
                objection=("Hold on. Those gym numbers don't apply to us. "
                           "We're a thirty-person spin studio."),
                evidence="Farm Girl Fitness doubled revenue after switching from Glofox.",
                source="Owner pack Script 14 + Arsenal",
            ),
            ObjectionScenario(
                id="W5-S13", position="mid_call",
                setup=("R, annual retention is about two-thirds. I, an older "
                       "member base. Q, how do your members book today?"),
                objection=("Our members are older. They don't use apps, they "
                           "want to walk in and book at the desk."),
                evidence="",                       # the pack uses NO statistic
                source="Owner pack Script 13",     #  here — a weak number would
            ),                                     #  undo the trust
            ObjectionScenario(
                id="W5-S4", position="after_pain",
                setup=("After the hook and the question, once they have told "
                       "you one pain."),
                objection="Send me an email and I'll take a look.",
                evidence="Divine Med Spa evaluated seven systems before choosing this one.",
                source="Owner pack Script 4 + Arsenal",
            ),
        ],
    ),
    RiqBrief(
        id="W6",
        persona="Sam",
        title="Owner, five objections chained",
        company_desc=("one call, five objections chained — each answered in "
                      "one acknowledgement and one question, then their "
                      "words, then one clear next step"),
        external_trigger=("industry benchmarks put annual gym retention around "
                          "two-thirds — the average gym replaces about a third "
                          "of its members every year; boutique no-shows run 10 "
                          "to 20 percent in group classes without a strict "
                          "cancellation window"),
        internal_signal=("the whole objection grid fired in one call — five "
                         "objections, one after another"),
        challenge_hint=("keep the one-breath shape all five times — one "
                        "acknowledgement, one question, their words, one "
                        "clear next step"),
        status_quo=("I'm going to fire everything at this caller — if they "
                    "hold the shape and don't bluff, they get Tuesday"),
        pains=[
            "five staff and no patience for double entry",
            "price has to clear a small studio's margin",
            "one more hard sell and the call is over",
        ],
        objections=[
            "Not interested.",
            "Mindbody handles all that.",
            "Honestly, nothing. And how much is this, anyway?",
            "Five. Does it talk to QuickBooks? I'm not doing double entry "
            "again.",
            "...Tuesday. If it's a hard sell, we're done.",
        ],
        pickup="Not interested.",
        play="Gauntlet / One Breath Per Objection",
        riq_terms={
            "R": [r"\bretention\b", r"\btwo.thirds\b", r"\ba third\b",
                  r"\bno-?shows?\b", r"\bturns? over\b"],
            "I": [r"\bjanuary\b", r"\bchallenge\b", r"\bsignups?\b",
                  r"\bspreadsheet\b", r"\bcalendar\b",
                  r"\bmindbody\b", r"\brenew\w*\b", r"\bperfectmind\b",
                  r"\bincumbent\b", r"\bapril\b",
                  r"\btried software\b", r"\bdisaster\b", r"\bmigration\b",
                  r"\bafford\b", r"\bsmall studio\b", r"\btraining\b"],
        },
        source="WellnessLiving Owner Objection Drill Pack §15 + §4 + Case-Study Master",
        pack="wl",
        scenarios=[
            ObjectionScenario(
                id="W6-G1", position="after_opener",
                setup=("Any of the above. Five objections in one call, each "
                       "answered in one breath."),
                objection="Not interested.",
                evidence="",
                source="Owner pack Script 15",
            ),
            ObjectionScenario(
                id="W6-G2", position="after_hook",
                setup=("Any of the above. Five objections in one call, each "
                       "answered in one breath."),
                objection="Mindbody handles all that.",
                evidence=("PeaceCore Studios ran Mindbody, then grew 488% in "
                          "five years after switching."),
                source="Owner pack Script 15",
            ),
            ObjectionScenario(
                id="W6-G3", position="after_price",
                setup=("Any of the above. Five objections in one call, each "
                       "answered in one breath."),
                objection="Honestly, nothing. And how much is this, anyway?",
                evidence="The site lists plans from $69 a month.",
                source="Owner pack Script 15",
            ),
            ObjectionScenario(
                id="W6-G4", position="mid_call",
                setup=("Any of the above. Five objections in one call, each "
                       "answered in one breath."),
                objection=("Five. Does it talk to QuickBooks? I'm not doing "
                           "double entry again."),
                evidence=("QuickBooks and Zapier are listed integrations, "
                          "over 5,000 apps through Zapier."),
                source="Owner pack Script 15",
            ),
            ObjectionScenario(
                id="W6-G5", position="any_point",
                setup=("Any of the above. Five objections in one call, each "
                       "answered in one breath."),
                objection="...Tuesday. If it's a hard sell, we're done.",
                evidence="",
                source="Owner pack Script 15",
            ),
        ],
    ),
    # --- Pax8 RIQ Master Framework (MSP persona pack, P1..P10) --------------
    RiqBrief(
        id="P1",
        persona="Dan",
        title="Owner of an eight-person MSP, direct Microsoft Tier 1 CSP",
        company_desc=("an eight-person MSP operating as its own direct "
                      "Microsoft Tier 1 CSP, doing 365 migrations for around "
                      "thirty small business clients around the GTA, proud of "
                      "the direct position"),
        external_trigger=("Microsoft keeps pushing Copilot and AI bundles "
                          "directly at small businesses now, and every seat a "
                          "client buys direct is margin the MSP never sees"),
        internal_signal=("their site says they are a Microsoft partner doing "
                         "365 migrations for clients around the GTA"),
        challenge_hint=("When vendors start selling straight to your clients, "
                        "what keeps your monthly recurring revenue safe?"),
        status_quo=("We're actually our own CSP, we buy direct from Microsoft. "
                    "Thirty or so, small ones. Outside Microsoft — backup or "
                    "endpoint security — honestly, we cobble it together with "
                    "a couple of vendors. It's a lot of portals."),
        pains=[
            "cobbling backup and endpoint security together across a couple of vendors",
            "managing a lot of portals for thirty small clients",
            "Microsoft pushing Copilot and AI bundles straight at small business clients",
        ],
        objections=[
            "We're actually our own CSP, we buy direct from Microsoft.",
            "Honestly, we cobble it together with a couple of vendors. It's a lot of portals.",
            "We're fine where we are, thanks.",
            "Just send me something to look at.",
        ],
        pickup="Thirty seconds, go.",
        play="Direct CSP / The Margin-Squeeze Play",
        riq_terms={
            "R": [r"\bmargin\b", r"\bcopilot\b", r"\bai\b", r"\bdirect\b",
                  r"\brecurring revenue\b|\bmrr\b"],
            "I": [r"\b365\b|\bmicrosoft\b", r"\bcsp\b", r"\bportals?\b",
                  r"\bgta\b", r"\bmigrations?\b", r"\bthirty\b|\b30\b"],
        },
        source="Pax8 RIQ Master Framework Script 1",
        pack="pax8",
        evidence=[
            "TrueIT, a direct CSP like yours, moved off manual licensing for "
            "exactly that reason and came out with double digit margins.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P1-S1",
                position="after_opener",
                setup=("Right after the opener, and the objection IS the "
                       "hook's first answer."),
                objection=("We're actually our own CSP, we buy direct from "
                           "Microsoft."),
                evidence=("TrueIT, a direct CSP like yours, moved off manual "
                          "licensing for exactly that reason and came out "
                          "with double digit margins."),
                source="Pax8 RIQ Master Framework Script 1",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Thirty or so, small ones.",
            economic_buyer="I'm the owner.",
            decision_criteria=("backup or endpoint security — we cobble it "
                               "together with a couple of vendors, it's a lot "
                               "of portals"),
            pain_echo="a lot of portals",
        ),
        pull="M,DC",
    ),
    RiqBrief(
        id="P2",
        persona="Marcus",
        title="Owner of a twelve-person MSP on a legacy distributor",
        company_desc=("a twelve-person MSP, a Microsoft shop servicing dozens "
                      "of small business clients, buying most of its cloud "
                      "through a legacy broadline distributor (Ingram)"),
        external_trigger=("MSPs his size typically juggle three or four vendor "
                          "portals, and the invoices that come with them"),
        internal_signal=("they are a Microsoft shop servicing dozens of small "
                         "business clients"),
        challenge_hint=("When you add a client with five new seats, how many "
                        "portals does your team actually touch to get them "
                        "fully running?"),
        status_quo=("Depends. Microsoft, maybe our backup vendor. Two or three "
                    "portals. Ingram for most of it. It works. Cloud was never "
                    "really their thing, though."),
        pains=[
            "touching two or three portals every time a client adds five new seats",
            "juggling vendor portals and the invoices that come with them",
            "Ingram works for hardware, but cloud was never really their thing",
        ],
        objections=[
            "Depends. Microsoft, maybe our backup vendor. Two or three portals.",
            "We already use a distributor — Ingram for most of it.",
            "It works. Cloud was never really their thing, though.",
            "We're fine where we are, thanks.",
        ],
        pickup="Go.",
        play="Incumbent / The Billing-Drag Play",
        riq_terms={
            "R": [r"\bbilling\b", r"\bportals?\b", r"\binvoices?\b",
                  r"\bdistributor\b", r"\bdrag\b"],
            "I": [r"\bmicrosoft\b", r"\bfive\b|\b5\b", r"\bseats?\b",
                  r"\bingram\b", r"\bdozens\b", r"\bbackup\b"],
        },
        source="Pax8 RIQ Master Framework Script 2",
        pack="pax8",
        evidence=[
            "F1 Information Technologies said the same, they were losing hours "
            "to a messy distributor relationship, switched to Pax8, and "
            "reported triple cloud growth, a forty one percent sales increase "
            "after our Academy courses, and a twenty two percent EBITDA "
            "increase.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P2-S2",
                position="after_opener",
                setup="Right after the opener, before the hook has landed.",
                objection=("Depends. Microsoft, maybe our backup vendor. Two "
                           "or three portals."),
                evidence=("F1 Information Technologies said the same, they "
                          "were losing hours to a messy distributor "
                          "relationship, switched to Pax8, and reported "
                          "triple cloud growth, a forty one percent sales "
                          "increase after our Academy courses, and a twenty "
                          "two percent EBITDA increase."),
                source="Pax8 RIQ Master Framework Script 2",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="dozens of small business clients",
            decision_criteria=("Ingram for most of it. It works. Cloud was "
                               "never really their thing, though."),
            pain_echo="two or three portals",
        ),
        pull="DC",
    ),
    RiqBrief(
        id="P3",
        persona="Priya",
        title="Owner of a lean six-person MSP",
        company_desc=("a lean six-person MSP watching every dollar, where "
                      "Saturdays are work days and switching distributors "
                      "feels like a pain"),
        external_trigger=("Distributors take their cut, portals eat team "
                          "time, and every seat a client buys direct is "
                          "revenue the MSP never sees"),
        internal_signal=("a lean six-person shop watching every dollar where "
                         "Saturdays are work days"),
        challenge_hint=("What would a marketplace have to save you a month to "
                        "be worth the switch?"),
        status_quo=("I don't know, a few hundred? And switching distributors "
                    "is a pain. Honestly? Five hundred dollars and my "
                    "Saturdays back."),
        pains=[
            "switching distributors is a pain",
            "losing my Saturdays to vendor reconciliation and billing admin",
            "distributors taking their cut while portals eat team time",
        ],
        objections=[
            "I don't know, a few hundred? And switching distributors is a pain.",
            "Honestly? Five hundred dollars and my Saturdays back.",
            "We're fine where we are, thanks.",
            "Just send me something to look at.",
        ],
        pickup="Make it fast.",
        play="Margin Skeptic / The Switching-Math Play",
        riq_terms={
            "R": [r"\bmargin\b", r"\bdistributors?\b", r"\bportals?\b",
                  r"\bdirect\b", r"\brevenue\b"],
            "I": [r"\blean\b", r"\bsix-?person\b|\b6-?person\b",
                  r"\bsaturdays?\b", r"\bfive hundred\b|\b500\b",
                  r"\bswitch(?:ing)?\b"],
        },
        source="Pax8 RIQ Master Framework Script 3",
        pack="pax8",
        evidence=[
            "Braden Business Systems said reconciliation across vendors used "
            "to be a full time job, they moved to Pax8's automated billing, "
            "and they've grown forty percent year over year and doubled in "
            "three years.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P3-S3",
                position="after_opener",
                setup="Right after the opener.",
                objection=("I don't know, a few hundred? And switching "
                           "distributors is a pain."),
                evidence=("Braden Business Systems said reconciliation across "
                          "vendors used to be a full time job, they moved to "
                          "Pax8's automated billing, and they've grown forty "
                          "percent year over year and doubled in three "
                          "years."),
                source="Pax8 RIQ Master Framework Script 3",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Five hundred dollars and my Saturdays back.",
            decision_criteria="Five hundred dollars and my Saturdays back.",
            pain_echo="switching distributors is a pain; my Saturdays",
        ),
        pull="M,I",
    ),
    RiqBrief(
        id="P4",
        persona="Tom",
        title="Owner-operator of a three-person MSP",
        company_desc=("a three-person MSP with twenty-two small business "
                      "clients, all small offices, run by an owner-operator "
                      "who owns the place and wears every hat"),
        external_trigger=("Pax8's own launch announcement says around six in "
                          "ten small businesses now say AI is required to "
                          "stay competitive, and very few of them can show a "
                          "return on it yet"),
        internal_signal=("a three-person shop with twenty-two small business "
                         "clients who are about to start asking about AI"),
        challenge_hint=("Who is helping your clients turn AI into results, "
                        "you, or the internet?"),
        status_quo=("That's... me, I guess? But we're a three-person shop, "
                    "too small for a marketplace or whatever this is. Twenty "
                    "two, all small offices."),
        pains=[
            "the whole AI wave landing on a three-person shop",
            "twenty-two small office clients about to start asking about AI",
            "feeling too small to take on a whole cloud marketplace alone",
        ],
        objections=[
            "That's... me, I guess? But we're a three-person shop, too small "
            "for a marketplace or whatever this is.",
            "We're too small for a marketplace.",
            "We're fine where we are, thanks.",
            "Just send me something to look at.",
        ],
        pickup="Go ahead.",
        play="Small Shop / The AI-Wave Play",
        riq_terms={
            "R": [r"\bai\b", r"\bsix in ten\b|\b6 in 10\b|\b60\s*%",
                  r"\bcompetitive\b", r"\breturn\b|\broi\b", r"\bwave\b"],
            "I": [r"\bthree-?person\b|\b3-?person\b",
                  r"\bsmall shop\b|\bsmall offices?\b",
                  r"\btwenty[- ]two\b|\b22\b", r"\bclients?\b", r"\basking\b"],
        },
        source="Pax8 RIQ Master Framework Script 4",
        pack="pax8",
        evidence=[
            "That's exactly who the Academy was built for, it has trained "
            "over nine thousand partner organizations, and a cautious MSP "
            "like yours, F1 Information Technologies, took the sales courses "
            "and reported a forty one percent sales increase.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P4-S4",
                position="after_opener",
                setup="Right after the opener.",
                objection=("That's... me, I guess? But we're a three-person "
                           "shop, too small for a marketplace or whatever "
                           "this is."),
                evidence=("That's exactly who the Academy was built for, it "
                          "has trained over nine thousand partner "
                          "organizations, and a cautious MSP like yours, F1 "
                          "Information Technologies, took the sales courses "
                          "and reported a forty one percent sales increase."),
                source="Pax8 RIQ Master Framework Script 4",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Twenty two, all small offices.",
            economic_buyer="That's... me, I guess?",
            pain_echo="three-person shop, too small for a marketplace",
        ),
        pull="M,E",
    ),
    RiqBrief(
        id="P5",
        persona="Elena",
        title="Ops lead at a ten-person MSP, gatekeeper to the owner",
        company_desc=("a ten-person MSP billing dozens of clients monthly, "
                      "where the ops lead is mid-task and acts as gatekeeper "
                      "to the owner"),
        external_trigger=("MSPs her size typically juggle vendor portals and "
                          "the invoices that come with them"),
        internal_signal="a ten-person shop billing dozens of clients monthly",
        challenge_hint=("How many hours a month does your team spend just "
                        "reconciling vendor invoices?"),
        status_quo=("Just send me information. The billing, honestly. We "
                    "waste hours on it."),
        pains=[
            "wasting hours every month reconciling vendor invoices",
            "juggling vendor portals and invoices for dozens of clients",
            "mid-task ops workload with no patience for a generic brochure",
        ],
        objections=[
            "Just send me information.",
            "The billing, honestly. We waste hours on it.",
            "Fine, send it.",
            "I'm mid-task, just email me something.",
        ],
        pickup="Just send me information.",
        play="Email Brush-Off / The Scoped-Email Play",
        riq_terms={
            "R": [r"\bportals?\b", r"\binvoices?\b", r"\bbilling\b",
                  r"\badmin\b", r"\breconcil\w*\b"],
            "I": [r"\bten-?person\b|\b10-?person\b", r"\bdozens\b",
                  r"\bhours?\b", r"\bmonthly\b", r"\bvendor invoices?\b"],
        },
        source="Pax8 RIQ Master Framework Script 5",
        pack="pax8",
        scenarios=[
            ObjectionScenario(
                id="P5-S5",
                position="after_hook",
                setup="The hook has barely started when the brush-off lands.",
                objection="Just send me information.",
                evidence="",                       # the pack: no pitch inside
                source="Pax8 RIQ Master Framework Script 5",  # the agreement
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            decision_criteria="The billing, honestly. We waste hours on it.",
            pain_echo="waste hours on billing",
        ),
        pull="DC",
    ),
    RiqBrief(
        id="P6",
        persona="Ray",
        title="Owner of a nine-person MSP, mid-project",
        company_desc=("a nine-person MSP mid-project, with an owner who is "
                      "mid-task and slammed all week"),
        external_trigger=("Small MSPs lose whole days to vendor admin during "
                          "busy seasons"),
        internal_signal=("A busy nine-person shop mid-project, which you only "
                         "learn by listening"),
        challenge_hint="None yet, the win is the callback",
        status_quo=("No time this week, we're slammed. Four thirty, but make "
                    "it quick."),
        pains=[
            "whole days lost to vendor admin in busy seasons",
            "mid-project, can't step away",
        ],
        objections=[
            "No time this week, we're slammed.",
            "Four thirty, but make it quick.",
            "I don't have time for this.",
            "Call me back later, I'm mid-project.",
        ],
        pickup="No time this week, we're slammed.",
        play="Clock Objection / The Callback Play",
        riq_terms={
            "R": [r"\bvendor admin\b|\badmin\b", r"\bbusy seasons?\b",
                  r"\bwhole days?\b", r"\bslammed\b", r"\bno time\b"],
            "I": [r"\bnine-?person\b|\b9-?person\b", r"\bmid-?project\b",
                  r"\bmid-?task\b", r"\bfour thirty\b|\b4:?30\b",
                  r"\bcallback\b|\bcall back\b"],
        },
        source="Pax8 RIQ Master Framework Script 6",
        pack="pax8",
        scenarios=[
            ObjectionScenario(
                id="P6-S6",
                position="after_opener",
                setup="The first thing he says after your opener.",
                objection="No time this week, we're slammed.",
                evidence="",                       # the callback is the win
                source="Pax8 RIQ Master Framework Script 6",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            decision_process="Four thirty, but make it quick.",
            pain_echo="slammed, mid-project",
        ),
        pull="DP",
    ),
    RiqBrief(
        id="P7",
        persona="Sofia",
        title="Ops lead at a fifteen-person Microsoft-heavy MSP",
        company_desc=("a fifteen-person Microsoft-heavy MSP whose small "
                      "business clients have started asking what Copilot "
                      "actually does while the team is still figuring out "
                      "Copilot themselves"),
        external_trigger=("Pax8's own launch announcement says around six in "
                          "ten small businesses now say AI is required to "
                          "stay competitive, and very few of them can show a "
                          "return on it yet"),
        internal_signal=("Their clients have started asking them what Copilot "
                         "actually does"),
        challenge_hint=("Who is helping your clients turn AI into results, "
                        "you, or the internet?"),
        status_quo=("Nobody yet, honestly. We're still figuring out Copilot "
                    "ourselves. Four or five clients have asked about it so "
                    "far."),
        pains=[
            "still figuring out Copilot ourselves with no answer yet",
            "four or five clients already asking what Copilot actually does",
            "AI gap where competitors can get into Microsoft-heavy accounts",
        ],
        objections=[
            "Nobody yet, honestly. We're still figuring out Copilot ourselves.",
            "Four or five clients have asked, and we still don't have an answer.",
            "We're fine where we are, thanks.",
            "Just send me something to look at.",
        ],
        pickup="Go.",
        play="AI Wave / The AI-Gap Play",
        riq_terms={
            "R": [r"\bai\b", r"\bsix in ten\b|\b6 in 10\b|\b60\s*%",
                  r"\bcompetitive\b", r"\breturn\b|\broi\b",
                  r"\bgap\b|\bwave\b"],
            "I": [r"\bcopilot\b", r"\bfifteen-?person\b|\b15-?person\b",
                  r"\bmicrosoft\b", r"\bfour or five\b|\b4 or 5\b",
                  r"\basking\b"],
        },
        source="Pax8 RIQ Master Framework Script 7",
        pack="pax8",
        evidence=[
            "LeafTech was in the same seat, they became their own first "
            "Copilot customer with Pax8's guidance, cut time on client "
            "follow-up by seventy five percent, and now their clients see ROI "
            "in ninety days.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P7-S7",
                position="after_opener",
                setup="Right after the opener.",
                objection=("Nobody yet, honestly. We're still figuring out "
                           "Copilot ourselves."),
                evidence=("LeafTech was in the same seat, they became their "
                          "own first Copilot customer with Pax8's guidance, "
                          "cut time on client follow-up by seventy five "
                          "percent, and now their clients see ROI in ninety "
                          "days."),
                source="Pax8 RIQ Master Framework Script 7",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Four or five clients asking.",
            champion="the clients asking",
            pain_echo="Nobody yet — still figuring out Copilot ourselves",
        ),
        pull="C,M,I",
    ),
    RiqBrief(
        id="P8",
        persona="Grace",
        title="Owner of a five-person MSP supporting clinics",
        company_desc=("a five-person MSP supporting healthcare clinics, where "
                      "downtime harms patients, not just wallets, and big "
                      "migrations feel too risky for a small team"),
        external_trigger=("Healthcare migrations are the ones where downtime "
                          "is measured in patient safety, and most small MSPs "
                          "carry that fear on every big project"),
        internal_signal="Their site says they support clinics",
        challenge_hint=("When a client needs to move off an old platform, how "
                        "does your team handle the risk question?"),
        status_quo=("Carefully. Honestly, we turn down big migrations "
                    "sometimes. A four-hundred-user group practice moving to "
                    "Azure. Too risky for five of us."),
        pains=[
            "turning down big migrations because they are too risky for a five-person team",
            "downtime measured in patient safety on healthcare clinic migrations",
            "passing on a four-hundred-user group practice moving to Azure",
        ],
        objections=[
            "Carefully. Honestly, we turn down big migrations sometimes.",
            "A four-hundred-user group practice moving to Azure. Too risky for five of us.",
            "We're fine where we are, thanks.",
            "Just send me something to look at.",
        ],
        pickup="Go ahead.",
        play="Regulated Vertical / The Project-Risk Play",
        riq_terms={
            "R": [r"\bhealthcare\b", r"\bmigrations?\b", r"\bdowntime\b",
                  r"\bpatient safety\b", r"\bproject risk\b|\brisk\b"],
            "I": [r"\bclinics?\b", r"\bfive-?person\b|\b5-?person\b",
                  r"\bazure\b", r"\bfour-?hundred\b|\b400\b",
                  r"\bturn down\b|\bpassed on\b"],
        },
        source="Pax8 RIQ Master Framework Script 8",
        pack="pax8",
        evidence=[
            "NexusTek, a national MSP, took a nine hundred employee "
            "healthcare client off Google Workspace through Pax8, the whole "
            "thing ran in two weeks with zero downtime for patients, and "
            "their client saw a fifteen percent productivity increase after.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P8-S8",
                position="after_opener",
                setup="Right after the opener.",
                objection=("Carefully. Honestly, we turn down big migrations "
                           "sometimes."),
                evidence=("NexusTek, a national MSP, took a nine hundred "
                          "employee healthcare client off Google Workspace "
                          "through Pax8, the whole thing ran in two weeks "
                          "with zero downtime for patients, and their client "
                          "saw a fifteen percent productivity increase after."),
                source="Pax8 RIQ Master Framework Script 8",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            decision_process=("A four-hundred-user group practice moving to "
                              "Azure. Too risky for five of us."),
            pain_echo="big-project risk, downtime measured in patient safety",
        ),
        pull="DP,I",
    ),
    RiqBrief(
        id="P9",
        persona="Victor",
        title="Owner of a seven-person MSP serving law firms, AWS and Microsoft",
        company_desc=("a seven-person MSP serving law firms, carrying AWS and "
                      "Microsoft side by side, doing cloud infrastructure work "
                      "for legal clients while tracking per-client margins "
                      "manually in spreadsheets"),
        external_trigger=("Vertical MSPs carry AWS and Microsoft side by side, "
                          "and tracking the margin on every client manually is "
                          "where the money leaks"),
        internal_signal=("Their site lists legal clients and cloud "
                         "infrastructure work"),
        challenge_hint=("How are you tracking margins across your AWS clients "
                        "today?"),
        status_quo=("Spreadsheets. Painfully. Costs ten, fifteen hours a month "
                    "tracking margins across AWS and Microsoft clients "
                    "manually."),
        pains=[
            "tracking margins across AWS clients manually in spreadsheets — painfully",
            "spending ten to fifteen hours a month on margin math",
            "carrying AWS and Microsoft side by side for law firms where manual tracking leaks money",
        ],
        objections=[
            "Spreadsheets. Painfully.",
            "We service law firms, everything is custom.",
            "Ten, fifteen hours a month, yeah, it's a headache.",
            "We're fine where we are, thanks.",
        ],
        pickup="Go.",
        play="Vertical Specialist / The Margin-Tracking Play",
        riq_terms={
            "R": [r"\baws\b", r"\bmicrosoft\b", r"\bside by side\b",
                  r"\bmargin\w*\b", r"\bleaks?\b"],
            "I": [r"\blaw firms?\b|\blegal\b",
                  r"\bseven-?person\b|\b7-?person\b",
                  r"\bcloud infrastructure\b", r"\bspreadsheets?\b",
                  r"\bten,?\s*(?:to\s*)?fifteen\b|\b10\s*(?:to|-)\s*15\b"],
        },
        source="Pax8 RIQ Master Framework Script 9",
        pack="pax8",
        evidence=[
            "Innovative Computing Systems serves law firms like your clients, "
            "they moved all of their cloud infrastructure clients onto Pax8 "
            "when AWS hit our marketplace, automated billing replaced the "
            "spreadsheets, and they've reported fifteen percent annual growth "
            "since.",
        ],
        scenarios=[
            ObjectionScenario(
                id="P9-S9",
                position="after_opener",
                setup="Right after the opener.",
                objection="Spreadsheets. Painfully.",
                evidence=("Innovative Computing Systems serves law firms like "
                          "your clients, they moved all of their cloud "
                          "infrastructure clients onto Pax8 when AWS hit our "
                          "marketplace, automated billing replaced the "
                          "spreadsheets, and they've reported fifteen percent "
                          "annual growth since."),
                source="Pax8 RIQ Master Framework Script 9",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Ten, fifteen hours a month.",
            pain_echo="Spreadsheets. Painfully.",
        ),
        pull="M,I",
    ),
    RiqBrief(
        id="P10",
        persona="Ben",
        title="Owner of a fifteen-person MSP, five objections chained",
        company_desc=("a fifteen-person MSP with forty small business clients, "
                      "buying direct from Microsoft with no cloud marketplace, "
                      "run by an owner who is sick of distributors and sick of "
                      "cold calls"),
        external_trigger=("The AI wave landing on small MSPs whether they are "
                          "ready or not — what the AI wave is doing to MSPs "
                          "your size, with vendors pushing Copilot straight at "
                          "clients"),
        internal_signal=("Fifteen people, a real book of clients, no cloud "
                         "marketplace"),
        challenge_hint=("Short AI lead-in first ('what the AI wave is doing to "
                        "MSPs your size'), then after the first objection "
                        "clears: When a client asks you what Copilot actually "
                        "does for them, what do you say?"),
        status_quo=("Is this a sales call? Because I don't take them. We buy "
                    "direct from Microsoft, we don't need a marketplace — "
                    "forty, more or less, all small. We're slammed as it is, "
                    "too small to add a whole marketplace right now. A day of "
                    "admin, and that's not happening. Next Tuesday, maybe. "
                    "The admin. Just the admin."),
        pains=[
            "a day of admin every month managing forty small clients direct",
            "slammed all week with no time to add a whole marketplace right now",
            "the AI wave and Copilot landing on forty small clients with no marketplace behind them",
        ],
        objections=[
            "Is this a sales call? Because I don't take them.",
            "We buy direct from Microsoft, we don't need a marketplace.",
            "And look, we're slammed as it is. We're too small to add a whole "
            "marketplace right now.",
            "And I've got no time this week anyway, so.",
            "Next Tuesday, maybe. Just email me something.",
        ],
        pickup="Is this a sales call? Because I don't take them.",
        play="The Gauntlet / Five Objections Chained",
        riq_terms={
            "R": [r"\bai\b", r"\bcopilot\b", r"\bwave\b", r"\bdirect\b",
                  r"\bmsps? your size\b|\badmin\b"],
            "I": [r"\bfifteen-?person\b|\b15-?person\b|\bfifteen people\b",
                  r"\bforty\b|\b40\b", r"\bmarketplace\b",
                  r"\ba day of admin\b|\badmin\b", r"\bnext tuesday\b"],
        },
        source="Pax8 RIQ Master Framework Script 10",
        pack="pax8",
        scenarios=[
            ObjectionScenario(
                id="P10-G1",
                position="after_opener",
                setup=("Right after the opener, and five objections come in a "
                       "row, every first reply an acknowledgement plus one "
                       "question."),
                objection="Is this a sales call? Because I don't take them.",
                evidence="",      # Proof: none spoken, the email carries it
                source="Pax8 RIQ Master Framework Script 10",
            ),
            ObjectionScenario(
                id="P10-G2",
                position="after_hook",
                setup=("Right after the opener, and five objections come in a "
                       "row, every first reply an acknowledgement plus one "
                       "question."),
                objection=("We buy direct from Microsoft, we don't need a "
                           "marketplace."),
                evidence="",      # Proof: none spoken, the email carries it
                source="Pax8 RIQ Master Framework Script 10",
            ),
            ObjectionScenario(
                id="P10-G3",
                position="mid_call",
                setup=("Right after the opener, and five objections come in a "
                       "row, every first reply an acknowledgement plus one "
                       "question."),
                objection=("And look, we're slammed as it is. We're too small "
                           "to add a whole marketplace right now."),
                evidence="",      # Proof: none spoken, the email carries it
                source="Pax8 RIQ Master Framework Script 10",
            ),
            ObjectionScenario(
                id="P10-G4",
                position="mid_call",
                setup=("Right after the opener, and five objections come in a "
                       "row, every first reply an acknowledgement plus one "
                       "question."),
                objection="And I've got no time this week anyway, so.",
                evidence="",      # Proof: none spoken, the email carries it
                source="Pax8 RIQ Master Framework Script 10",
            ),
            ObjectionScenario(
                id="P10-G5",
                position="any_point",
                setup=("Right after the opener, and five objections come in a "
                       "row, every first reply an acknowledgement plus one "
                       "question."),
                objection="Next Tuesday, maybe. Just email me something.",
                evidence="",      # Proof: none spoken, the email carries it
                source="Pax8 RIQ Master Framework Script 10",
            ),
        ],
        caller_company="Pax8",
        meddic=MeddicFacts(
            metrics="Forty, more or less. All small.",
            decision_criteria="A day of admin... The admin. Just the admin.",
            decision_process="Next Tuesday, maybe.",
            pain_echo="a day of admin; slammed",
        ),
        pull="M,DC,DP",
    ),
]


def get_brief(brief_id: str) -> RiqBrief:
    for b in BRIEFS:
        if b.id == brief_id:
            return b
    raise KeyError(brief_id)


def list_briefs() -> List[str]:
    return [b.id for b in BRIEFS]


# --- Employer packs --------------------------------------------------------
# The employer axis for scenario selection: a pack is the BUYER's world
# (caller company, evidence bank, whisper primer). profiles.py is the REP's
# vocabulary and stays independent of this. Insertion order here is the
# display order in the UI and in --list-briefs --pack.
# Never derive an employer label from brief.caller_company: the wl briefs
# still carry the AudienceView default.
# resolve_pack/PACK_ALIASES land here with the registry so it ships as one
# tested unit; only Phase D consumes them (see Risk 10).
PACK_LABELS: Dict[str, str] = {
    "": "AudienceView",
    "wl": "WellnessLiving",
    "pax8": "Pax8",
}

# CLI-facing names ('' is not typeable as a flag value).
PACK_ALIASES: Dict[str, str] = {"av": "", "wl": "wl", "pax8": "pax8"}


def list_packs() -> List[str]:
    """Pack ids in display order, skipping packs that have no briefs."""
    return [p for p in PACK_LABELS if any(b.pack == p for b in BRIEFS)]


def pack_label(pack: str) -> str:
    """Employer display name for a pack id. KeyError on an unknown pack."""
    return PACK_LABELS[pack]


def briefs_for_pack(pack: str) -> List[RiqBrief]:
    """The pack's briefs in bank order. KeyError on an unknown pack."""
    if pack not in PACK_LABELS:
        raise KeyError(pack)
    return [b for b in BRIEFS if b.pack == pack]


def resolve_pack(name: str) -> str:
    """CLI pack name -> internal pack id ('av' -> ''). KeyError if unknown."""
    return PACK_ALIASES[name]


# --- WellnessLiving ground truth (owner pack Evidence Bank §4, verbatim).
# State these exactly, nothing else — they are the buyer's side of the drill.

WL_FACTS = {
    "scale": "Trusted by over 10,000 gyms, yoga studios, and spas worldwide",
    "starter": ("$69 a month billed monthly, $62 billed annually. Booking for "
                "classes and appointments, the client app, the staff app, card "
                "processing, email and text notifications, one staff member, "
                "free data migration"),
    "business": ("$199 a month. Unlimited staff, rewards and loyalty, events "
                 "scheduling, email and text marketing, lead management"),
    "businesspro": "$349 a month. Adds the client app under the business's own brand",
    "enterprise": ("quoted. A parent or head-office account, a dedicated "
                   "account manager, reporting across locations, visits across "
                   "locations"),
    "switching": ("Switching Is Simple with FREE Setup and Data Migration "
                  "(memberships, passes, payment history, schedules)"),
    "training": ("free training and onboarding — a kick-off call and two "
                 "one-hour training sessions"),
    "integrations": "QuickBooks and Zapier are listed among the integrations",
    "retention": ("annual retention is about two-thirds — about a third of the "
                  "book turns over"),
    "noshow": ("no-shows run 10 to 20 percent in group classes at boutique "
               "studios without a strict cancellation window"),
}

WL_BRIDGE = ("I don't want to guess, an Account Executive can confirm that "
             "on the demo.")

WL_NOT_CLAIMABLE = ("contract length or cancellation terms; a free trial; how long "
                    "a switch takes beyond the onboarding described; any unlisted "
                    "integration; exact pricing for one specific business")

# Whisper bias for the owner pack: gym vocabulary, not SaaS-sales jargon.
# The default profile primer (pipeline/CRM/MQL) mis-hears the rep's pitch on
# W1-W6 ("boutique" -> "bootteaks", "cancellation window" -> "insulation
# window"), and the garbled text derails the LLM buyer.
WL_WHISPER_PRIMER = (
    "A cold call with the owner of a gym or fitness studio about WellnessLiving. "
    "Terms used: retention, no-shows, cancellation window, boutique, group "
    "classes, January challenge, signups, members, membership, front desk, "
    "Mindbody, WellnessLiving, ISAAC, CAASI, QuickBooks, Zapier, spreadsheet."
)

PAX8_WHISPER_PRIMER = (
    "A cold call with the owner or ops lead of an MSP about Pax8. "
    "Terms used: MSP, Tier 1 CSP, CSP, Pax8, Ingram, distributor, PSA, "
    "portals, seats, Microsoft 365, Copilot, Azure, AWS, EBITDA, "
    "Channel Development, Academy, Professional Services, billing, "
    "reconciliation, TrueIT, F1 Information Technologies, Braden, "
    "LeafTech, NexusTek, Innovative Computing Systems, Solulan."
)


def whisper_primer_for(brief: RiqBrief) -> str:
    """Transcription bias for the brief's world; '' = use the profile primer.
    Same pack dispatch as buyer_addendum."""
    if brief.pack == "wl":
        return WL_WHISPER_PRIMER
    if brief.pack == "pax8":
        return PAX8_WHISPER_PRIMER
    return ""


def buyer_addendum(brief: RiqBrief) -> str:
    """Buyer-brain addendum for the buyer system prompt: which caller claims
    are real and citable, per the owner pack's Evidence Bank rules.  Returns
    "" for every non-wl pack.  (Prompt wiring lands in a later task.)"""
    if brief.pack != "wl":
        return ""
    return (
        "WellnessLiving ground truth for this buyer (owner pack Evidence "
        "Bank):\n"
        "- The facts in this bank are company-published and REAL — the site "
        "lists plans from $69 a month — so a caller stating them is not "
        "bluffing; a caller citing a case-study number lands it \"from your "
        "own case studies\".\n"
        "- An uncited \"most owners I talk to\" cools you (they haven't "
        "called other owners).\n"
        "- \"I don't want to guess — an Account Executive can confirm that "
        "on the demo.\" is honest and you respect it (Scripts 12/15 end on "
        "it).\n"
        "- If you challenge a number's source and they answer honestly "
        "(\"industry roundups, treat it as rough\"), accept and move on "
        "(Script 14).\n"
        "- When the same no comes back a second time, a caller who takes it "
        "and leaves a clean exit played it right — don't punish the missing "
        "question."
    )

# Mock Cold Call Trainer (profile-driven SaaS BDR/SDR)

A live cold-call trainer. You speak into the mic, a skeptical buyer talks back,
and at the end you get graded against five SDR role-play criteria plus your gauged
failure modes. Every session is recorded, so you can listen back and watch the
numbers move. It's **profile-driven**: every company's persona, objections,
vocabulary, and paraphrase beats live in a profile, so the same trainer prepares
you for Procore, a generic SaaS employer, or any company you add.

```
python mock_call.py                    # default: generic_saas profile
python mock_call.py --profile procore  # the original construction role-play
python mock_call.py --list-profiles    # see what's registered
```

**Procore** is kept as one example profile; **generic_saas** (buyer "Alex", VP of
Ops) is the default; **boostsecurity**, **mentimeter**, and **levitate** (buyer
modeled on real Levitate sales calls) profiles are included as starters for live
targets. Add your other employers by copying a profile (see "Adding a company
profile" below).

Built to run the **Wed 19th** drill from the Mock Call Roleplay Playbook: *"Run three
full mock calls out loud. Do them badly — the point is reps, not polish. Note every
place you froze or filled silence."* This program notes those places for you, with
numbers.

---

## Quick start

Double-click **`run.bat`**, or from a terminal:

```powershell
cd C:\Users\Jason\Documents\Interview\mock_call_trainer
.\.venv\Scripts\python.exe mock_call.py --profile generic_saas
```

> **PowerShell note:** launchers need the `.\` prefix there — `.\llm.bat`, `.\run.bat`, `.\drill.bat` — because PowerShell does not run scripts from the current location without it. Double-clicking them in Explorer or using cmd.exe works without the prefix.

Wear headphones so the mic doesn't record the buyer's voice back into your turn.

First run downloads the transcription model (~75 MB) once, then works offline.

---

## Web UI (Dialtone)

A local browser surface over the same trainer. The CLI stays canonical:
every UI call runs the identical loop and saves the identical artifacts
(`sessions/llm/<timestamp>/` + `llm_history.csv`).

    .\.venv\Scripts\python.exe -m ui            # http://127.0.0.1:8765

- **Practice** — progress metrics from `progress.py`, recent sessions.
- **Setup** — voice/text mode, employer (brief pack) + brief, difficulty, rep profile, buyer provider.
- **Live call** — Dial / Talk / End call drive the same mic + Whisper + grading
  pipeline; text mode types lines instead. One call at a time (the mic is exclusive).
- **Reviews** — every saved full call (CLI and UI alike): scorecard, transcript,
  listen-back audio, and the untouched `report.md`.

Drills stay CLI-only for now. Storage is files today; `ui/STORE.md` documents
the Postgres seam (`MOCKCALL_STORE=postgres`, not built yet). The server binds
127.0.0.1 only — single local user, no auth.

---

## Profiles

Each profile is a `register(Profile(...))` block in `profiles.py` holding the
company-specific everything: buyer name/title, objection pools, pain cues,
high-value vocabulary, the whisper transcription primer, and the paraphrase
beats. Pick one with `--profile <name>`; `--list-profiles` shows what's loaded.

**Adding a company profile:** copy the `generic_saas` block in `profiles.py`,
rename `name`/`display`, then fill the four fields that actually matter:
`company`/`buyer_name`/`buyer_title`/`objective`, `pain_reveal`+`pain_drill_cues`
(the real pains a BDR for them would hunt), `objection_pools` (status_quo / burned /
close / close_alt), and `high_value_terms`+`whisper_primer` (the buyer's vocabulary
that makes you sound native). Sanity-check with `mock_call.py --text --profile <name>`
(no mic) so the script reads sensibly, then confirm c1 lights up on a one-line trial.

---

## What happens on a call

1. It calibrates your background noise, then you press ENTER to dial.
2. **Mike Delaney**, Sr. Project Manager at a GTA general contractor, picks up.
   He's influential, skeptical, burned by tech before, and runs every job on paper.
3. You talk. A beep means it's your turn. Stop talking for ~10 seconds and your turn ends.
4. He works through the real objection sequence: **paper for 30 years → burned by tech,
   nobody used it → brush-off at the close.** Phrasing changes every run so you can't
   memorise a script.
5. He gets warmer if you handle him well and colder if you don't. Acknowledge his
   objection and he opens up about closeout and change orders. Pitch at him and he shuts down.
6. Your objective: book the AE intro with **two specific times**. He only says yes if you
   actually offer two.

If you go silent too long he'll say *"Hello? You still there?"* — same as a real prospect.

While you talk, a HUD line keeps the grader's ledger in front of you — `[turn 3/9 ·
warmth 62% · questions 2 · objections handled 1]` — and after each of your turns a
**buyer temperature** bar shows whether the beat landed (he warms when you handle
him, cools when you pitch or freeze). The full trajectory ends up in the report.

---

## Difficulty modes

| Command | Persona |
| --- | --- |
| `mock_call.py` | **normal** — skeptical but will engage |
| `mock_call.py -d hostile` | tries to end the call in ten seconds, talks fast |
| `mock_call.py -d apathetic` | "we're fine, paper works" |
| `mock_call.py -d timepoor` | genuinely interested but standing on a job site |

---

## Pain-reveal drill

Skips the full call. Mike names a pain, you price it, ten times or three minutes.
Grades only: did a cost question come out, and how fast.

```powershell
.\.venv\Scripts\python.exe mock_call.py --drill
.\.venv\Scripts\python.exe mock_call.py --drill --text
.\.venv\Scripts\python.exe mock_call.py --drill --reps 10 --minutes 3
```

Double-click `drill.bat`. Headphones on. One ENTER starts the whole set.

FAST ≤ 3.0s, OK ≤ 6.0s, SLOW = question but late, MISS = no cost question.
Target: 10/10 FAST. Writes `sessions/<timestamp>-drill/` and `sessions/drill_history.csv`.
Does not write a full-call scorecard and does not touch `sessions/history.csv`.
Drill silence is capped at 1.5s even if you pass a larger `--silence`.

---

## Paraphrase drill

Fixes the opposite problem from every other mode. The others reward getting the right
line out fast, which is how twelve reps produced a **forty-word opener recited verbatim
in five of them**. Fast recall of a fixed sentence is exactly what "you sounded scripted"
means.

Here the idea has to survive but the wording can't repeat. Each shot is checked twice:

1. **Did the meaning survive?** Same concept checks the grader already uses, per beat.
   Reword freely, but an opener still has to admit the interruption, ask for the time and
   give him an out; the close still needs two named times; the cost beat still needs a
   consequence question.
2. **Is the wording new?** Rejected if it shares **5+ content words in a row** with
   anything already said, or **70% content-word overlap**.

```powershell
.\.venv\Scripts\python.exe mock_call.py --paraphrase                    # opener, 10 shots
.\.venv\Scripts\python.exe mock_call.py --paraphrase --beat hook
.\.venv\Scripts\python.exe mock_call.py --paraphrase --beat all --reps 14
.\.venv\Scripts\python.exe mock_call.py --paraphrase --list-beats
```

Double-click `paraphrase.bat`. Headphones on. One ENTER starts the whole set.

Verdicts: **FRESH** (banked, can't be reused), **RECITED** (shows the exact span you
reused and which prior attempt it collided with), **LOST IDEA** (new words, but the
meaning didn't survive), **FROZE**.

**The ban list is seeded from your own history.** On first run it harvests what you
actually said in every recorded rep, mapped to the matching beat, so your memorised
version is rejected on attempt one instead of sailing through. It then persists in
`sessions/paraphrase_bank.json` and grows every session, which is what makes it bite:
by the twentieth attempt the easy wordings are gone and the idea has to stand on its own.

Rejected attempts are banked too. A phrasing you reached for is one you'd reach for
again.

| Beat | What has to survive the rewording |
| --- | --- |
| `opener` | Admits the cold call, asks for the time, gives him an out, ends on a question |
| `hook` | Peer reference plus a concrete problem, no capability talk |
| `obj_paper` | Acknowledges first, uses his language, ends on a question |
| `discovery` | A construction noun plus a real probe, still no features |
| `cost` | A consequence question: money, schedule, or who absorbs it |
| `obj_burned` | Acknowledges, then gets curious about what failed without defending software |
| `close` | Two specific times |

Tune the strictness with `--max-run` and `--jaccard` if it's rejecting things that are
genuinely different. Start over with `--reset-bank`, or re-harvest from your reps with
`--reseed`.

---

## LLM mode: a live prospect (`--llm`)

The offline trainer improvises within a script; **`--llm` hands the phone to a real
language model**. The buyer is played by GLM 5.3-Flash over OpenRouter, master-prompted
with the RIQ framework (external trigger + internal signal + status-quo challenge), the
signal-selling trigger taxonomy, the objection grid, and the listening discipline — so
it plays a trained prospect: warms when you mirror and earn it, cools when you pitch
features or stack questions, objects along the grid, and hangs up when the arc completes.

```powershell
.\.venv\Scripts\python.exe mock_call.py --llm                       # seeded random brief
.\.venv\Scripts\python.exe mock_call.py --llm --brief A1            # Susie, theatre marketing
.\.venv\Scripts\python.exe mock_call.py --list-briefs               # all 28 (12 AudienceView + 6 WellnessLiving + 10 Pax8)
.\.venv\Scripts\python.exe mock_call.py --llm --text                # type instead of speak
.\.venv\Scripts\python.exe mock_call.py --llm-check                 # verify key + models
```

You get the persona brief at dial time — the same 120-second prep grid as a real
interview (R / I / Q skeleton / CTA) — then it's a live call. In voice mode the mic
is **gated**: press ENTER to dial, then press any key when you're ready to answer —
thinking time before the keypress is free, the recording starts when the mic opens
(keys typed while the buyer was speaking are discarded, so the mic never arms on a
stale keypress; `--no-ready-gate` restores realistic cold timing). An empty or null
buyer reply is treated as an API failure and falls back to the scripted buyer; if a
call still aborts, the report's verdict ends with `CRASH: <exception>` and
`transcript.json` carries the same text. WellnessLiving briefs (W1–W6) bias whisper
with gym vocabulary automatically. Grading stays fully
deterministic and RIQ-only: five criteria (permissive opener, brief-scoped hook,
challenge question, CTA, listening) plus the same leak metrics as the offline trainer.
Every LLM rep lands in `sessions/llm/<timestamp>/` (report.md + session.html) and
`llm_history.csv`, kept separate from the offline funnel.

**Setup:** put `OPENROUTER_API_KEY=<key>` in a `.env` next to `mock_call.py` (gitignored)
or in your environment; `--llm-check` confirms the key and that the configured models
exist. **Costs:** chat is ~$0.002/rep on flash-tier models (glm-5.3-flash or
deepseek-v4.1-flash — `OPENROUTER_MODEL` in `.env` picks which; DeepSeek is the
current working default); the buyer's voice uses
`deepgram/flux-tts` (~5–8¢/rep) with the Windows voice as automatic fallback.
**Privacy:** your audio stays local (whisper runs offline); your transcribed words go
to OpenRouter during the call. **Buyer brain provider:** default is OpenRouter;
set `MOCKCALL_BRAIN_PROVIDER=zai` in `.env` (or pass `--buyer-provider zai`) to run
the buyer on your Z.ai Coding Plan subscription instead — useful when a token budget
runs out or back — the buyer's voice still
comes from OpenRouter TTS. **Resilience:** if the API dies mid-call, the offline
scripted persona finishes the rep and the report is stamped FALLBACK — a rep is never
lost to the network.

---

## Drills

### RIQ prep grid (`--grid`)

The interview's first exercise, rehearsed against the clock. A **redacted brief
card** — persona, title, their world, the signal you can see — hits the screen
and a 120-second prep clock starts (the challenge hint and the external trigger
stay hidden: building R, the industry pressure, *is* the skill). You then
deliver **opener + hook + challenge question in one turn**, and a deterministic
six-element structure grade follows: permissive opener, an R term, an I term,
a challenge question, ends on a question, no capability pitch. Briefs cycle
through all 12 until you pin one with `--brief`. Works fully offline — no API
key, no network, no model download.

```powershell
.\.venv\Scripts\python.exe mock_call.py --grid                  # 3 reps, briefs cycle
.\.venv\Scripts\python.exe mock_call.py --grid --text --reps 3  # type instead of speak
.\.venv\Scripts\python.exe mock_call.py --grid --brief A1       # pin one brief
```

Prep grades FAST ≤ 60s / OK ≤ 120s / SLOW — SLOW never hard-fails a rep; the
structure grade is the pass. Every rep lands in `sessions/grid_history.csv`
(console + history, no report.md on purpose).

### Objection escalation drill (`--objection --llm`)

The offline `--objection` drill fires scripted cues. Add `--llm` and the
objections stay **the brief's real playbook objections** (local and predictable,
so you can drill the same grid deliberately), but an LLM buyer now reacts in
one in-character sentence after every answer and pushes harder each round.
Grading stays deterministic and timed: a label, a negative-reverse, or
feel/felt/found within 2 seconds — pitching capability is a MISS and cools the
buyer. If the API is down or dies mid-drill it **silently degrades to pure
local objections**: a dead network never costs a rep.

```powershell
.\.venv\Scripts\python.exe mock_call.py --objection --llm --brief A1
.\.venv\Scripts\python.exe mock_call.py --objection --llm --brief A1 --text --reps 2
```

### A/B replay (`ab_diff.py`)

Every rep writes a machine-readable `transcript.json` next to its report, so
you can replay two reps of the **same brief** side by side. Run the identical
command twice (the seed pins the objections and the script), then diff the two
session folders: criteria with an up/down arrow each, shared leak deltas, and
a beat-by-beat replay with divergent turns flagged.

```powershell
.\.venv\Scripts\python.exe mock_call.py --llm --brief A1 --seed 5   # rep A
.\.venv\Scripts\python.exe mock_call.py --llm --brief A1 --seed 5   # rep B
python ab_diff.py sessions/llm/<dirA> sessions/llm/<dirB>
```

Add `--json` to `ab_diff.py` for the whole diff as one machine-readable JSON
object — handy for handing the comparison to an LLM.

---

## WellnessLiving Owner pack

Eighteen briefs now: the 12 AudienceView personas plus six (`W1`–`W6`) built
from the **WellnessLiving Owner Objection Drill Pack** — one persona, the
owner, across six conversations that differ by *where in the call they hit*.
Each W-brief is full-RIQ (works as a full `--llm` call and as a `--grid` prep
drill) and carries **position-aware objection scenarios**: the pack's verbatim
"RIQ setup." line prints as `CALL POSITION:` before the objection lands, and
the armed case-study line prints as `Armed:` **after** you're graded — respond
first, then check the Arsenal line. The buyer brain is loaded with the pack's
Evidence Bank, so facts quoted from it read as real to the buyer, the honest
bridge is respected, and an uncited "most owners I talk to" cools them.

| Brief | Owner variant | What it trains |
| --- | --- | --- |
| `W1` — the Base Owner | Sam, single-location gym (Scripts 1, 2, 3, 11) | The full Script 1 shape (retention ≈ two-thirds, the January challenge already promoted, "who's still a member in the summer?") plus the after-opener brush-off, the between-tasks clock, and the honesty gate ("I don't take sales calls."). |
| `W2` — the Incumbent | Leo, runs Mindbody, just renewed (Scripts 5, 6) | The sore-spot play ("which part of it still leaves your team doing things by hand?") and the renewal wall ("You're a year early."). |
| `W3` — the Burn Scar + Price | Rosie, small studio, failed switch (Scripts 12, 7) | "What failed, the software or the setup?" — migration assurance after a bad past switch — and the price-math answer once pain is out ("We can't afford software. How much is this, anyway?"). |
| `W4` — the Gatekeepers | Priya, a partner/manager/front desk in the way (Scripts 8, 9, 10) | The multi-thread play after price, the manager-handles-software mid-call, and the champion ask when the front desk picks up. |
| `W5` — the Boutique Pushback | Deb, 30-person boutique studio (Scripts 13, 14 + "no problem"/"email me") | "Those gym numbers don't apply to us" — answered with honest sourcing ("industry roundups, treat it as rough"), never a bigger statistic — plus the desk-booking member base and the brush-that-isn't. |
| `W6` — the Gauntlet | Sam again, five objections chained (Script 15) | Five objections in one call, each in one breath: acknowledge, one question, their words, one clear next step. |

### Drill order (the pack's §5)

1. **Script 1 once for shape** — one full `--llm --brief W1` call, the whole
   arc on the page once.
2. **Scripts 2–14, one per sitting, both parts out loud** — play the owner
   too. The **one-second gap is the reflex clock**: let the objection land,
   then answer.
3. **Score each first line on the three flags** — acknowledged, question,
   reflex — and **no product before they answer**. (`tests/data/wellness_scripts.txt`
   pins the pack's own model first lines through the real grader, so the drill
   rule and the grader agree — including the one exception: Script 2's clean
   exit asks nothing and is still the right line.)
4. **Script 15 last, twice** — the gauntlet below with `--reps 10` (it cycles
   from the top).
5. **Then one run with no notes at all.**

```powershell
.\.venv\Scripts\python.exe mock_call.py --llm --brief W1                     # full call: the Script 1 shape
.\.venv\Scripts\python.exe mock_call.py --objection --llm --brief W6 --reps 10   # the gauntlet, twice
.\.venv\Scripts\python.exe mock_call.py --objection --llm --brief W6 --text --reps 5  # one gauntlet pass, typed
.\.venv\Scripts\python.exe mock_call.py --grid --brief W3                    # 120s prep drill against the burn scar
.\.venv\Scripts\python.exe mock_call.py --list-briefs                        # all 18 briefs, W1-W6 labeled
```

`--brief W1` runs on the existing flag — no new options. No new modules
either: the whole pack is data inside `riq_briefs.py` plus the scenario
support `objection_llm.py` and `riq_prompts.py` already had, and
`python progress.py --llm` breaks the funnel down per W-brief for free.

### Evidence Bank rules (the caller's side)

- **State the published facts exactly, nothing else**: $69 / $199 / $349 a
  month (Enterprise quoted), free setup and data migration, free training and
  onboarding, QuickBooks and Zapier listed as integrations. Never invent a
  number.
- **When you don't know, take the bridge:** *"I don't want to guess, an
  Account Executive can confirm that on the demo."* That's honest and the
  buyer respects it — Scripts 12 and 15 end on exactly that move.
- **Never "most owners I talk to."** You haven't called other owners, and the
  buyer cools when you pretend you have.

### Arsenal coverage

Every Arsenal row is reachable. Most case-study lines arm their own script's
scenario (revealed as `Armed:` after the verdict). The rows with **no script
of their own** ride as brief-level evidence in the buyer's ground truth:
*Griffins Boxing* (grew revenue 30% in year one) for the "I'm in the middle of
a class" brush-off and *Advantage Personal Training* (ISAAC churn reports,
CAASI on the front desk) for the AI-hype question — both on `W1`; *Breathe*
Hot Yoga (runs without a front desk, nearly doubled revenue) for "Honestly,
we don't have that problem." on `W5`.

---

## Pax8 MSP pack

Twenty-eight briefs total now: the 12 AudienceView personas, the 6
WellnessLiving owner briefs, plus ten MSP persona briefs (`P1`–`P10`) built
from the **Pax8 RIQ Master Framework**. Every P-brief runs full-RIQ (works in
`--llm`, `--objection --llm`, and `--grid`), automatically biases Whisper with
MSP/CSP vocabulary, sets the caller company to **Pax8**, and layers a
**MEDDIC qualification pull** on top of the five RIQ criteria: ask one MEDDIC
qualification question, one letter per question, never two (two letters
captured on a two-minute call is a good call). BANT and MEDDIC are the same
job — *"Say MEDDIC in the room."* Captured pulls print at call end in the
buyer's own words and land under the additive `qualification` key in
`transcript.json`; the RIQ scorecard and CSV schemas stay untouched.

| Brief | Persona & variant | Hook | Pull | Close / proof |
| --- | --- | --- | --- | --- |
| `P1` — Direct CSP | Dan, 8-person MSP, proud Tier 1 CSP | Margin squeeze: *"what keeps your monthly recurring revenue safe?"* | `M, DC` | Meeting — TrueIT (direct CSP, moved off manual licensing, double-digit margins) |
| `P2` — Incumbent | Marcus, 12-person MSP on Ingram | Billing drag: *"five new seats, how many portals does your team actually touch?"* | `DC` | Meeting — F1 Information Technologies (triple cloud growth, 41% sales, 22% EBITDA) |
| `P3` — Margin Skeptic | Priya, 6-person lean MSP | Margin: *"what would a marketplace have to save you a month to be worth the switch?"* | `M, I` | Meeting — Braden Business Systems (automated billing, 40% YoY, doubled in three years) |
| `P4` — Small Shop | Tom, 3-person MSP, 22 clients | AI wave: *"who is helping your clients turn AI into results, you, or the internet?"* | `M, E` | Meeting — Academy (9,000+ partner orgs) and F1 IT (41% sales increase) |
| `P5` — Email Brush-Off | Elena, ops lead, gatekeeper | Admin drag: *"how many hours a month does your team spend just reconciling vendor invoices?"* | `DC` | Scoped email — one page, no pitch inside the agreement |
| `P6` — Clock Objection | Ray, 9-person MSP, mid-project | **No hook** — the callback play | `DP` | Callback at 4:30 IS the win (no meeting close) |
| `P7` — AI Wave | Sofia, ops lead, 15-person Microsoft-heavy MSP | AI gap: *"who is helping your clients turn AI into results, you, or the internet?"* | `C, M, I` | Meeting — LeafTech (own first Copilot customer, 75% faster follow-up, ROI in 90 days) |
| `P8` — Regulated Vertical | Grace, 5-person MSP supporting clinics | Project risk: *"how does your team handle the risk question?"* | `DP, I` | Meeting — NexusTek (900-employee healthcare migration, two weeks, zero downtime, 15% productivity) |
| `P9` — Vertical Specialist | Victor, 7-person MSP, law firms, AWS + Microsoft | Margin tracking: *"how are you tracking margins across your AWS clients today?"* | `M, I` | Meeting — Innovative Computing Systems (law firms on AWS/Pax8, automated billing, 15% annual growth) |
| `P10` — The Gauntlet | Ben, 15-person MSP, 40 clients, five objections chained | Short AI lead-in (*"what the AI wave is doing to MSPs your size"*), full hook after objection 1 clears | `M, DC, DP` | Scoped email — no proof spoken, the email carries it |

### Drill order (the pack's §14)

1. **Script 1 once for shape** — one full `--llm --brief P1` call, the whole
   arc on the page once.
2. **Scripts 2–9, one per sitting, both parts out loud** — play the MSP owner
   too. Keep a **one-second reflex gap**: let the objection land, then answer.
3. **Score the three flags AND the qualification pull** — acknowledged,
   question, reflex, plus the MEDDIC pull: **every script must end with at
   least one letter captured**. (`tests/data/pax8_scripts.txt` pins all ten
   pulls through the real `qualify.py` banks.)
4. **Script 10 last, twice** — run the five-objection gauntlet twice back to
   back (`--reps 5` twice, or `--reps 10`).
5. **Then one run with no notes at all.**

### Two hard limits

- **The reflex outranks the pull.** When an objection lands, acknowledge first
  and ask one question before chasing a MEDDIC letter.
- **No capability on the first objection answer — proof lives in the close
  only.** Case studies (TrueIT, F1 IT, Braden, LeafTech, NexusTek, ICS,
  Solulan) wait until the close, after they have answered, one per call,
  matched to the persona.

### Close, Channel Development routing, bridge, and AI-challenge

- **Close & Channel Development routing:** Pax8 calls book with the **Channel
  Development team** (not an AE): *"I'd rather show you than pitch you. Fifteen
  minutes with our Channel Development team, Tuesday morning or Wednesday
  afternoon?"* That two-time meeting close applies to the seven meeting-close
  briefs (`P1`, `P2`, `P3`, `P4`, `P7`, `P8`, `P9`). By pack design, `P5` and
  `P10` close on a scoped one-page email with a next step ("no pitch inside the
  agreement" / "the email carries it"), and `P6` has **no hook** and closes on
  the callback (`riq_challenge`/`riq_listen` show FAIL on `P6` while
  `riq_cta=PASS` via the callback — the callback itself is the win).
- **Honest bridge:** *"I don't want to guess, that sounds like exactly what the
  ramp period teaches."*
- **AI-stat challenge:** if pushed on the six-in-ten small-business AI number,
  **drop the digits and keep the shape** — small businesses now treat AI as
  table stakes and almost none can prove a return yet; the gap is the point,
  the poll is only the door.

### The minute after the call

- **Log the hook answer in the notes** — his words, not a paraphrase (the
  console line and `transcript.json` echo his exact reply so the Channel
  Development handoff keeps his language).
- **Invite out the same hour.**
- **Follow-up opens with his number** — never a check-in.

```powershell
.\llm.bat --llm --brief P1                                         # full call: Script 1 shape (Dan, Tier 1 CSP)
.\llm.bat --objection --llm --brief P10 --reps 5                   # the gauntlet: five chained objections (Ben)
.\.venv\Scripts\python.exe mock_call.py --grid --brief P3          # 120s prep drill against the margin skeptic
.\.venv\Scripts\python.exe mock_call.py --list-briefs              # all 28 briefs (A1-F2, W1-W6, P1-P10)
```

---

## What it grades

**Procore's five published criteria** (their exact scoring sheet):

| Criterion | How it's measured |
| --- | --- |
| Relevant industry language | Distinct high-value construction terms you used (RFI, submittal, change order, superseded set, closeout, daily log, holdback, look-ahead…). Tells you which ones you missed. |
| Ask targeted questions | Real questions about *his* jobs. "Is this Mike?" and "can I take thirty seconds?" don't count. |
| Uncover the pain | Whether he actually named a headache in his own words, and whether you asked an implication question that made it cost something. |
| Book a follow-up | Whether you named **two specific times**, and whether he accepted. |
| Handle objections | Per objection: did you acknowledge before answering, and did you end on a question? |

**Your measured failure modes** (measured from the audio, not guessed):

| Metric | What it catches |
| --- | --- |
| Time to first word on the opener | **Freezing at hello.** Target under 1.5s. |
| Pause before answering an objection | Under 0.6s means you cut in and talked past it. Over 3s means you froze. |
| Acknowledged first (%) | Talking past objections. Target 100%. |
| Questions before your first capability claim | **Pitching before pain.** Zero is a hard fail. |
| Filler-word rate per 100 words | Filling silence out of nerves. Target under 3. |
| Longest single turn | Monologuing. Flags anything over 130 words. |
| Banned SaaS filler | Flags every use of visibility / efficiency / streamline / solution / pain points / synergy / game-changer, with the turn number. |
| Dead-air freezes | Turns where you went silent and never answered. |
| Your total talk time | How long you actually spoke (info only). |

It finishes with a verdict — *would Reena believe you could take a real call next week?* —
and the three things to fix on your next rep.

---

## Outputs

Each session writes to `sessions/<profile>/<timestamp>/`:

- **`session.wav`** — the full call, both sides, so you can listen back
- **`session.html`** — the same audio embedded in one self-contained page with a
  clickable transcript: hit `▶ from here` on any turn to hear that exact moment
  (works offline, straight from disk)
- **`report.md`** — scorecard, leak metrics, and the annotated transcript with your
  timings on every turn

A call that dies halfway (Ctrl+C, mic unplugged, crash) is **not lost**: whatever
happened is saved as a PARTIAL session — report, audio so far, and a history row —
so a fried rep still counts as evidence.

Plus one row per rep in **`sessions/history.csv`**, so you can watch the numbers move
across reps the same way you'd track a funnel. For a per-session progression of the
headline metrics (criteria/5, opener latency, ack %, filler rate, longest turn,
banned words, freezes), run `python trend.py`.

Progress views: `python progress.py --llm` breaks the LLM funnel down **per brief**
(reps, mean criteria/5, weakest criterion, difficulty mix), and `python trend.py`
now appends a trailing **`riq` column** (the LLM funnel's criteria/5, merged into
the per-session view by session id).

---

## Options

| Flag | Purpose |
| --- | --- |
| `-d, --difficulty` | `normal`, `hostile`, `apathetic`, `timepoor` |
| `--text` | Type your answers instead of speaking. Useful for a silent rehearsal or to sanity-check grading. |
| `--model` | `tiny.en`, `base.en` (default), `small.en`. Use `small.en` if it's mishearing jargon. |
| `--fast` | Quicker transcription, slightly less accurate. |
| `--silence` | Seconds of silence that end your turn (default `10.0`). Raise it if you're practising long deliberate pauses. |
| `--device` | Mic index, if the default is wrong. |
| `--list-devices` | Show available microphones. |
| `--seed` | Fix the objection phrasing for a repeatable run. |
| `--drill` | Pain-reveal only: 10 shots or 3 minutes, cost question + speed. |
| `--paraphrase` | Same idea, new wording every time. Reused phrasing is rejected. |
| `--beat` | Paraphrase target: `opener` (default), `hook`, `obj_status`, `discovery`, `cost`, `obj_burned`, `close`, `all`, or a comma-separated list (see `--list-beats` for the active profile's beats). |
| `--list-beats` | Show the paraphrase beats and exit. |
| `--max-run` | Identical content words in a row that count as reciting (default 5). |
| `--jaccard` | Content-word overlap that counts as reciting (default 0.70). |
| `--profile` | Company profile: `generic_saas` (default), `procore`, or any you add. |
| `--list-profiles` | List registered profiles and exit. |
| `--voice` | Buyer TTS voice (SAPI name, or any part of one). Default: the profile's own voice. |
| `--list-voices` | List installed Windows TTS voices and exit. |
| `--llm` | LLM buyer mode: an OpenRouter-model prospect + RIQ briefs (needs `OPENROUTER_API_KEY`). |
| `--brief` | LLM mode: persona brief id (A1..F2, W1..W6, or P1..P10); default is a seeded pick. `--list-briefs` shows all. |
| `--list-briefs` | LLM mode: list all 28 persona briefs (12 AudienceView + 6 WellnessLiving + 10 Pax8) and exit. |
| `--pack {av,wl,pax8}` | Employer pack: scope `--list-briefs` and the `--llm` default brief pick (`av`=AudienceView A1..F2, `wl`=W1..W6, `pax8`=P1..P10). Rejected with `--grid`/`--objection`. |
| `--max-turns` | LLM mode: maximum buyer replies per call (default 16). |
| `--llm-model` | LLM mode: OpenRouter chat model override (default `$OPENROUTER_MODEL`). |
| `--llm-check` | LLM mode: verify the API key and that the configured chat/TTS models exist, then exit. |
| `--no-ready-gate` | LLM mode, voice only: open the mic the instant the buyer finishes (realistic cold timing) instead of waiting for a keypress. |
| `--objection` | Objection first-15-seconds reflex drill: label, negative-reverse, or feel/felt/found within 2s. Combine with `--llm` for the escalation drill: the brief's real playbook objections plus an in-character LLM buyer that pushes harder each round. |
| `--grid` | 120-second RIQ prep-grid drill: cold brief card -> build opener/hook/challenge in one turn -> graded six-element structure. Works fully offline. |
| `--star` | STAR story drill: each answer needs a number + a full situation/task/action/result arc, ~60s. |
| `--narrative` | Career-narrative drill: why sales / why this company / the 2018-2023 gap answer. |
| `--reseed` | Re-harvest the paraphrase ban list from past session reports. |
| `--reset-bank` | Wipe the paraphrase ban list and start over. |
| `--reps` | Shot count (default 10). Used by `--drill` and `--paraphrase`. |
| `--minutes` | Time budget in minutes (default 3). Used by `--drill` and `--paraphrase`. |

---

## Suggested drill (the Wed 19th plan)

```powershell
.\.venv\Scripts\python.exe mock_call.py -d normal      # rep 1 - just get through it
.\.venv\Scripts\python.exe mock_call.py -d apathetic   # rep 2 - he won't give you pain
.\.venv\Scripts\python.exe mock_call.py -d hostile     # rep 3 - ten seconds to survive
```

Then open `sessions/history.csv` and look at three numbers: time to first word,
acknowledged-first percentage, and whether you offered two times. Those are the three
that decide Friday.

---

## Self-test

Verifies the whole speech path (Windows TTS → transcription → grader) without a human:

```powershell
.\.venv\Scripts\python.exe tests\test_pipeline.py
```

`tests/good_call.txt` and `tests/weak_call.txt` are Procore (construction) reference
transcripts — piping them into `--text --profile procore` should score 5/5 and 0/5:

```powershell
Get-Content .\tests\good_call.txt | .\.venv\Scripts\python.exe mock_call.py --text --profile procore
Get-Content .\tests\weak_call.txt | .\.venv\Scripts\python.exe mock_call.py --text --profile procore
```

---

## Files

| File | Purpose |
| --- | --- |
| `mock_call.py` | Call loop, mic capture and timing, transcription, session recording |
| `profiles.py` | Per-company profiles (`generic_saas` default, `procore` example) + the `Profile`/`Beat` model |
| `persona.py` | Procore's original construction builder + legacy constant aliases |
| `grader.py` | Rubric scoring, vocabulary and filler banks, report rendering, drill graders |
| `drill.py` | Pain-reveal drill loop (cost question + speed only) |
| `paraphrase.py` | Paraphrase drill: beats, novelty scoring, the persisted ban list |
| `objection.py` | Objection first-15s reflex drill |
| `objection_llm.py` | The `--objection --llm` escalation drill: the brief's playbook objections + a one-sentence LLM buyer reaction per round, timed reflex grading |
| `star.py` | STAR story drill |
| `narrative.py` | Career-narrative + gap-answer drill |
| `regrade.py` | Re-score saved sessions with the current grader (profile-aware) |
| `trend.py` | Cross-session progress view of history.csv (optional `--profile`) |
| `listenback.py` | Renders the single-file `session.html` listen-back player |
| `riq_briefs.py` | The 28 RIQ persona briefs (12 AudienceView + 6 WellnessLiving + 10 Pax8), `MeddicFacts`, and `ObjectionScenario` |
| `qualify.py` | MEDDIC pull-question banks, two-sided pull capture (`pull_captured`), Pax8 ground-truth constants, and the Pax8 buyer-brain addendum |
| `riq_prompts.py` | The RIQ master prompt template for the LLM buyer (pure builders) |
| `riq_grade.py` | Deterministic RIQ scoring + `llm_history.csv` |
| `riq_grid.py` | The `--grid` 120-second RIQ prep-grid drill: redacted brief card -> one-turn opener/hook/challenge -> six-element structure grade |
| `openrouter_client.py` | Stdlib OpenRouter client (chat + TTS + model lists, injectable transport) |
| `dotenvlite.py` | Tiny `.env` loader: reads the `.env` next to `mock_call.py` into the environment (real environment variables always win) |
| `llm_call.py` | The `--llm` call loop (LLM buyer, TTS, scripted fallback, crash-safe persist) |
| `ab_diff.py` | A/B replay diff between two sessions' `transcript.json` files (criteria arrows, leak deltas, divergent turns; `--json` for machines) |
| `llm.bat` | Double-click LLM-mode launcher |
| `run.bat` | Double-click launcher |
| `drill.bat` | Double-click pain-reveal drill |
| `paraphrase.bat` | Double-click paraphrase drill |
| `objection.bat` / `star.bat` / `narrative.bat` | Double-click launchers for the new drills |
| `sessions/` | Recordings, reports, history.csv (per-profile rows), drill/star/objection/narrative history |

Set `MOCKCALL_SESSIONS` to redirect all output somewhere else. The CLI tests use it so
they can't append fake rows to your real history or drop junk folders next to your reps.

No API keys and no internet needed after the first model download. Grading is fully
deterministic, so the same call always scores the same and reps are comparable.

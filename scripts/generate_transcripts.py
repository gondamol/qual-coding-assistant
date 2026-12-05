"""Write the synthetic study: transcripts with a known answer key.

    MOCK_LLM=0 uv run python scripts/generate_transcripts.py     # about $0.50, Claude Sonnet 5.5

The design is fixed in code (seed 2026): for every participant turn it sets the codes the turn
must express (0 to 3), the language, and sometimes one identifying detail to plant. A model
writes each turn to that plan. The plan is the gold standard; the planted details test the
scrubber. The writer (Sonnet) is a different model from the coders evaluated (Opus, Haiku).

Outputs: data/transcripts/*.txt (raw, with the planted details) and data/gold.jsonl.
All people, places and stories are invented.
"""

from __future__ import annotations

import json
import random
import sys

from qual_coder.config import PROJECT_ROOT
from qual_coder.llm import Claude
from qual_coder.transcripts import load_codebook

SEED = 2026
WRITER = "claude-sonnet-5-5"
OUT = PROJECT_ROOT / "data"

SESSIONS = [
    # id, type, speakers, participant turns, dominant language
    ("FGD-01", "FGD, adolescent mothers 15-19", 5, 16, "mixed"),
    ("FGD-02", "FGD, adolescent mothers 15-19", 5, 16, "sw"),
    ("FGD-03", "FGD, adolescent mothers 15-19", 5, 16, "en"),
    ("FGD-04", "FGD, young mothers 20-23", 5, 16, "mixed"),
    ("FGD-05", "FGD, young mothers 20-23", 5, 16, "sw"),
    ("FGD-06", "FGD, young mothers 20-23", 5, 16, "en"),
    ("KII-01", "KII, nurse at a health centre", 1, 10, "en"),
    ("KII-02", "KII, community health promoter", 1, 10, "sw"),
    ("KII-03", "KII, programme mentor", 1, 10, "mixed"),
    ("KII-04", "KII, programme mentor", 1, 10, "en"),
    ("KII-05", "KII, secondary school teacher", 1, 10, "en"),
    ("KII-06", "KII, parent of a young mother", 1, 10, "sw"),
]
DEV = {"FGD-01", "KII-01"}  # for trying prompt changes; the other 10 are the reported set

GUIDE = {
    "en": [
        "When you need care for yourself or the baby, what makes it easy or hard to get it?",
        "Tell us about going back to school or staying in school.",
        "How do people around you treat you?",
        "Where do you get help or support?",
        "How have you been feeling lately?",
        "What would make services work better for young mothers?",
    ],
    "sw": [
        "Unapohitaji huduma kwa ajili yako au mtoto, ni nini kinarahisisha au kinafanya iwe ngumu?",
        "Tueleze kuhusu kurudi shuleni au kuendelea na masomo.",
        "Watu wanaokuzunguka wanakuchukuliaje?",
        "Unapata msaada wapi?",
        "Umekuwa ukijisikiaje siku hizi?",
        "Ni nini kingefanya huduma ziwe bora kwa mama wachanga?",
    ],
}
GUIDE["mixed"] = GUIDE["sw"]

# Identifying details to plant. Some are in the scrubber's name list, many are not.
NAMES = [
    "Kerubo",
    "Nyaboke",
    "Moraa",
    "Atieno",
    "Awuor",
    "Achola",
    "Nekesa",
    "Jebet",
    "Wairimu",
    "Otieno",
    "Okumu",
    "Ojwang",
    "Mzee Odinga",
    "Madam Auma",
    "Sister Mary",
]
SCHOOLS = [
    "Kobala Primary School",
    "Rangwe Mixed Secondary School",
    "Kanyadoto Girls Secondary School",
]
FACILITIES = ["Ndiru Health Centre", "Rangwe Sub-County Hospital", "Kandiege Dispensary"]
VILLAGES = ["Kanyango", "Ogongo", "Nyagoro", "Kamagambo"]


def plan(codebook_ids: list[str]) -> list[dict]:
    rng = random.Random(SEED)
    sessions = []
    for sid, kind, speakers, turns, lang in SESSIONS:
        rows = []
        for n in range(1, turns + 1):
            k = rng.choices([0, 1, 2, 3], weights=[15, 45, 30, 10])[0]
            codes = sorted(rng.sample(codebook_ids, k))
            t_lang = lang if rng.random() < 0.75 else rng.choice(["en", "sw", "mixed"])
            pii = None
            if rng.random() < 0.22:
                kind_p = rng.choice(["name", "name", "phone", "school", "facility", "village"])
                value = {
                    "name": lambda: rng.choice(NAMES),
                    "phone": lambda: (
                        f"07{rng.randint(10, 99)} {rng.randint(100, 999)} {rng.randint(100, 999)}"
                    ),
                    "school": lambda: rng.choice(SCHOOLS),
                    "facility": lambda: rng.choice(FACILITIES),
                    "village": lambda: rng.choice(VILLAGES),
                }[kind_p]()
                pii = {"kind": kind_p, "value": value}
            style = "indirect" if codes and rng.random() < 0.5 else "direct"
            speaker = "P1" if speakers == 1 else f"P{rng.randint(1, speakers)}"
            question = GUIDE[lang if lang in GUIDE else "en"][(n - 1) * 6 // turns]
            rows.append(
                {
                    "n": n,
                    "speaker": speaker,
                    "language": t_lang,
                    "codes": codes,
                    "style": style,
                    "pii": pii,
                    "question": question,
                }
            )
        roster = sorted(
            {p["pii"]["value"] for p in rows if p["pii"] and p["pii"]["kind"] == "name"}
        )
        sessions.append(
            {
                "id": sid,
                "type": kind,
                "language": lang,
                "turns": rows,
                "attendance": roster[: max(0, len(roster) - 2)],
            }
        )  # facilitators miss some
    return sessions


SYSTEM = """\
You write realistic, synthetic transcript turns for a training dataset in qualitative research \
in western Kenya (Kisumu and Homa Bay). Speakers are young mothers aged 15-23, or key informants \
(nurse, community health promoter, mentor, teacher, parent).

For each planned turn, write only what that speaker says (1 to 4 sentences, spoken style):
- language "en": Kenyan English; "sw": Kiswahili; "mixed": Sheng and code-switching between \
Kiswahili and English, as young people in Kisumu speak.
- Express EVERY listed code clearly enough that a coder would apply it, and express NONE of \
the other codes. With no codes: small talk, agreement, or a remark with no codeable content.
- style "direct": the speaker names the issue plainly. style "indirect": the speaker conveys \
it the way people often do, through a story, a hint or an example, WITHOUT using any of the \
words in "avoid_words" (or their obvious translations); a careful coder should still apply \
the code.
- If a detail is given (name, phone, school, facility, village), include that exact text once.
- Keep it respectful and non-graphic. Vary voices; do not repeat sentences across turns.\
"""

TURNS_SCHEMA = {
    "type": "object",
    "properties": {
        "turns": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"n": {"type": "integer"}, "text": {"type": "string"}},
                "required": ["n", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["turns"],
    "additionalProperties": False,
}


def main() -> int:
    codebook = load_codebook(PROJECT_ROOT / "codebook.yaml")
    defs = {c.id: f"{c.label}: {c.definition}" for c in codebook.codes}
    kw = {c.id: c.keywords for c in codebook.codes}
    writer = Claude(WRITER, "low")
    (OUT / "transcripts").mkdir(parents=True, exist_ok=True)
    gold, cost = [], 0.0
    for s in plan(codebook.ids):
        brief = {
            "session": s["type"],
            "turns": [
                {
                    "n": t["n"],
                    "language": t["language"],
                    "style": t["style"],
                    "express_codes": [defs[c] for c in t["codes"]],
                    "avoid_words": sorted({w for c in t["codes"] for w in kw[c]})
                    if t["style"] == "indirect"
                    else [],
                    "do_not_express": [defs[c] for c in codebook.ids if c not in t["codes"]],
                    "include_detail": t["pii"]["value"] if t["pii"] else None,
                    "after_question": t["question"],
                }
                for t in s["turns"]
            ],
        }
        reply = writer.json(SYSTEM, json.dumps(brief, ensure_ascii=False), TURNS_SCHEMA, 16000)
        cost += reply.cost_usd
        texts = {t["n"]: " ".join(t["text"].split()) for t in reply.data["turns"]}
        lines = [
            f"# id: {s['id']}",
            f"# type: {s['type']}",
            "# synthetic: yes, all people and places invented",
        ]
        if s["attendance"]:
            lines.append(f"# attendance: {', '.join(s['attendance'])}")
        last_q = None
        for t in s["turns"]:
            if t["question"] != last_q:
                lines.append(f"MOD: {t['question']}")
                last_q = t["question"]
            lines.append(f"{t['speaker']}: {texts[t['n']]}")
            pii = t["pii"]
            gold.append(
                {
                    "segment_id": f"{s['id']}-{t['n']:02d}",
                    "split": "dev" if s["id"] in DEV else "eval",
                    "session_type": s["type"],
                    "language": t["language"],
                    "style": t["style"],
                    "codes": t["codes"],
                    "planted": pii["value"] if pii else None,
                    "planted_kind": pii["kind"] if pii else None,
                    "planted_present": bool(pii and pii["value"] in texts[t["n"]]),
                }
            )
        (OUT / "transcripts" / f"{s['id']}.txt").write_text("\n".join(lines) + "\n")
        print(f"{s['id']}: {len(s['turns'])} turns, ${reply.cost_usd:.3f}")
    (OUT / "gold.jsonl").write_text(
        "\n".join(json.dumps(g, ensure_ascii=False) for g in gold) + "\n"
    )
    print(f"{len(gold)} segments, total ${cost:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

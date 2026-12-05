"""A held-out test for the scrubber: new sentences with identifiers it has never seen.

    MOCK_LLM=0 uv run python scripts/generate_pii_holdout.py          # set 1, about $0.03
    MOCK_LLM=0 uv run python scripts/generate_pii_holdout.py --set2   # set 2 (frozen scrubber)

The scrubber's v2 rules were added after looking at what it missed on the reported
transcripts, so scoring it on those transcripts again would flatter it. These sentences use
names, villages, schools and facilities from lists used nowhere else in the project.
Writes data/pii_holdout.jsonl: {text, planted, kind, language}.
"""

from __future__ import annotations

import json
import random
import sys

from qual_coder.config import PROJECT_ROOT
from qual_coder.llm import Claude

NAMES = [
    "Kwamboka",
    "Bochere",
    "Anyona",
    "Akello",
    "Nyanchama",
    "Chelagat",
    "Wamaitha",
    "Ondiek",
    "Oloo",
    "Ogola",
    "Kemunto",
    "Nasimiyu",
    "Mukami",
    "Gesare",
    "Obiero",
]
VILLAGES = ["Kowuor", "Nyakwere", "Kotieno", "Ombeyi", "Kadel", "Wath Orego", "Rakwaro"]
SCHOOLS = ["Nyalenda Mixed Day School", "Ombeyi Girls High School", "Kadel Primary School"]
FACILITIES = [
    "Kombewa Health Centre",
    "Nyakach Sub-County Hospital",
    "Rakwaro dispensary",
    "Gita clinic",
]
SYSTEM = """\
Write one or two sentences that a young mother or a key informant in western Kenya might say \
in a focus group, in the given language ("en" Kenyan English, "sw" Kiswahili, "mixed" Sheng \
and code-switching). Include the given detail exactly as written, once, in a natural place: \
it might be a self-introduction, a mention of a friend, nurse or mentor, a place, a school, a \
clinic or a phone number. Vary sentence structure across items.\
"""
SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"i": {"type": "integer"}, "text": {"type": "string"}},
                "required": ["i", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


# Second held-out set, written after the scrubber was frozen: new names and places again.
SET2 = {
    "names": [
        "Adoyo",
        "Nyakio",
        "Kwamboka Moraa",
        "Chepkemoi",
        "Ododa",
        "Atambo",
        "Nyaguthii",
        "Owiti",
        "Akumu",
        "Mogaka",
        "Wanza",
        "Kadogo",
        "Obonyo",
        "Ayuma",
        "Langat",
    ],
    "villages": ["Kogelo", "Nyangoma", "Asembo", "Kanyamwa", "Got Agulu", "Sindo", "Kendu"],
    "schools": [
        "Ringa Boys High School",
        "Ogande Girls Secondary School",
        "Kodiere Primary School",
    ],
    "facilities": [
        "Ober Health Centre",
        "Tabaka Mission Hospital",
        "Kanyasa dispensary",
        "Kosele clinic",
    ],
}


def main() -> int:
    second = "--set2" in sys.argv
    global NAMES, VILLAGES, SCHOOLS, FACILITIES
    if second:
        NAMES, VILLAGES = SET2["names"], SET2["villages"]
        SCHOOLS, FACILITIES = SET2["schools"], SET2["facilities"]
    rng = random.Random(11 if second else 7)
    plan = []
    for i in range(60):
        kind = rng.choice(["name", "name", "name", "village", "school", "facility", "phone"])
        value = {
            "name": lambda: rng.choice(NAMES),
            "village": lambda: rng.choice(VILLAGES),
            "school": lambda: rng.choice(SCHOOLS),
            "facility": lambda: rng.choice(FACILITIES),
            "phone": lambda: (
                f"+254 7{rng.randint(10, 99)} {rng.randint(100, 999)} {rng.randint(100, 999)}"
            ),
        }[kind]()
        plan.append(
            {"i": i, "kind": kind, "detail": value, "language": rng.choice(["en", "sw", "mixed"])}
        )
    reply = Claude("claude-sonnet-5-5", "low").json(
        SYSTEM,
        json.dumps([{k: p[k] for k in ("i", "detail", "language")} for p in plan]),
        SCHEMA,
        8000,
    )
    texts = {x["i"]: x["text"] for x in reply.data["items"]}
    rows = [
        {
            "text": texts[p["i"]],
            "planted": p["detail"],
            "kind": p["kind"],
            "language": p["language"],
        }
        for p in plan
        if p["i"] in texts and p["detail"] in texts[p["i"]]
    ]
    path = PROJECT_ROOT / "data" / ("pii_holdout2.jsonl" if second else "pii_holdout.jsonl")
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    print(f"wrote {len(rows)} sentences (${reply.cost_usd:.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

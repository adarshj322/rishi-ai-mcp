"""Extract BaziQA contest questions into the public-exam screen format.

Upstream: https://github.com/ChenJiangxi/BaziQA (MIT License).
Only years whose metadata `answer_source` is `official` are emitted;
secondary-source years are excluded so a repost key cannot silently
corrupt the score. This is a Chinese BaZi design analogue, not Vedic data.
"""

import json
import pathlib
import urllib.request

BASE = "https://raw.githubusercontent.com/ChenJiangxi/BaziQA/main/data"
YEARS = (2022, 2023, 2024, 2025, 2026)
OUT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "evals" / "zero-human" / "public_exam" / "baziqa_official.jsonl"
)


def parse_options(raw_options):
    options = {}
    for opt in raw_options:
        if not isinstance(opt, str) or "." not in opt:
            continue
        letter, text = opt.split(".", 1)
        letter = letter.strip().upper()
        if letter in "ABCDE" and letter not in options:
            options[letter] = text.strip()
    return options


def extract_year(year):
    url = f"{BASE}/contest8_{year}.json"
    with urllib.request.urlopen(url, timeout=60) as response:
        data = json.load(response)
    meta, persons = data[0], data[1:]
    if meta.get("answer_source") != "official":
        return []
    rows = []
    for person in persons:
        method = ((person.get("setter") or {}).get("method") or "unspecified")
        for q in person.get("questions", []):
            options = parse_options(q.get("options") or [])
            answer = q.get("answer")
            if not options or answer not in options:
                continue
            rows.append(
                {
                    "id": q["question_id"],
                    "question": q["question"],
                    "options": options,
                    "answer": answer,
                    "source": f"BaziQA contest8_{year} (official)",
                    "method": method,
                }
            )
    return rows


def main():
    rows = []
    for year in YEARS:
        rows.extend(extract_year(year))
    OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()

"""Verify the CUET 2026 corpus with an independent OCR pass.

Re-OCRs every saved page image with `gemini-4-argon` and compares question
stems and option order to `cuet_2026.jsonl`. Differences are reported, not
silently merged; the corpus is only changed after inspecting an option-order
mismatch.
"""

import json
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))

from extract_cuet import FIRST_ID, OCR_DIR, PAGES, _client, ocr_page  # noqa: E402

OUT_DIR = HERE / "evals" / "zero-human" / "public_exam"
CACHE = OUT_DIR / "cuet_2026_ocr_gemini"
CORPUS = OUT_DIR / "cuet_2026.jsonl"
MODEL = "gemini-4-argon"


def normalize(text):
    text = re.sub(r"\s+", " ", str(text))
    text = re.sub(r"[\u0964.\-–—:;,\"'“”‘’()]", "", text)
    return text.strip().lower()


def stem_only(text):
    # Some first-pass stems duplicated option labels; compare the stem before them.
    return re.split(r"\sA\.\s", str(text), maxsplit=1)[0]


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    client = _client()
    rows = {
        int(json.loads(line)["id"]) - FIRST_ID + 1: json.loads(line)
        for line in CORPUS.read_text(encoding="utf-8").splitlines()
    }
    observed = {}
    for page in PAGES:
        cache = CACHE / f"page-{page}.json"
        image = OCR_DIR / f"page-{page}.jpg"
        if cache.exists():
            page_rows = json.loads(cache.read_text(encoding="utf-8"))
        else:
            page_rows = None
            for attempt in range(3):
                try:
                    page_rows = ocr_page(client, image.read_bytes(), MODEL)
                    break
                except Exception as exc:
                    print(f"page {page} attempt {attempt + 1}: {exc}", flush=True)
                    time.sleep(2)
            if page_rows is None:
                continue
            cache.write_text(json.dumps(page_rows, ensure_ascii=False, indent=1), encoding="utf-8")
        for row in page_rows:
            number = int(row.get("number", 0))
            if 1 <= number <= 75:
                observed[number] = row
        print(f"page {page}: {len(observed)} seen", flush=True)

    report = []
    for number, expected in rows.items():
        found = observed.get(number)
        if found is None:
            report.append({"number": number, "stem": "missing", "options": "missing"})
            continue
        stem_ok = normalize(stem_only(expected["question"])) == normalize(stem_only(found.get("question", "")))
        options = [str(o).strip() for o in found.get("options", [])]
        options_ok = [normalize(o) for o in options] == [normalize(o) for o in expected["options"].values()]
        report.append({
            "number": number,
            "stem": "ok" if stem_ok else "diff",
            "options": "ok" if options_ok else "diff",
            "corpus_stem": expected["question"][:160],
            "ocr_stem": str(found.get("question", ""))[:160],
            "corpus_options": list(expected["options"].values()),
            "ocr_options": options,
        })

    stem_ok = sum(1 for r in report if r["stem"] == "ok")
    options_ok = sum(1 for r in report if r["options"] == "ok")
    payload = {
        "model": MODEL,
        "questions": len(report),
        "stem_ok": stem_ok,
        "options_ok": options_ok,
        "details": report,
    }
    (OUT_DIR / "cuet_2026_verification.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    lines = [
        "# CUET 2026 OCR verification — 2026-12-13",
        "",
        f"Independent OCR pass: `{MODEL}` over all saved page images.",
        "",
        f"- Questions compared: **{len(report)}**",
        f"- Stem matches: **{stem_ok}/{len(report)}**",
        f"- Option-order matches: **{options_ok}/{len(report)}**",
        "",
        "| Q | Stem | Options |",
        "|---|---|---|",
    ]
    for row in report:
        if row["stem"] != "ok" or row["options"] != "ok":
            lines.append(f"| {row['number']} | {row['stem']} | {row['options']} |")
    lines += [
        "",
        "Formatting-only differences are expected. Option-order differences are",
        "semantic and must be resolved against the page image before scoring.",
        "",
    ]
    (OUT_DIR / "VERIFICATION.md").write_text("\n".join(lines), encoding="utf-8")
    print(OUT_DIR / "VERIFICATION.md")
    print(f"stem_ok={stem_ok}/{len(report)} options_ok={options_ok}/{len(report)}")


if __name__ == "__main__":
    main()

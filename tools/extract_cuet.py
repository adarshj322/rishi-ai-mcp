"""Extract CUET PG 2026 Jyotish-Falit (ACQP11) into the public-exam format.

The NTA paper is image-based Sanskrit; the text layer carries only option IDs.
This script downloads the AglaSem page images, OCRs them with a vision model,
and joins the transcribed options to the official NTA key by the paper's
sequential question IDs (43244915989..43244916063).

Requires OPENCODE_GO_API_KEY. Output is a draft: spot-check before scoring.
"""

import base64
import json
import os
import pathlib
import re
import time
import urllib.request

import pymupdf
from openai import OpenAI

DOC_ID = "c4200ece-844e-11f1-ab8e-0aa932765c8b"
PAGE_URL = f"https://cdn.aglasem.com/aglasem-doc/{DOC_ID}/{{page}}.jpg"
KEY_URL = (
    "https://cdnbbsr.s3waas.gov.in/s388a839f2f6f1427879fc33ee4acf4f66/"
    "uploads/2026/04/202604242100590657.pdf"
)
FIRST_ID = 43244915989
PAGES = range(2, 33)
HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / "evals" / "zero-human" / "public_exam" / "cuet_2026.jsonl"
OCR_DIR = HERE / "evals" / "zero-human" / "public_exam" / "cuet_2026_ocr"
MODEL = "muse-ember-1.1-free"
FALLBACK_MODEL = "gemini-4-argon"
PROMPT = (
    "List every question visible on this exam page. Return JSON only: "
    '[{"number":1,"question":"...","options":["...","...","...","..."]}]. '
    "Preserve Devanagari exactly. If a question continues from the previous page, "
    "include it with its number."
)


def _client():
    return OpenAI(
        base_url="https://opencode.ai/inference/go/openai/v1",
        api_key=os.environ["OPENCODE_GO_API_KEY"],
        default_headers={"x-opencode-session": "rishi-cuet-" + os.urandom(6).hex()},
    )


def _download(url, path):
    if path.exists():
        return path.read_bytes()
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    path.write_bytes(data)
    return data


def _json_block(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
    start = text.find("[")
    if start == -1:
        raise ValueError("no JSON array")
    return json.loads(text[start:])


def ocr_page(client, image_bytes, model=MODEL):
    encoded = base64.b64encode(image_bytes).decode()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {
                "url": "data:image/jpeg;base64," + encoded,
            }},
        ]}],
        temperature=0,
        max_tokens=4000,
    )
    return _json_block(response.choices[0].message.content or "")


def parse_key(pdf_path):
    doc = pymupdf.open(pdf_path)
    text = "".join(page.get_text() for page in doc)
    pairs = re.findall(r"(\d{11})\s+(\d)", text)
    key = {question_id: "ABCD"[int(option) - 1] for question_id, option in pairs}
    if len(key) != 75:
        raise ValueError(f"expected 75 key rows, got {len(key)}")
    return key


def main():
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    client = _client()
    questions = {}
    for page in PAGES:
        cache = OCR_DIR / f"page-{page}.json"
        image_path = OCR_DIR / f"page-{page}.jpg"
        image = _download(PAGE_URL.format(page=page), image_path)
        if cache.exists():
            rows = json.loads(cache.read_text(encoding="utf-8"))
        else:
            rows = None
            for model in (MODEL, FALLBACK_MODEL):
                for attempt in range(2):
                    try:
                        rows = ocr_page(client, image, model)
                        break
                    except Exception as exc:
                        print(f"page {page} {model} attempt {attempt + 1} failed: {exc}", flush=True)
                        time.sleep(2)
                if rows is not None:
                    break
            if rows is None:
                continue
            cache.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        for row in rows:
            number = int(row.get("number", 0))
            options = [str(o).strip() for o in row.get("options", []) if str(o).strip()]
            if 1 <= number <= 75 and len(options) == 4:
                questions[number] = {
                    "question": str(row.get("question", "")).strip(),
                    "options": options,
                }
        print(f"page {page}: {len(questions)} questions so far", flush=True)

    key_pdf = OCR_DIR / "answer-key.pdf"
    _download(KEY_URL, key_pdf)
    key = parse_key(key_pdf)

    rows = []
    for number in range(1, 76):
        item = questions.get(number)
        question_id = str(FIRST_ID + number - 1)
        if item is None or question_id not in key:
            continue
        rows.append({
            "id": question_id,
            "question": item["question"],
            "options": {letter: text for letter, text in zip("ABCD", item["options"], strict=False)},
            "answer": key[question_id],
            "source": "CUET PG 2026 ACQP11 (official key)",
        })
    if len(rows) != 75:
        raise ValueError(f"expected 75 questions, got {len(rows)}")
    OUT.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()

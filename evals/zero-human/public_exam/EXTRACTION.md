# A3 extraction — BaziQA contest questions to the screen format

Downloads `contest8_*.json` from ChenJiangxi/BaziQA (MIT) and emits
`baziqa_official.jsonl`: only years whose `answer_source` is `official`.
Options arrive as `"A. text"` strings and are split into the letter map the
screen expects. The source is Chinese BaZi (plus Zi Wei/Qi Men) — a design
analogue, not Vedic content.

    python tools/extract_baziqa.py

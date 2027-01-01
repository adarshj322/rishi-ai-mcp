# Chart image input — evidence packet, routing, and readback

Use this file when the user attaches a Vedic chart image (a full traditional
report page or any crop/page of one). The host model reads the image; RishiAI
never receives image bytes. Extract exactly what is visible into one
**Chart Evidence Packet** per chart, validate it with
`validate_chart_evidence`, and only then interpret.

## Chart Evidence Packet schema

```json
{
  "schema_version": "1.0",
  "images": [
    {"index": 1, "kind": "full_report | chart_only | supporting_table | varga_sheet | unknown", "chart_id": "optional same-chart id"}
  ],
  "birth": {
    "date": "YYYY-MM-DD or absent",
    "time": "HH:MM[:SS] or absent",
    "place": "printed place text or absent",
    "latitude": 0.0,
    "longitude": 0.0,
    "timezone": "IANA name or absent",
    "source": {"<field>": "image | user"}
  },
  "ayanamsha": {"variant": "lahiri | ...", "raw_text": "printed label", "status": "read | uncertain | missing"},
  "lagna": {"sign": "Aries", "degree": "DD-MM-SS or decimal", "nakshatra": "...", "pada": 1, "status": "read"},
  "planets": {
    "<Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu (abbreviations Su/Mo/Ma/Me/Ju/Ve/Sa/Ra/Ke accepted)>": {
      "sign": "Aries", "degree": "DD-MM-SS or decimal",
      "nakshatra": "...", "pada": 1, "retrograde": false, "status": "read"
    }
  },
  "charts": {
    "d1": {"layout": "north_indian | south_indian | unknown",
           "houses": [{"house": 1, "sign": "Aries", "planets": ["Sun"]}]},
    "d9": {"layout": "north_indian | south_indian | unknown",
           "houses": [{"house": 1, "sign": "Aries", "planets": ["Sun"]}]}
  },
  "dashas": {
    "vimshottari": [
      {"level": 1, "lord": "Venus", "start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}
    ]
  },
  "supporting_tables": {"ashtakavarga": {}, "chalit": {}, "shadbala": {}},
  "extraction_notes": ["illegible or cropped item, if any"]
}
```

- One packet per chart. Merge pages from the same chart into it; never combine
  clearly different charts.
- Every field carries or inherits a status: `read`, `uncertain`, or `missing`.
  Redacted fields stay missing — **never transcribe redacted** values from
  inference, and never recover a hidden place, date, or time.
- Normalize abbreviations and `DD-MM-SS` degree strings deterministically.
  Keep the raw printed text where parsing is uncertain; **never fill missing**
  degrees, houses, dasha dates, strengths, or birth inputs by guessing.
- Outer planets (Uranus, Neptune, Pluto, Chiron) may appear in the packet but
  are ignored for Jyotish interpretation.

## Routing after validation

Call `validate_chart_evidence(packet)` before any astrological statement.

- **Birth-details path.** Only when `capabilities.birth_cast` is true may the
  skill use the existing deterministic pipeline: call `cast_vedic_chart` (and
  the normal walk) with the complete inputs. The cast is the calculation
  authority; the image is a readback/cross-check. If timezone or coordinates
  are missing, ask one short question; merge any answer into `birth` with
  `source: "user"` for that field, validate again, then cast. Never guess a
  location or timezone from a place name.
- **Unsupported or ambiguous ayanamsha.** If the printed ayanamsha is
  unsupported or ambiguous, `birth_cast` is false. Ask the user to disambiguate
  an ambiguous label, or continue in image-evidence mode with an explicit
  warning. Never silently cast with Lahiri.
- **Image-evidence path.** Otherwise interpret from the normalized packet only,
  subject to `capabilities` and issues. Fatal issues stop the reading: state
  what could not be read and ask for a clearer image or birth details.
  Warnings permit a limited reading with affected fields flagged/withheld.
  Pages with no shared `chart_id` produce an identity-unverified warning;
  contradictory overlapping facts are fatal. A packet with no lagna is valid
  with reduced capabilities: no lagna-, house-, or ascendant-dependent claims
  (sign-level planetary themes only).

## Chart readback

Before interpreting in image-evidence mode, print a compact **Chart readback**:
Lagna and ayanamsha (or "unavailable"), the grahas with sign/degree actually
read, which sections (charts, dashas, supporting tables) were present per page,
and every missing/uncertain section. If a central field is uncertain or
conflicting, ask the user to confirm or correct it before proceeding.

Capability gates (never exceed what the packet shows):

- `charts.d1` with signs/houses only → sign/house-level claims only.
- Degrees present → degree- and nakshatra/pada-dependent claims are possible
  only for fields that validate.
- Dasha claims only from a validated `dashas.vimshottari` table; never derive
  a dasha timeline from degrees alone in image mode.
- Shadbala, Ashtakavarga, Chalit, and varga claims only from the corresponding
  validated tables/diagrams. Missing tables mean unavailable, not zero.

## Grounds and provenance

R1 grounds cite normalized evidence paths (e.g. `evidence.planets.Sun.sign`,
`evidence.charts.d1.houses[0]`) and the grounds appendix prints those values.
Absent fields are withheld or tagged UNSUPPORTED. R4/R5 and the R6 artifacts
are unchanged.

Print **image-derived provenance**, never an engine-cast claim, for
image-evidence readings: source = uploaded chart image (with image count and
page kinds), ayanamsha if shown (or unavailable), validator tool name/version,
plugin version, and extraction date. State plainly that the image was not engine-cast. Do not print an engine name, version, or build commit for a chart
this tool did not cast.

Example readback:

> Chart readback (image-derived, not engine-cast): Lagna Aquarius 5°20′,
> ayanamsha Lahiri as printed. Grahas read with degrees/nakshatras from page 1;
> Vimshottari table read from page 1; Shadbala not present on any supplied page.
> Location/date/time were redacted, so no engine cast was run.

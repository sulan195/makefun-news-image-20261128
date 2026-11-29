# Review instructions — news-image-20261128 (make.fun bounty)

You are an independent code reviewer. The entry is a program that writes
one 1024x1024 PNG summing up the world news of Saturday 28 November 2026
to /output/entry.png. Judge it against the requirements below and the
make.fun skill.md / kit RULES.txt for this competition.

## Hard requirements (must all hold)
1. main.py is Python 3.13, STANDARD LIBRARY ONLY, no network. It copies
   the bundled entry.png byte for byte to $MAKEFUN_OUTPUT_DIR/entry.png
   (default /output) and validates the competition gates before writing:
   whole PNG (every chunk + CRC, IDAT decompresses, IEND at end), at most
   1,048,576 bytes, exactly 1024x1024 pixels.
2. Two runs must write byte-identical output (deterministic; no random,
   no timestamps, no network).
3. build.py (build-time only, PIL) renders entry.png from ONE story table
   (27 stories: 3 hero + 12 secondary + 12 ALSO). It must NOT be imported
   by main.py (PIL is not stdlib and is unavailable in the grader).
4. Repo has MIT LICENSE (2026) and README.md with the kit badge template.
5. No credentials, API keys, wallet material, or personal data anywhere
   in the code or the image.

## Correctness / fact rules (verify against the code + image text)
- All 27 stories happened or were first reported on Sat 28 Nov 2026.
  The Spanish general election vote is SUN 29 Nov — only final polls
  are 28 Nov news; the DATE CHECK box must say so.
- Kunar toll is "10 killed, about 110 wounded" (AP/Reuters) EVERYWHERE
  except the DATE CHECK box, which names the excluded early variant
  (7 killed / 99 wounded). The two versions must never be mixed.
- The Russian figure "1,246 drones" is a CLAIM (unverified), never a
  fact; it must always carry the CLAIM label.
- NO clock times / UTC / GMT anywhere on the page (none were verified).
- Region counts must be Europe 6, Middle East 5, Asia-Pacific 5,
  Americas 5, Africa 1, Oceania 1, World 4 (= 27) and must match the
  stories, the region bar, and the numbered map pins 1-27.
- Legibility floor: NO text below 14 px anywhere on the 1024x1024 page.

## What to report
Structured findings: severity (critical/high/medium/low), file, location,
issue, evidence, suggestion. Plus a summary and confidence. Findings are
leads to verify, not verdicts: only report issues you can point to in
the files.

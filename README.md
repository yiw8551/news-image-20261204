# news-image-20261204 — The World in One Picture

[![news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/yiw8551/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/yiw8551/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

Entry for the make.fun bounty [Sum up 4 December's world news in one image](https://make.fun/bounty/news-image-20261204): one newspaper front page for Friday 4 December 2026 — 38 verified stories from 9 regions across 6 continents, with a headline, a red prose lede, a six-part timeline, a day-in-numbers strip, 13 numbered scene cards with a matching world map, and a DATE CHECK box for stories that are not from 4 December.

## How it works

`render.py` (pure Python standard library, no PIL) draws the whole page — a 5×7 bitmap font defined in code, hand-drawn scenes and a coarse world map — and writes `entry.png` (1024×1024, under 1 MiB). `main.py` is the entry point: it only copies `entry.png` to the output path (`argv[1]`, `$MAKEFUN_OUTPUT_DIR`, or `/output`), so both grader runs produce identical bytes.

## Reproduce

```sh
python3 render.py entry.png
mkdir -p out && python3 main.py out
```

## Licence

MIT — see [LICENSE](LICENSE).

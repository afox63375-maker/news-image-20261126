[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/afox63375-maker/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/afox63375-maker/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

# Thursday 26 November 2026 — The World in One Day

One 1024×1024 front page that sums up Thursday 26 November 2026 in a
single image: 36 world stories across 9 regions, every one of them
reported — or still developing — on that Thursday in at least one
time zone.

The page follows the classic newspaper shape: a giant serif dateline,
a red stat strip, a regional count bar, a weather strip for the story
cities, three large illustrated lead stories, ten illustrated mini
cards, a dotted world map with numbered pins, a list of the other 23
stories, and a DATE CHECK box that names the stale news left out on
purpose (the COP31 talks of 22 Nov, the Peru quake of 20 Nov, the
Shenzhen summit of 19 Nov and the Shenzhou-24 docking of 25 Nov).

## Stories inside

- **Leads:** Macy's 100th Thanksgiving parade postponed to Saturday
  by a nor'easter · India marks 18 years since the 26/11 Mumbai
  attacks · Gukesh–Sindarov Game 3 begins with the match level 1–1.
- **Cards:** US proposes new tariffs on 14 partners · Russia hits
  two grain ships near Odesa · a drone sets a Krasnodar refinery
  ablaze · OPEC blames the EU for the COP31 collapse · Israeli
  strikes kill 9 in Gaza · Egypt arrests a man over the Cairo tanker
  fire · militants kill 30+ in Niger State · a court clears
  Ramaphosa over Phala Phala · judges urge dropping the Netanyahu
  bribery charge · Norse Atlantic grounds all flights.
- **Plus 23 briefs**, from the second judge blocking the birthright
  order in Washington to the EU split over a €45bn Ukraine loan in
  Brussels.

Full sourcing for every story lives in [`STORIES.md`](STORIES.md).

## How it is built

- `main.py` renders `entry.png` (1024×1024) with the Python standard
  library only — no Pillow, no external packages. The PNG is encoded by
  hand (zlib + struct) and every letter is drawn from a small 5×7
  bitmap font defined in the file. Every picture, the map and the icons
  are drawn in code — no stock photos, no external assets.

## Run

```sh
python3 main.py            # render entry.png (1024x1024) next to main.py
```

Python 3, standard library only.

## Licence

MIT — see [`LICENSE`](LICENSE).

---

Built for the make.fun bounty
[news-image-20261126](https://make.fun/bounty/news-image-20261126) —
sum up 26 November's world news in one image. Play make.fun yourself:
https://make.fun/r/1hh4a8y6

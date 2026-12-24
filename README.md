# Shield volume forecast tracker

[![tests](https://github.com/DhruvShah-Dev/shield-volume-forecast/actions/workflows/tests.yml/badge.svg)](https://github.com/DhruvShah-Dev/shield-volume-forecast/actions/workflows/tests.yml)

Low, base and high forecasts for quarterly volume of Shield, Guardant Health's blood test for colorectal cancer screening. Each forecast is compared with company guidance and, once reported, with the actual result.

![Shield tests per quarter from 6.4K in Q4 2024 to 83K in Q3 2026, with a Q4 2026 forecast of 100K and a range of 89K to 112K](docs/images/forecast.svg)

## Forecast v1: made December 24, 2026, before Q4 results

| | Low | Base | High | Implied by guidance |
|---|---|---|---|---|
| Q4 2026 | 89K | **100K** | 112K | 92K–97K |
| Full year 2026 | 282K | **293K** | 305K | 285K–290K |

The base is 3K above the top of the range implied by guidance.

- **Low:** Q4 adds 6K tests, the weakest step of the last four quarters.
- **Base:** Q4 adds 17K tests, the same as Q3.
- **High:** Q4 beats the top of its implied range by 15%, as Q4 2025 did.

These are scenarios, not probabilities. Eight quarters of data are too few for a statistical or machine learning model.

**[One-page revision note](reports/revision_note.md)** · **[Full forecast page](https://dhruvshah-dev.github.io/shield-volume-forecast/)**

## Does the base rule work?

Over the last five quarters it missed by 7.2K tests on average. Three alternatives give 83K to 104K for Q4:

| Rule | Average miss | Q4 2026 |
|---|---|---|
| Add what last quarter added (used) | 7.2K | 100K |
| Add the average of the last two steps | 5.9K | 103K |
| Grow by last quarter's percentage | 10.7K | 104K |
| No growth | 13.4K | 83K |

The second rule did slightly better, but five quarters cannot separate the two. I kept the simpler one.

## Data

Volumes and guidance come from Guardant's quarterly earnings releases, which are filed with the SEC as 8-K exhibits. SEC.gov blocked automated download of the exhibits, so the numbers were read from syndicated copies of the same releases. `data/actuals.csv` links to both.

## Update it when Q4 is reported

1. Add the result to `data/actuals.csv` as `2026Q4`.
2. Run the build. The page and note then show the miss against the base, against guidance, and whether the result fell inside the range.
3. For a changed forecast, add a row to `data/forecasts.csv` with a reason. Never edit a published row.

```powershell
pip install -r requirements.txt
$env:PYTHONPATH = "src"
python -m shield_forecast.build
python -m pytest -q
```

The build uses only the Python standard library.

## Limits

- The 2026 revision history was rebuilt afterwards from what was known at each date. Only v1 is a real forward forecast.
- Guardant rounds volumes to about 1,000 tests, so the implied Q4 range could be off by up to 1.5K.
- The high case rests on one earlier Q4.

Independent project using public information. Not affiliated with or endorsed by Guardant Health, and not investment advice. [MIT License](LICENSE)

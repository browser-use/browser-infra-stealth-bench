# Browser infra stealth bench

Can a fresh cloud browser open a hard, bot-protected website and see the real page within 60 seconds?

We ran the same 100 sites through 7 hosted browser providers plus stock Chromium controls. This repo has the runner, the judge prompt, every per-attempt result and a script that recomputes each published number. It is the data behind the Stealth Bench V2 chart on https://browser-use.com/benchmarks.

![Stealth Bench V2 results](stealth_bench/official_plots/stealth_v2_light.png)

## Read this first: the sites favor us

The 100 sites were picked because **Browser Use Cloud historically got through where stock Chrome with a US proxy did not**. We built this set from our own history, so it starts tilted toward the product that made it. It is hard on purpose. It is not a fair sample of the web or of anti-bot vendors, and it does not prove one provider is better everywhere.

The set was frozen before any other provider was run. All 100 sites stay in every denominator, failures included. Nothing was reselected after seeing scores.

If you want a neutral number, bring your own site list and run the same harness (see "Reproduce").

## Results

Share of 200 scheduled visits (100 sites x 2 runs) where a judge model, shown the page without the provider name, confirmed the real site loaded within 60 seconds. Measured 2026-09-25, except Steel, which was re-measured on 2026-12-22 (see below).

| Provider | Access | Possible access (incl. unresolved) | Fresh confirmation run (100 visits) |
| --- | ---: | ---: | ---: |
| Browser Use Cloud | 90.5% | 90.5% | 90% |
| Steel (re-measured 2026-12-22) | 89% | 89% | 74% (2026-09-25 run) |
| Anchor | 82% | 82% | 85% |
| Kernel | 80.5% | 80.5% | 83% |
| Browserbase (standard) | 78.5% | 79% | 78% |
| Browserless | 77.5% | 86% | 83% |
| Hyperbrowser | 73.5% | 74.5% | 72% |

Controls on the same sites:

| Configuration | Access |
| --- | ---: |
| Browser Use Cloud, CAPTCHA solver off | 84% |
| Chromium headful + US proxy | 14% |
| Chromium headful | 10% |
| Chromium headless | 3% |
| Chromium headless + US proxy | 2% |

"Possible access" adds visits the judge could not resolve (blank or contradictory evidence). Browserless had 17 of those, so its range is 77.5% to 86%. Unresolved visits are never counted as blocks and never dropped.

The confirmation column is a second, independent run of the 7 providers (same 100 sites, same judge, one visit each, concurrency 5 for everyone). Kernel, Anchor and Browserless scored higher in it than in the original run. Steel's row is a separate full re-run on 2026-12-22 with the same probe, judge and provider settings; its confirmation column is still the September run, so it is not date-comparable with the other rows. Ranks 2 to 7 are close and move between runs; treat gaps of a few points as noise.

## Method

- **Sites.** 100 distinct registered domains: 97 homepages and 3 generic public routes. No logins, query strings or customer data. The list ships encrypted in `Stealth_Bench_V2.enc` (the key is derived from the file name in `stealth_bench/run.py`; encryption only keeps the list out of training crawls, it is not access control). Please don't republish the decrypted list.
- **Task.** Same for every site: open the URL and check whether real, usable content is reachable within 60 seconds. No sign-in, no forms, no purchases. This tests getting through anti-bot screens, not agent skill.
- **Probe.** No LLM drives the browser and nothing self-reports success. A pinned Playwright script (`stealth_bench/v2/probe.py`) opens the URL once in a fresh session, waits up to 20 s for DOM content, then captures text, title, final URL, HTTP status and screenshots at 20 s and 60 s.
- **Judge.** A separate model (`gpt-5.6-luna`, low reasoning) reads the captures and labels each visit `accessible`, `bot_block`, `login_wall`, `site_error`, `network_error` or `uncertain`. It never sees which provider produced the page. Full prompt: `stealth_bench/v2/judge.py`.
- **Providers.** Each runs as a complete product with its own stealth mode, proxy and native CAPTCHA solver turned on:

| Provider | Configuration |
| --- | --- |
| Browser Use Cloud | US proxy, native CAPTCHA solver |
| Browserbase | Standard mode, managed US proxy, native solver (Verified mode needs an Enterprise plan; not tested) |
| Kernel | Headful stealth mode, managed static ISP proxy, native solver |
| Anchor | Residential proxy, extra stealth, native solver |
| Hyperbrowser | Stealth, managed proxy, native solver |
| Steel | Managed proxy, native solver |
| Browserless | Stealth endpoint, US residential proxy, native solver, 300 s session |

- **Retries.** One identical retry only when a measurement is missing (acquisition, capture or infrastructure failure). A real block or an uncertain page is never retried. Originals and retries are both published.

Full protocol, provider preflight notes, the visual audit of 61 screenshots and the judge sensitivity analysis: [`stealth_bench/README.md`](stealth_bench/README.md).

## Caveats

- Site selection favors Browser Use (see top).
- These are full product configs. Browser versions, proxy exits and solvers differ, so this does not isolate fingerprinting.
- The judge is a model, not a human. We hand-checked 61 screenshots from the original run and 21 from the confirmation run; we found and documented a few ambiguous cases (age-verification overlays, blank final frames) and did not override any verdict. `judge-sensitivity.json` gives bounds with those cases treated as unresolved.
- Two runs plus one confirmation run. Websites and providers change weekly; this is a snapshot from September 2026.
- Concurrency differed in the original runs (20 for stock and Cloud, 10 for other providers, 5 for Browserless because of its account cap). The confirmation run used 5 for everyone.

## Check the numbers (no API keys)

```bash
python3 scripts/verify_numbers.py
```

Recomputes every rate from `attempts.jsonl` and checks it against `summary.json` and the data file the browser-use.com chart reads (`website/stealth-bench-v2.json`).

```bash
uv run --no-project --with cryptography==50.0.0 --with httpx==0.28.1 --with openai==2.53.0 \
  --with playwright==1.63.0 --with python-dotenv==1.2.2 --with matplotlib \
  python -m unittest tests.test_stealth_v2
uv run --script stealth_bench/generate_plots.py   # redraw the charts from the published attempts
```

## Reproduce

Python 3.12, Linux for the stock controls. A different region or egress is a different experiment.

```bash
cp .env.example .env          # OPENAI_API_KEY for the judge + the key for the provider you run
uv run --with playwright==1.63.0 python -m playwright install --with-deps chromium
sudo apt-get install -y xvfb  # headful controls only

# two sites to check plumbing
uv run --locked --script stealth_bench/run.py --browser headful-proxy --task-ids shs100-001,shs100-002 --repetitions 1

# full two-run comparison for one provider
uv run --locked --script stealth_bench/run.py --browser browserbase --repetitions 2
```

`--browser` takes `headless`, `headful`, `headless-proxy`, `headful-proxy`, `browser-use`, `browser-use-no-solver`, `browserbase`, `browserbase-verified`, `kernel`, `anchor`, `hyperbrowser`, `steel`, `browserless`. Each run writes to `run_data/stealth_v2/` (git-ignored; it contains decrypted sites and raw page content, keep it private).

Your numbers will differ from ours: sites, proxies and solvers change. If you get something very different, open an issue with your `run_data` summary.

## Raw data

| File | What |
| --- | --- |
| `stealth_bench/official_results/attempts.jsonl` | 2,400 effective outcomes (12 configs x 100 sites x 2 runs) |
| `stealth_bench/official_results/original-attempts.jsonl` | the same before the one allowed retry |
| `stealth_bench/official_results/retry-attempts.jsonl` | 97 missing-measurement retries (2026-09-25; none for the Steel re-measurement) |
| `stealth_bench/official_results/summary.json` | per-config rates, failure classes, unresolved bounds |
| `stealth_bench/official_results/provenance.json` | pinned dataset hash, code hashes, requested provider settings |
| `stealth_bench/official_results/judge-sensitivity.json` | bounds with audited ambiguous cases treated as unresolved |
| `stealth_bench/official_results/confirmation-20260925/` | the independent 7-provider rerun |
| `website/stealth-bench-v2.json` | the file browser-use.com renders the chart from |

Raw screenshots, page text, session IDs and proxy IPs are not published.

## Provenance

Code and results are a copy of [`browser-use/benchmark` @ 74b4271](https://github.com/browser-use/benchmark/tree/74b427184d84b0df391a9c337def5aadf115a893/stealth_bench), the commit the website cites, repackaged as a standalone repo. Dataset SHA-256: `6dee4f2eb9954c96445222b0fb8b7228689300f84001de4ba4ee9a952b0f3228`.

## License

MIT for code and results. Geist Mono font in `fonts/` is under the SIL Open Font License (`fonts/OFL.txt`).

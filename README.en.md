# PirateRecon 🏴‍☠️

[العربية](README.md) · **English** · [简体中文](README.zh.md)

A Python command-line tool (no external dependencies) for social-media marketing research through **freeapi.so** (Monid provider, internal provider `sft`): competitor content teardown (hooks), customer voice and objections from Reddit, influencer vetting before you sign, and mention/trend monitoring — across **TikTok, Reddit, and YouTube**, with a single `MONID_KEY`.

It covers **all 17 endpoints** listed on freeapi.so: search, profile, posts, single post, comments, and transcript for each platform (Reddit has no transcript).

## What it does

| Benefit | Commands |
|---|---|
| Competitor content teardown (hooks, structure, patterns) | `recon` · `hooks` · `matrix` |
| Customer voice from Reddit (objections, switching reasons, user language) | `objections` · `gap` |
| Influencer vetting before signing (real engagement, view volatility) | `vet` |
| Competitor audience comments | `poach` |
| Trend and mention monitoring | `mentions` · `diff` |
| Export results | `export` |
| Direct access to every endpoint | `search` · `profile` · `posts` · `post` · `comments` · `transcript` · `raw` · `endpoints` |

It does not give you ad data, demographics, or your own account analytics. The limits make it a **sampling** tool, not a full crawler, and numbers may lag.

## Install

Requires Python 3.9 or newer. No dependencies.

```bash
git clone https://github.com/AndroidLabAR/pirate-recon.git
cd pirate-recon
python3 pirate.py plan
# or install as a package:
pip install .
pirate plan
```

On Android, it runs in **Termux**: install Python with `pkg install python`, then use the same commands.

## API key

Get a Monid key from <https://app.monid.ai>, then:

```bash
export MONID_KEY=your_key_here
# optional backup key, tried if the gateway rejects the first with 429
export MONID_KEY_2=another_key
```

Variables can also live in a `.env` file next to where you run it (see `.env.example`). No key is hard-coded. `MONID_API_KEY` is accepted as an alias.

## Recommended order

```bash
python3 pirate.py plan                          # daily budget and usage
python3 pirate.py recon "meal prep" --top 20    # 1 recon
python3 pirate.py hooks "meal prep" --top 8     # 2 hooks from transcripts
python3 pirate.py matrix                        # 3 verdict: average views per pattern
python3 pirate.py objections "meal prep"        # 4 objection bank
python3 pirate.py gap "meal prep" --top 20      # 5 demand gap (heavy)
python3 pirate.py vet --handle someone --plat tiktok
python3 pirate.py poach "competitor name"       # heavy: after recon
python3 pirate.py mentions "brand" && python3 pirate.py diff "brand"
python3 pirate.py export --what hooks > hooks.csv
```

Daily budget: 120 searches / 40 transcripts / 40 comments. Run `python3 pirate.py --help` for all commands and options.

## License

MIT — see [LICENSE](LICENSE).

# Pokédex Web Client (Flask)

A small Flask frontend that calls the separate
[`pokedex-api`](https://github.com/MohitRawat017/pokedex-api) service and renders
HTML pages for browsing, searching, comparing, and exploring Pokémon.

> **Status: incomplete learning project.** The templates and static assets were
> removed in commit `b52efe8` ("removed unfinished folders, now ignored") and
> are ignored by `.gitignore`. `main.py` calls `render_template(...)` for files
> that are not in the current branch, so every page route raises
> `TemplateNotFound` until the templates are restored. The removed files still
> exist in the earlier git history (commit `6db9b1d`).

## Files

```text
pokeAPI-consumer-backend-using-flask-/
├── main.py          # Flask routes that proxy calls to the pokedex-api
├── All_Pokemon.csv  # Local copy of the Pokémon dataset
├── requirements.txt
├── .gitignore       # ignores templates/ and static/
└── README.md
```

## Requirements and setup

- Python 3.x
- Flask and requests (see `requirements.txt`)
- The companion `pokedex-api` service running at `http://localhost:5000` (or
  point `API_BASE` to its URL)

```bash
pip install -r requirements.txt
# In another terminal, start the pokedex-api service on port 5000
python main.py
```

Open `http://localhost:3000`. Set `API_BASE` to change the upstream API URL:

```bash
# PowerShell: $env:API_BASE="http://localhost:5000"
API_BASE=http://localhost:5000 python main.py
```

## Routes

| Route | Upstream call | Template expected |
|---|---|---|
| `/` | — | `index.html` |
| `/pokedex` | `GET {API_BASE}/pokedex` | `pokedex.html` |
| `/search?pokemon=<name>` | `GET {API_BASE}/strength/<name>` | `search.html` |
| `/compare?poke1=<a>&poke2=<b>` | `GET {API_BASE}/compare/<a>/<b>` | `compare.html` |
| `/legendary` | `GET {API_BASE}/legendary` | `legendary.html` |
| `/leaderboard` | `GET {API_BASE}/leaderboard/` | `leaderboard.html` |
| `/evolution?name=<name>` | `GET {API_BASE}/evolution/<name>` | `evolution.html` |
| `/weakness?name=<name>` | `GET {API_BASE}/weakness/<name>` | `weakness.html` |
| `/pokemon_image/<name>` | `GET {API_BASE}/pokemon/<name>/image` | `pokemon_image.html` |

## Known limitations and gaps

- **Missing templates:** all routes render Jinja templates that are absent from
  the current branch, so the app cannot serve pages as-is.
- **Image endpoint mismatch:** `/pokemon_image/<name>` expects JSON
  `{ "image_url": ... }` from the API, but `pokedex-api` currently responds with
  an HTTP redirect to the sprite image. The image page therefore has no URL to
  display even when templates exist.
- **Upstream failures are swallowed:** exceptions become empty lists or `None`
  and the pages show empty state instead of an error message.
- **No automated tests.**
- **No license file** is present; this is a learning project.

## License

No license file is included. Add a license before distributing or reusing the
code.

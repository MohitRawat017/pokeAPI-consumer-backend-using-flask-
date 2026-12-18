# Pokédex Web Client (Flask)

A small Flask frontend that calls the separate
[`pokedex-api`](https://github.com/MohitRawat017/pokedex-api) service and renders
HTML pages for browsing, searching, comparing, and exploring Pokémon.

## Files

```text
pokeAPI-consumer-backend-using-flask-/
├── main.py                  # Flask routes that proxy calls to pokedex-api
├── templates/               # Jinja templates restored from commit 6db9b1d and aligned to pokedex-api
├── static/                  # Project CSS and JS assets restored from commit 6db9b1d
├── tests/
│   └── test_consumer_app.py # Flask test-client regression tests with mocked upstream responses
├── All_Pokemon.csv          # Local copy of the Pokémon dataset (not read at runtime)
├── requirements.txt
├── .gitignore
└── README.md
```

## Requirements and setup

- Python 3.x
- Flask and requests (see `requirements.txt`)
- The companion `pokedex-api` service running at `http://localhost:5000` (or
  set `API_BASE` to its URL)

```bash
git clone https://github.com/MohitRawat017/pokeAPI-consumer-backend-using-flask-.git
cd pokeAPI-consumer-backend-using-flask-
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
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

| Route | Upstream call | Template rendered |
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

`/pokemon_image/<name>` sends `allow_redirects=False` so it reads the upstream
`302` `Location` header returned by `pokedex-api`, and also falls back to a
`200` JSON `{"image_url": ...}` response when provided.

## Tests

Run the Flask test-client regression suite (mocks `requests.get` so no running
upstream service is needed):

```bash
python -m unittest discover -s tests -v
```

## Historical assets and known limitations

- **Restored from commit `6db9b1d`:** `templates/` and `static/` were previously
  removed in `b52efe8` and restored on this branch after reconciling schema
  mismatches with `main.py` and `pokedex-api`:
  - `templates/image.html` was renamed to `templates/pokemon_image.html` to
    match `main.py`.
  - `pokedex.html`, `search.html`, `compare.html`, `legendary.html`,
    `leaderboard.html`, `evolution.html`, and `weakness.html` originally
    assumed `POST` forms, lowercase keys (`name`/`type`/`score`/`multiplier`),
    or list-based `chain` data; they were aligned to `GET` queries and the
    actual `pokedex-api` payloads.
- **Missing or empty historical assets:**
  - `static/placeholder.png` was referenced in `6db9b1d` templates
    (`leaderboard.html`, `evolution.html`, `weakness.html`) but was never
    committed; broken image tags pointing to it were removed.
  - `static/pokemon_image.js` is an empty (0-byte) file from `6db9b1d`, so the
    zoom, rotate, reset, and fullscreen buttons in `pokemon_image.html` do not
    have client-side JS handlers yet.
- **Upstream errors:** failed upstream requests fall back to empty page state
  rather than dedicated error status pages.
- **Unused CSV copy:** `All_Pokemon.csv` is present in the repo but unused at
  runtime (data comes from `pokedex-api`).
- **No license file** is present; this is a learning project.

## License

No license file is included. Add a license before distributing or reusing the
code.

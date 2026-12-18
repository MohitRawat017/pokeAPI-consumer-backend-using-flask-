import ast
import os
from urllib.parse import urljoin

import requests
from flask import Flask, render_template, request

app = Flask(__name__)

API_BASE = os.getenv("API_BASE", "http://localhost:5000")


def _extract_evolution_stages(chain: object) -> list[list[dict[str, str]]]:
    """Normalize a pokedex-api evolution payload into visual stage groups."""
    if isinstance(chain, list):
        stages: list[list[dict[str, str]]] = []
        for item in chain:
            if isinstance(item, list):
                stages.append([entry for entry in item if isinstance(entry, dict)])
            elif isinstance(item, dict):
                stages.append([item])
        return [s for s in stages if s]

    if not isinstance(chain, dict):
        return []

    name = str(chain.get("Name") or chain.get("name") or "").strip()
    raw_evo = chain.get("Evolution")
    parsed_evo: dict = {}
    if isinstance(raw_evo, dict):
        parsed_evo = raw_evo
    elif isinstance(raw_evo, str) and raw_evo.strip():
        try:
            evaluated = ast.literal_eval(raw_evo)
            if isinstance(evaluated, dict):
                parsed_evo = evaluated
        except (ValueError, SyntaxError):
            parsed_evo = {}

    stages = []
    evolves_from = parsed_evo.get("evolves_from")
    if isinstance(evolves_from, str) and evolves_from.strip():
        stages.append([{"name": evolves_from.strip()}])

    if name:
        stage_label = parsed_evo.get("stage")
        current: dict[str, str] = {"name": name}
        if stage_label is not None:
            current["detail"] = f"Stage {stage_label}"
        stages.append([current])

    evolves_to = parsed_evo.get("evolves_to")
    if isinstance(evolves_to, list):
        next_stage: list[dict[str, str]] = []
        for target in evolves_to:
            if isinstance(target, dict) and target.get("name"):
                method = target.get("method") or ""
                req = target.get("requirement") or ""
                detail = " · ".join(str(x) for x in (method, req) if x)
                entry = {"name": str(target["name"])}
                if detail:
                    entry["detail"] = detail
                next_stage.append(entry)
        if next_stage:
            stages.append(next_stage)

    return stages


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/pokedex")
def pokedex_page():
    try:
        response = requests.get(f"{API_BASE}/pokedex", timeout=5)
        response.raise_for_status()
        payload = response.json()
        pokedex = payload if isinstance(payload, list) else []
    except (requests.exceptions.RequestException, ValueError):
        pokedex = []
    return render_template("pokedex.html", pokedex=pokedex)


@app.route("/search", methods=["GET"])
def search():
    name = request.args.get("pokemon")
    if not name:
        return render_template("search.html", result=None, not_found=False)
    try:
        response = requests.get(f"{API_BASE}/strength/{name}", timeout=5)
        if response.status_code == 200:
            result = response.json()
            not_found = False
        else:
            result = None
            not_found = True
    except (requests.exceptions.RequestException, ValueError):
        result = None
        not_found = True
    return render_template("search.html", result=result, not_found=not_found)


@app.route("/compare", methods=["GET"])
def compare():
    poke1 = request.args.get("poke1")
    poke2 = request.args.get("poke2")
    result = None
    if poke1 and poke2:
        try:
            response = requests.get(f"{API_BASE}/compare/{poke1}/{poke2}", timeout=5)
            if response.status_code == 200:
                result = response.json()
        except (requests.exceptions.RequestException, ValueError):
            result = None
    return render_template("compare.html", result=result, poke1=poke1, poke2=poke2)


@app.route("/legendary")
def legendary():
    try:
        response = requests.get(f"{API_BASE}/legendary", timeout=5)
        response.raise_for_status()
        payload = response.json()
        result = payload if isinstance(payload, list) else []
    except (requests.exceptions.RequestException, ValueError):
        result = []
    return render_template("legendary.html", legendary=result)


@app.route("/leaderboard")
def leaderboard():
    try:
        response = requests.get(f"{API_BASE}/leaderboard/", timeout=5)
        response.raise_for_status()
        payload = response.json()
        result = payload if isinstance(payload, list) else []
    except (requests.exceptions.RequestException, ValueError):
        result = []
    return render_template("leaderboard.html", leaderboard=result)


@app.route("/evolution", methods=["GET"])
def evolution():
    name = request.args.get("name")
    chain = None
    stages: list[list[dict[str, str]]] = []
    not_found = False
    if name:
        try:
            response = requests.get(f"{API_BASE}/evolution/{name}", timeout=5)
            if response.status_code == 200:
                chain = response.json()
                stages = _extract_evolution_stages(chain)
            else:
                not_found = True
        except (requests.exceptions.RequestException, ValueError):
            not_found = True
    return render_template(
        "evolution.html",
        chain=chain,
        stages=stages,
        name=name,
        not_found=not_found,
    )


@app.route("/weakness", methods=["GET"])
def weakness():
    name = request.args.get("name")
    result = None
    if name:
        try:
            response = requests.get(f"{API_BASE}/weakness/{name}", timeout=5)
            response.raise_for_status()
            payload = response.json()
            result = payload if isinstance(payload, dict) else None
        except (requests.exceptions.RequestException, ValueError):
            result = None
    return render_template("weakness.html", result=result, name=name)


@app.route("/pokemon_image/<name>")
def pokemon_image(name):
    image_url = None
    try:
        response = requests.get(
            f"{API_BASE}/pokemon/{name}/image",
            timeout=5,
            allow_redirects=False,
        )
        if 300 <= response.status_code < 400 and response.headers.get("Location"):
            image_url = urljoin(f"{API_BASE}/", response.headers["Location"])
        elif response.status_code == 200:
            content_type = response.headers.get("Content-Type", "")
            if content_type.startswith("image/"):
                image_url = f"{API_BASE}/pokemon/{name}/image"
            else:
                image_url = response.json().get("image_url")
    except (requests.exceptions.RequestException, ValueError):
        image_url = None
    return render_template("pokemon_image.html", name=name, image_url=image_url)


if __name__ == "__main__":
    app.run(debug=True, port=3000)

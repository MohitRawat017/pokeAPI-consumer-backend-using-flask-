import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from main import app


def _mock_response(status_code=200, json_data=None, headers=None, raise_http=False):
    resp = Mock()
    resp.status_code = status_code
    resp.headers = headers or {}
    if json_data is not None:
        resp.json.return_value = json_data
    else:
        resp.json.side_effect = ValueError("No JSON body")
    if raise_http:
        resp.raise_for_status.side_effect = requests.exceptions.HTTPError("HTTP error")
    else:
        resp.raise_for_status.return_value = None
    return resp


class ConsumerAppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index_and_static_assets_render(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Pok\xc3\xa9dex", resp.data)
        for asset in (
            "/static/styles.css",
            "/static/pokedex.css",
            "/static/search.css",
            "/static/compare.css",
            "/static/legendary.css",
            "/static/leaderboard.css",
            "/static/evolution.css",
            "/static/weakness.css",
            "/static/weakness.js",
            "/static/pokemon_image.css",
            "/static/pokemon_image.js",
        ):
            asset_resp = self.client.get(asset)
            self.assertEqual(asset_resp.status_code, 200, asset)
            asset_resp.close()

    @patch("main.requests.get")
    def test_pokedex_route_renders_and_handles_upstream_error(self, mock_get):
        mock_get.return_value = _mock_response(
            200,
            [
                {
                    "Name": "Bulbasaur",
                    "Type 1": "Grass",
                    "Type 2": "Poison",
                    "Abilities": "['Overgrow']",
                    "Generation": 1.0,
                    "Catch Rate": 45,
                    "Legendary": 0.0,
                }
            ],
        )
        ok = self.client.get("/pokedex")
        self.assertEqual(ok.status_code, 200)
        self.assertIn(b"Bulbasaur", ok.data)
        self.assertIn(b"Grass / Poison", ok.data)

        mock_get.side_effect = requests.exceptions.ConnectionError("down")
        err = self.client.get("/pokedex")
        self.assertEqual(err.status_code, 200)
        self.assertIn(b"No Pok\xc3\xa9mon records available.", err.data)

    @patch("main.requests.get")
    def test_search_route_valid_empty_and_not_found(self, mock_get):
        empty = self.client.get("/search")
        self.assertEqual(empty.status_code, 200)
        mock_get.assert_not_called()

        mock_get.return_value = _mock_response(
            200,
            {
                "Name": "Pikachu",
                "Abilities": "['Static']",
                "HP": 35,
                "Att": 55,
                "Spa": 50,
                "Spd": 50,
                "BST": 320,
                "Mean": 53.33,
            },
        )
        found = self.client.get("/search?pokemon=Pikachu")
        self.assertEqual(found.status_code, 200)
        self.assertIn(b"Pikachu", found.data)
        self.assertIn(b"320", found.data)

        mock_get.return_value = _mock_response(404, {"error": "not found"})
        missing = self.client.get("/search?pokemon=MissingNo")
        self.assertEqual(missing.status_code, 200)
        self.assertIn(b"not found", missing.data)

    @patch("main.requests.get")
    def test_compare_route_valid_and_missing(self, mock_get):
        mock_get.return_value = _mock_response(
            200,
            {
                "poke1": {
                    "Name": "Pikachu",
                    "Abilities": "['Static']",
                    "HP": 35,
                    "Att": 55,
                    "Spa": 50,
                    "Spd": 50,
                    "BST": 320,
                },
                "poke2": {
                    "Name": "Charizard",
                    "Abilities": "['Blaze']",
                    "HP": 78,
                    "Att": 84,
                    "Spa": 109,
                    "Spd": 85,
                    "BST": 534,
                },
            },
        )
        ok = self.client.get("/compare?poke1=Pikachu&poke2=Charizard")
        self.assertEqual(ok.status_code, 200)
        self.assertIn(b"Pikachu", ok.data)
        self.assertIn(b"Charizard", ok.data)

        mock_get.return_value = _mock_response(404, {"error": "missing"})
        missing = self.client.get("/compare?poke1=Pikachu&poke2=Unknown")
        self.assertEqual(missing.status_code, 200)
        self.assertIn(b"Could not compare", missing.data)

    @patch("main.requests.get")
    def test_legendary_and_leaderboard_routes(self, mock_get):
        mock_get.return_value = _mock_response(
            200,
            [
                {
                    "Name": "Mewtwo",
                    "Type 1": "Psychic",
                    "Type 2": None,
                    "Generation": 1.0,
                    "Catch Rate": 3,
                }
            ],
        )
        leg = self.client.get("/legendary")
        self.assertEqual(leg.status_code, 200)
        self.assertIn(b"Mewtwo", leg.data)

        mock_get.return_value = _mock_response(
            200,
            [
                {"Name": "Arceus", "HP": 120, "Att": 120, "BST": 720, "Mean": 120.0},
                {"Name": "Mewtwo", "HP": 106, "Att": 110, "BST": 680, "Mean": 113.3},
                {"Name": "Rayquaza", "HP": 105, "Att": 150, "BST": 680, "Mean": 113.3},
                {"Name": "Pikachu", "HP": 35, "Att": 55, "BST": 320, "Mean": 53.3},
            ],
        )
        lb = self.client.get("/leaderboard")
        self.assertEqual(lb.status_code, 200)
        self.assertIn(b"Arceus", lb.data)
        self.assertIn(b"Pikachu", lb.data)

        mock_get.return_value = _mock_response(500, {"error": "fail"}, raise_http=True)
        lb_err = self.client.get("/leaderboard")
        self.assertEqual(lb_err.status_code, 200)
        self.assertIn(b"No additional leaderboard entries yet.", lb_err.data)

    @patch("main.requests.get")
    def test_evolution_route_parses_stages_and_handles_not_found(self, mock_get):
        mock_get.return_value = _mock_response(
            200,
            {
                "Name": "Pikachu",
                "Evolution": "{'stage': 2, 'evolves_to': [{'name': 'Raichu', 'method': 'stone', 'requirement': 'Thunder Stone'}], 'evolves_from': 'Pichu'}",
            },
        )
        ok = self.client.get("/evolution?name=Pikachu")
        self.assertEqual(ok.status_code, 200)
        self.assertIn(b"Pichu", ok.data)
        self.assertIn(b"Pikachu", ok.data)
        self.assertIn(b"Raichu", ok.data)

        mock_get.return_value = _mock_response(404, {"error": "not found", "chain": []})
        missing = self.client.get("/evolution?name=Nope")
        self.assertEqual(missing.status_code, 200)
        self.assertIn(b"No evolution chain found", missing.data)

    @patch("main.requests.get")
    def test_weakness_route_renders_and_handles_404(self, mock_get):
        mock_get.return_value = _mock_response(
            200,
            {
                "weaknesses": [{"Type": "Ground", "Effectiveness": 2.0}],
                "counter_pokemons": [
                    {"Name": "Sandshrew", "Type 1": "Ground", "Type 2": None}
                ],
            },
        )
        ok = self.client.get("/weakness?name=Pikachu")
        self.assertEqual(ok.status_code, 200)
        self.assertIn(b"Ground", ok.data)
        self.assertIn(b"Sandshrew", ok.data)

        mock_get.return_value = _mock_response(404, {"error": "not found"}, raise_http=True)
        missing = self.client.get("/weakness?name=Unknown")
        self.assertEqual(missing.status_code, 200)
        self.assertIn(b"No weakness data found", missing.data)

    @patch("main.requests.get")
    def test_pokemon_image_handles_redirect_json_and_404(self, mock_get):
        sprite_url = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png"

        # Actual pokedex-api 302 redirect contract
        mock_get.return_value = _mock_response(
            302, headers={"Location": sprite_url}
        )
        redirect_page = self.client.get("/pokemon_image/Pikachu")
        self.assertEqual(redirect_page.status_code, 200)
        self.assertIn(sprite_url.encode(), redirect_page.data)
        self.assertEqual(mock_get.call_args.kwargs.get("allow_redirects"), False)

        # JSON fallback contract
        mock_get.return_value = _mock_response(
            200,
            json_data={"image_url": sprite_url},
            headers={"Content-Type": "application/json"},
        )
        json_page = self.client.get("/pokemon_image/Pikachu")
        self.assertEqual(json_page.status_code, 200)
        self.assertIn(sprite_url.encode(), json_page.data)

        # Not found
        mock_get.return_value = _mock_response(404, json_data={"error": "not found"})
        missing = self.client.get("/pokemon_image/NotARealPokemon")
        self.assertEqual(missing.status_code, 200)
        self.assertIn(b"No image available", missing.data)


if __name__ == "__main__":
    unittest.main()

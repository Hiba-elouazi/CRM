"""Client minimal pour l'API REST d'EspoCRM (https://docs.espocrm.com/development/api/).

Authentification :
  - clé API (recommandé, utilisateur de type « API ») : en-tête X-Api-Key
  - ou identifiant / mot de passe (Basic) pour les opérations d'administration (setup)
Configuration par variables d'environnement (fichier .env) : ESPO_URL, ESPO_API_KEY,
ESPO_USER, ESPO_PASSWORD.
"""
from __future__ import annotations

import os
from pathlib import Path

import requests


def load_env(path: Path | None = None) -> None:
    path = path or Path(__file__).resolve().parents[1] / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class EspoCRM:
    def __init__(self, url: str | None = None, api_key: str | None = None,
                 user: str | None = None, password: str | None = None, timeout: int = 20):
        load_env()
        self.base = (url or os.getenv("ESPO_URL", "http://localhost:8080")).rstrip("/") + "/api/v1"
        self.s = requests.Session()
        self.s.headers["Content-Type"] = "application/json"
        api_key = api_key if api_key is not None else os.getenv("ESPO_API_KEY")
        user = user or os.getenv("ESPO_USER")
        password = password or os.getenv("ESPO_PASSWORD")
        if api_key:
            self.s.headers["X-Api-Key"] = api_key
        elif user:
            self.s.auth = (user, password or "")
        self.timeout = timeout

    def _req(self, method: str, path: str, **kw):
        r = self.s.request(method, f"{self.base}/{path.lstrip('/')}", timeout=self.timeout, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"EspoCRM {method} {path} -> {r.status_code}: "
                               f"{r.headers.get('X-Status-Reason', '')} {r.text[:200]}")
        return r.json() if r.text else None

    def get(self, path, **params):
        return self._req("GET", path, params=params)

    def post(self, path, data, headers=None):
        return self._req("POST", path, json=data, headers=headers)

    def put(self, path, data):
        return self._req("PUT", path, json=data)

    def delete(self, path):
        return self._req("DELETE", path)

    # --- raccourcis métier ------------------------------------------------
    def me(self) -> dict:
        return self.get("App/user")["user"]

    def create_lead(self, data: dict, skip_duplicate_check: bool = False) -> dict:
        headers = {"X-Skip-Duplicate-Check": "true"} if skip_duplicate_check else None
        return self.post("Lead", data, headers=headers)

    def update_lead(self, lead_id: str, data: dict) -> dict:
        return self.put(f"Lead/{lead_id}", data)

    def find_lead_by_email(self, email: str) -> dict | None:
        res = self.get("Lead", maxSize=1, **{"where[0][type]": "equals",
                                              "where[0][attribute]": "emailAddress",
                                              "where[0][value]": email})
        return res["list"][0] if res.get("list") else None

    def create_task(self, data: dict) -> dict:
        return self.post("Task", data)

    def post_note(self, parent_type: str, parent_id: str, text: str) -> dict:
        return self.post("Note", {"type": "Post", "parentType": parent_type, "parentId": parent_id, "post": text})

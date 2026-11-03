"""Tests de l'API de scoring, avec un faux EspoCRM en mémoire (aucun serveur nécessaire).

  pip install -r requirements-dev.txt && pytest -q
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


class FakeCRM:
    """Imite les quelques appels REST d'EspoCRM utilisés par l'API."""
    leads: dict[str, dict] = {}
    tasks: list[dict] = []
    notes: list[dict] = []
    updates: list[tuple[str, dict]] = []
    down = False

    def __init__(self, *a, **kw):
        if FakeCRM.down:
            raise ConnectionError("EspoCRM injoignable")

    @classmethod
    def reset(cls):
        cls.leads, cls.tasks, cls.notes, cls.updates, cls.down = {}, [], [], [], False

    def me(self):
        return {"userName": "lead-scoring-bot"}

    def get(self, path, **params):
        if path == "User":
            return {"list": [{"id": "u1"}]}
        if path == "Task":
            lead_id = params["where[0][value]"]
            return {"list": [t for t in FakeCRM.tasks if t["parentId"] == lead_id]}
        if path.startswith("Lead/"):
            return FakeCRM.leads[path.split("/")[1]]
        raise AssertionError(path)

    def find_lead_by_email(self, email):
        return next((lead for lead in FakeCRM.leads.values() if lead["emailAddress"] == email), None)

    def create_lead(self, data, skip_duplicate_check=False):
        lead_id = f"L{len(FakeCRM.leads) + 1}"
        FakeCRM.leads[lead_id] = {"id": lead_id, **data}
        return FakeCRM.leads[lead_id]

    def update_lead(self, lead_id, data):
        FakeCRM.updates.append((lead_id, data))
        FakeCRM.leads[lead_id].update(data)

    def create_task(self, data):
        FakeCRM.tasks.append(data)

    def post_note(self, parent_type, parent_id, text):
        FakeCRM.notes.append({"parentId": parent_id, "post": text})


HOT = {"first_name": "Omar", "last_name": "Alaoui", "email": "omar@example.com", "phone": "+212 6 12 34 56 78",
       "occupation": "Working Professional", "specialization": "Marketing & Digital", "lead_source": "Reference",
       "consent": True, "behaviour": {"visits": 6, "time_on_site_min": 27, "pages_per_visit": 4}}
COLD = {"first_name": "Anas", "last_name": "Saidi", "email": "anas@example.com", "consent": True,
        "lead_source": "Olark Chat", "lead_origin": "API",
        "behaviour": {"visits": 1, "time_on_site_min": 0.5, "pages_per_visit": 1}}


@pytest.fixture()
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("WEBHOOK_TOKEN", "secret-test")
    monkeypatch.setenv("WEBHOOK_SECRET", "")  # indépendant du .env local (load_env ne remplace pas)
    monkeypatch.setenv("QUEUE_RETRY_SECONDS", "0")
    monkeypatch.setenv("LEAD_QUEUE", str(tmp_path / "queue.jsonl"))
    import api.app as appmod
    appmod = importlib.reload(appmod)
    monkeypatch.setattr(appmod, "EspoCRM", FakeCRM)
    FakeCRM.reset()
    with TestClient(appmod.app) as c:
        c.mod = appmod
        yield c


def test_le_modele_n_utilise_aucune_colonne_qui_fuit():
    from features import FEATURES
    assert "last_activity" not in FEATURES


def test_score_chaud_et_froid(client):
    hot = client.post("/api/score", json=HOT).json()
    cold = client.post("/api/score", json=COLD).json()
    assert hot["band"] == "Chaud" and hot["score"] >= 70
    assert cold["band"] == "Froid" and cold["score"] < 40
    assert len(hot["reasons"]) == 3 and hot["next_best_action"]


def test_creation_dans_le_crm_avec_tache_pour_un_lead_chaud(client):
    r = client.post("/api/leads", json=HOT).json()
    assert r["crm_action"] == "créé" and r["task_created"] is True
    lead = FakeCRM.leads[r["crm_id"]]
    assert lead["cSegmentIa"] == "Chaud" and lead["cConsentementDate"]
    assert len(FakeCRM.tasks) == 1 and len(FakeCRM.notes) == 1


def test_pas_de_tache_pour_un_lead_froid(client):
    r = client.post("/api/leads", json=COLD).json()
    assert r["crm_action"] == "créé" and "task_created" not in r and not FakeCRM.tasks


def test_un_lead_existant_n_est_pas_ecrase_et_pas_de_tache_en_double(client):
    client.post("/api/leads", json=HOT)
    pirate = {**HOT, "first_name": "Pirate", "phone": "+212 6 99 99 99 99"}
    r = client.post("/api/leads", json=pirate).json()
    assert r["crm_action"] == "mis à jour"
    lead = FakeCRM.leads[r["crm_id"]]
    assert lead["firstName"] == "Omar" and lead["phoneNumber"] == HOT["phone"]
    assert all("firstName" not in d and "phoneNumber" not in d for _, d in FakeCRM.updates)
    assert len(FakeCRM.tasks) == 1


def test_consentement_obligatoire(client):
    assert client.post("/api/leads", json={**HOT, "consent": False}).status_code == 422


@pytest.mark.parametrize("champ,valeur", [("phone", "appelez-moi"), ("first_name", "<script>"),
                                          ("lead_source", "TikTok"), ("email", "pas-un-email")])
def test_validation_des_champs(client, champ, valeur):
    assert client.post("/api/leads", json={**HOT, champ: valeur}).status_code == 422


def test_robot_ignore_par_le_champ_piege(client):
    r = client.post("/api/leads", json={**HOT, "website": "http://spam.example"})
    assert r.status_code == 200 and r.json() == {"status": "ok"} and not FakeCRM.leads


def test_crm_indisponible_puis_file_d_attente_renvoyee(client):
    FakeCRM.down = True
    r = client.post("/api/leads", json=HOT).json()
    assert r["crm_action"] == "en file d'attente" and "crm_error" not in r
    assert "Connection" not in str(r)  # aucun détail interne renvoyé au visiteur
    assert client.mod.queue_size() == 1
    FakeCRM.down = False
    assert client.mod.flush_queue() == 1 and client.mod.queue_size() == 0
    assert len(FakeCRM.leads) == 1


def test_un_vrai_visiteur_ne_voit_pas_son_score(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "0")
    assert client.post("/api/leads", json=HOT).json() == {"status": "ok"}
    assert len(FakeCRM.leads) == 1


def test_limite_de_debit(client):
    codes = [client.post("/api/leads", json={**COLD, "email": f"a{i}@example.com"}).status_code
             for i in range(12)]
    assert codes[:10] == [200] * 10 and codes[-1] == 429


def test_webhook_refuse_sans_jeton(client):
    assert client.post("/webhooks/espocrm/lead", json=[{"id": "L1"}]).status_code == 403
    assert client.post("/webhooks/espocrm/lead?token=faux", json=[{"id": "L1"}]).status_code == 403


def test_webhook_signature_hmac(client, monkeypatch):
    import base64, hashlib, hmac, json
    monkeypatch.setenv("WEBHOOK_SECRET", "cle-secrete")
    FakeCRM.leads["L5"] = {"id": "L5", "emailAddress": "x@example.com", "cScoreIa": 50, "cDateScore": "2026-11-03"}
    body = json.dumps([{"id": "L5"}]).encode()
    good = base64.b64encode(b"wh1:" + hmac.new(b"cle-secrete", body, hashlib.sha256).digest()).decode()
    bad = base64.b64encode(b"wh1:" + hmac.new(b"autre-cle", body, hashlib.sha256).digest()).decode()
    url = "/webhooks/espocrm/lead?token=secret-test"
    h = {"Content-Type": "application/json"}
    assert client.post(url, content=body, headers={**h, "X-Signature": bad}).status_code == 403
    assert client.post(url, content=body, headers=h).status_code == 403
    assert client.post(url, content=body, headers={**h, "X-Signature": good}).status_code == 200


def test_webhook_score_un_lead_saisi_a_la_main(client):
    FakeCRM.leads["L9"] = {"id": "L9", "emailAddress": "salon@example.com", "firstName": "Kawtar",
                           "lastName": "Tazi", "cTempsSite": 25, "cVisites": 5, "cPagesParVisite": 4,
                           "cSituationPro": "Professionnel en poste", "cSourceAcquisition": "Recommandation"}
    r = client.post("/webhooks/espocrm/lead?token=secret-test", json=[{"id": "L9"}]).json()
    assert r["scored"][0]["band"] == "Chaud"
    assert FakeCRM.leads["L9"]["cScoreIa"] >= 70 and len(FakeCRM.tasks) == 1
    assert FakeCRM.tasks[0]["assignedUserId"] == "u1"  # EspoCRM exige un responsable sur une tâche
    # deuxième appel : déjà scoré, rien ne change
    assert client.post("/webhooks/espocrm/lead?token=secret-test", json=[{"id": "L9"}]).json() == {"scored": []}


def test_pages_du_site(client):
    for path in ["/", "/programme"]:
        r = client.get(path)
        assert r.status_code == 200 and "<html" in r.text.lower()

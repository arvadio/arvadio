from fastapi.testclient import TestClient

import arvadio
from examples.company.service import create


def test_support_restart(tmp_path):
    actor = arvadio.Principal("demo", "alex", frozenset({"support", "manager"}))

    def start():
        return TestClient(
            create(tmp_path, lambda request: actor, brand="Harbor", accent="#1155cc"),
            base_url="https://team.example/assistant/",
            headers={"X-Arvadio": "1", "Origin": "https://team.example"},
        )

    def turn(c, tid, exe="", **kwargs):
        run = c.post("api/run", json={"id": tid, "execution": exe, **kwargs})
        assert run.status_code == 200, run.text
        assert (
            '"done":true' in c.get("api/events", params={"id": tid, **run.json()}).text
        )
        return c.get("api/chat", params={"id": tid}).json()

    with start() as c:
        assert c.get("api/config").json()["brand"] == "Harbor"
        tid = c.post("api/chats").json()["id"]
        row = turn(c, tid, prompt="A104")
        assert row["status"] == "waiting"
    with start() as c:
        for expected in ("Test refund recorded", "Already recorded"):
            answer = {row["waiting"][0]["id"]: "Approve"}
            old = row["execution"]
            row = turn(c, tid, old, answers=answer)
            assert row["history"][-1][1] == expected
            assert (
                c.post(
                    "api/run", json={"id": tid, "execution": old, "answers": answer}
                ).status_code
                == 409
            )
            if expected == "Test refund recorded":
                row = turn(c, tid, row["execution"], prompt="A104")

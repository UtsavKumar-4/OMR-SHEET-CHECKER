import io

import fitz
import pytest
from openpyxl import load_workbook

from dashboard import app
from sheets import SAMPLES, decode, form, positions, scan

headers = {"X-OMR": "1"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "DATABASE", tmp_path / "results.db")
    return app.test_client()


@pytest.mark.parametrize("n", [50, 100])
def test_printed_sheet(n, client):
    with fitz.open(stream=form(n), filetype="pdf") as doc:
        for i, (x, y) in enumerate(positions(n)):
            if i == 1:
                continue
            for j in ([0, 1] if i == 0 else [i % 4]):
                doc[0].draw_circle(((x + 68 + j * 46) / 2, y / 2), 6.8, fill=(0, 0, 0))
        pdf = doc.tobytes()
    key = "Question,Answer\n" + "".join(f"q{i+1},{'ABCD'[i%4]}\n" for i in range(n))
    res = client.post(
        "/scan",
        headers=headers,
        data=dict(
            layout=str(n),
            sheet=(io.BytesIO(pdf), "scan.pdf"),
            key=(io.BytesIO(key.encode()), "key.csv"),
        ),
    )
    assert res.status_code == 200, res.data
    assert res.json["answers"] == ["AB", ""] + res.json["key"][2:]
    assert client.get("/results").json == []


def test_history_and_reports(client):
    payload = dict(
        name="=1+2",
        roll="001",
        exam="Physics",
        key=list("CEABB"),
        answers=["C", "E", "D", "", "*"],
        score=999,
    )
    assert client.post("/results", json=payload).status_code == 403
    for roll in ["001", "002", "001"]:
        payload["roll"] = roll
        r = client.post("/results", headers=headers, json=payload)
        assert r.status_code == 201 and r.json["score"] == 2
    assert [r["roll"] for r in client.get("/results").json] == ["001", "002", "001"]
    book = load_workbook(io.BytesIO(client.get("/report/1/xlsx").data))
    assert book.active["B1"].data_type == "s"
    assert book.active["B5"].value == "2 / 5"
    with fitz.open(stream=client.get("/report/1/pdf").data, filetype="pdf") as pdf:
        assert "2 / 5" in pdf[0].get_text()
    assert client.get("/report/999/pdf").status_code == 404


@pytest.mark.parametrize("key", [b"q1,A", b"q1,A\nq1,B\n", b"q1,Z", b"bad", b"\xff"])
def test_invalid(client, key):
    r = client.post(
        "/scan",
        headers=headers,
        data=dict(
            layout="5",
            sheet=(io.BytesIO(b"x"), "scan.png"),
            key=(io.BytesIO(key), "key.csv"),
        ),
    )
    assert r.status_code == 400
    assert client.get("/results").json == []


def test_examples():
    assert scan(
        decode((SAMPLES / "answer-key/using-csv/adrian_omr.png").read_bytes()), 5
    ) == list("CEABB")
    assert (
        len(
            scan(decode((SAMPLES / "sample4/IMG_20201116_143512.jpg").read_bytes()), 11)
        )
        == 11
    )


def test_layout_and_orientation():
    image = decode(form(50))
    with pytest.raises(ValueError):
        scan(image, 100)
    with pytest.raises(ValueError):
        scan(image[::-1, ::-1], 50)
    assert scan(image, 50) == [""] * 50

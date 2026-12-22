import pytest

from app import app


EE02 = {
    "device": "jfet_n",
    "method": "self",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
    "idss": "8",
    "vp": "-4",
}

EE03 = {
    "device": "jfet_n",
    "method": "divider",
    "vdd": "15",
    "rd": "1",
    "rs": "1",
    "r1": "400",
    "r2": "100",
    "idss": "8",
    "vp": "-4",
}


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as c:
        yield c


def test_fet_lab_get_renders_form(client):
    rv = client.get("/fet-lab")
    assert rv.status_code == 200
    html = rv.get_data(as_text=True)
    assert 'name="device"' in html
    assert 'name="method"' in html
    assert 'name="vdd"' in html
    assert 'name="idss"' in html
    assert "EE02" in html


def test_fet_lab_post_ee02_shows_qpoint_and_status(client):
    rv = client.post("/fet-lab/calculate", data=EE02)
    assert rv.status_code == 200
    html = rv.get_data(as_text=True)
    assert "MODEL_VALID" in html
    # EE02 reference: VGSQ=-2V, IDQ=2mA, VDSQ=9V
    assert "-2.0000 V" in html
    assert "2.0000 mA" in html
    assert "9.0000 V" in html


def test_fet_lab_post_changing_rs_changes_result(client):
    html1 = client.post("/fet-lab/calculate", data=EE02).get_data(as_text=True)
    changed = dict(EE02, rs="1.5")
    html2 = client.post("/fet-lab/calculate", data=changed).get_data(as_text=True)
    assert "2.0000 mA" in html1
    assert "2.0000 mA" not in html2
    assert "MODEL_VALID" in html2


def test_fet_lab_invalid_input_returns_400_and_echoes(client):
    bad = dict(EE02, rs="")
    rv = client.post("/fet-lab/calculate", data=bad)
    assert rv.status_code == 400
    html = rv.get_data(as_text=True)
    assert "RS is required" in html
    assert 'value="15"' in html  # echoes valid fields


def test_fet_lab_cutoff_shows_warning_status(client):
    cutoff = dict(EE02)
    cutoff.update({"method": "fixed", "vg_bias": "-5", "rs": "0"})
    # remove fields not needed? validate will require based on method
    rv = client.post("/fet-lab/calculate", data=cutoff)
    assert rv.status_code == 200
    html = rv.get_data(as_text=True)
    assert "Cutoff" in html or "cutoff" in html
    assert "0.0000 mA" in html
    assert "MODEL_WARNING" in html
    assert "MODEL_VALID" not in html


def test_fet_lab_emos_cutoff_shows_warning_not_valid(client):
    cutoff = {
        "device": "emos_n", "method": "fixed", "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "1", "vt": "2", "k": "1",
    }
    rv = client.post("/fet-lab/calculate", data=cutoff)
    assert rv.status_code == 200
    html = rv.get_data(as_text=True)
    assert "Cutoff" in html
    assert "MODEL_WARNING" in html
    assert "MODEL_VALID" not in html


def test_fet_lab_has_graph_containers(client):
    rv = client.post("/fet-lab/calculate", data=EE02)
    html = rv.get_data(as_text=True)
    assert 'id="graph-a"' in html
    assert 'id="graph-b"' in html


def test_existing_bjt_routes_still_work(client):
    rv = client.get("/")
    assert rv.status_code == 200
    rv2 = client.post("/calculate", data={
        "vcc": "12", "r1": "47", "r2": "10", "rc": "4.7",
        "re": "1", "beta": "100", "vbe": "0.7", "mode": "divider",
    })
    assert rv2.status_code == 200
    assert "Active" in rv2.get_data(as_text=True)

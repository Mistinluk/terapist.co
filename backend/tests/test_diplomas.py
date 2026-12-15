"""Profil düzenlerken diploma doğrulama, geriye uyum ve yeniden inceleme."""

from sqlalchemy import select

from app.models import TerapistDogrulama
from app.schemas import ProfilGirdi
from tests.conftest import login


def test_ek_diplomalar_yalniz_degisince_yeniden_incelenir(env):
    client, factory, ids, _ = env
    admin_url = f"/api/yonetim/uzmanlar/{ids[0]}"
    profile = client.get(f"/api/uzmanlar/{ids[0]}").json()
    assert profile["ek_diplomalar"] == []
    update = {key: profile[key] for key in ProfilGirdi.model_fields}
    update["egitim_derece"] = "Lisansüstü"
    update["ek_diplomalar"] = [{"derece": "  Klinik Doktora  "}]
    expected = [{"derece": "Klinik Doktora", "universite": "", "program": ""}]

    login(client, 2)
    created = client.put(admin_url, json=update)
    assert created.status_code == 200, created.text
    assert created.json()["ek_diplomalar"] == expected
    # Eski yönetici ve uzman formlarında ek diploma alanı bulunmuyor.
    update.pop("ek_diplomalar")
    admin_edit = client.put(admin_url, json=update)
    assert admin_edit.json()["ek_diplomalar"] == expected

    login(client)
    url = "/api/uzman/profil"
    legacy = client.put(url, json=update).json()
    assert legacy["ek_diplomalar"] == expected
    assert legacy["onayli"] is True

    update["ek_diplomalar"] = expected
    update["ucret"] += 100
    assert client.put(url, json=update).json()["onayli"] is True

    update["ek_diplomalar"] = []
    cleared = client.put(url, json=update).json()
    assert cleared["onayli"] is False
    assert cleared["egitim_derece"] == "Lisansüstü"
    assert client.get(url).json()["ek_diplomalar"] == []
    with factory() as db:
        verification = db.scalar(
            select(TerapistDogrulama).where(
                TerapistDogrulama.uzman_id == ids[0]
            )
        )
        assert verification.durum == "pending"
        assert verification.incelenme is None


def test_ek_diploma_sinirlari(env):
    client, _, _, _ = env
    login(client)
    url = "/api/uzman/profil"
    profile = client.get(url).json()
    update = {key: profile[key] for key in ProfilGirdi.model_fields}
    update["egitim_derece"] = "Lisans"
    for invalid in [
        [{"derece": " "}],
        [{"derece": "x" * 101}],
        [{"derece": "Doktora", "universite": "x" * 151}],
        [{"derece": "Doktora", "program": "x" * 151}],
        [{"derece": "Doktora"}] * 15,
    ]:
        update["ek_diplomalar"] = invalid
        assert client.put(url, json=update).status_code == 422
    update["ek_diplomalar"] = [{"derece": f"Derece {i}"} for i in range(14)]
    assert client.put(url, json=update).status_code == 200

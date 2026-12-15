"""Yönetim sahibi, davet edilen yönetici ve çift rollü uzman erişimleri."""

import time
from datetime import datetime
from urllib.parse import urlsplit

import pyotp
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Kullanici, TerapistDogrulama, Uzman, YoneticiDaveti
from app.schemas import ProfilGirdi
from app.security import ozet, sifrele
from tests.conftest import PAROLA, login

ACCESS = "/api/yonetim/erisim"
INVITES = f"{ACCESS}/davetler"
GRANT = f"{ACCESS}/uzman"
ADMINS = f"{ACCESS}/yoneticiler"
ACCEPT = "/api/oturum/yonetici-daveti"
ME = "/api/oturum/ben"
EMAIL = "davetli@example.com"


def _login(client, email, secret, offset=0):
    code = pyotp.TOTP(secret).at(time.time(), counter_offset=offset)
    response = client.post(
        "/api/oturum/giris",
        json={"email": email, "parola": PAROLA, "dogrulama_kodu": code},
    )
    assert response.status_code == 200, response.text
    session = response.json()
    client.headers["X-CSRF-Token"] = session["csrf"]
    client.headers["Content-Type"] = "application/json"
    assert client.get(ME).json() == session
    return session


@pytest.fixture
def owner(env):
    """Yetki değişirken hedefin oturumunu ayrı bir tarayıcıda koru."""
    client, factory, _, _ = env
    email = "uzman2@example.com"
    secret = pyotp.random_base32()
    with factory.begin() as db:
        user = db.scalar(select(Kullanici).where(Kullanici.email == email))
        user.yonetim_sahibi = True
        user.mfa_sirri = sifrele({"anahtar": secret})
    with TestClient(app) as admin:
        admin.headers["Origin"] = client.headers["Origin"]
        session = _login(admin, email, secret)
        assert session["yonetici_erisimi"] is True
        assert session["yonetim_sahibi"] is True
        yield admin


def _invite(owner):
    response = owner.post(INVITES, json={"email": EMAIL})
    assert response.status_code == 201, response.text
    assert set(response.json()) == {"baglanti", "bitis"}
    link = urlsplit(response.json()["baglanti"])
    assert link.path == "/yonetim/davet"
    assert link.fragment and not link.query
    return {"email": EMAIL, "parola": PAROLA, "token": link.fragment}


def _cannot_delegate(client):
    assert client.get(ACCESS).status_code == 403
    body = {"email": "other@example.com"}
    assert client.post(INVITES, json=body).status_code == 403
    body = {"kullanici_adi": "other"}
    assert client.post(GRANT, json=body).status_code == 403
    for path in (INVITES, ADMINS):
        headers = {"Content-Type": "application/json"}
        assert (
            client.delete(f"{path}/unknown", headers=headers).status_code
            == 403
        )


def test_sahiplik_icin_yonetici_rolu_ve_mfa_gerekir(env):
    client, factory, ids, _ = env
    assert client.get(ACCESS).status_code == 401
    secret = pyotp.random_base32()
    with factory.begin() as db:
        admin = db.scalar(select(Kullanici).where(Kullanici.rol == "yonetici"))
        admin.yonetim_sahibi = True
        therapist = db.get(Kullanici, db.get(Uzman, ids[0]).kullanici_id)
        therapist.mfa_sirri = sifrele({"anahtar": secret})
        therapist.ek_yonetici = therapist.yonetim_sahibi = True
    assert login(client, 2).json()["yonetim_sahibi"] is False
    _cannot_delegate(client)
    assert not _login(client, therapist.email, secret)["yonetim_sahibi"]
    _cannot_delegate(client)


def test_sahip_kendini_silemez_csrf_olmadan_davet_edemez(owner):
    user_id = owner.get(ME).json()["id"]
    assert owner.delete(f"{ADMINS}/{user_id}").status_code == 403
    del owner.headers["X-CSRF-Token"]
    assert owner.post(INVITES, json={"email": EMAIL}).status_code == 403
    access = owner.get(ACCESS).json()
    assert access["davetler"] == []
    assert access["yoneticiler"] == [
        {
            "id": user_id,
            "email": "uzman2@example.com",
            "rol": "yonetici",
            "sahip": True,
            "kullanici_adi": None,
        }
    ]


def test_tek_kullanimlik_davet_yonetici_olusturur_ve_geri_alinir(env, owner):
    client, factory, _, _ = env
    start = int(time.time())
    body = _invite(owner)
    duplicate = owner.post(INVITES, json={"email": EMAIL.upper()})
    assert duplicate.status_code == 409
    pending = owner.get(ACCESS)
    [invite] = pending.json()["davetler"]
    assert invite["email"] == EMAIL
    assert body["token"] not in pending.text
    with factory() as db:
        row = db.get(YoneticiDaveti, invite["id"])
        assert row.token_ozeti == ozet(body["token"])
        assert start <= row.bitis - 86400 <= int(time.time())
        assert datetime.fromisoformat(invite["bitis"]).timestamp() == row.bitis

    wrong = {**body, "email": "baska@example.com"}
    assert client.post(ACCEPT, json=wrong).status_code == 400
    invalid = {**body, "token": "a" * len(body["token"])}
    assert client.post(ACCEPT, json=invalid).status_code == 400
    accepted = client.post(ACCEPT, json=body)
    assert accepted.status_code == 201, accepted.text
    assert client.post(ACCEPT, json=body).status_code == 400
    assert owner.post(INVITES, json={"email": EMAIL}).status_code == 409
    assert owner.get(ACCESS).json()["davetler"] == []
    secret = accepted.json()["mfa_anahtari"]
    assert pyotp.parse_uri(accepted.json()["mfa_uri"]).secret == secret
    session = _login(client, EMAIL, secret)
    assert session["rol"] == "yonetici"
    assert session["yonetici_erisimi"] is True
    assert session["yonetim_sahibi"] is False
    assert client.get("/api/yonetim/uzmanlar").status_code == 200
    assert client.get("/api/uzman/profil").status_code == 403
    _cannot_delegate(client)

    user_id = session["id"]
    assert owner.delete(f"{ADMINS}/{user_id}").status_code == 200
    assert client.get(ME).status_code == 401
    assert EMAIL not in owner.get(ACCESS).text
    with factory() as db:
        assert not db.get(Kullanici, user_id).aktif


@pytest.mark.parametrize("reason", ["iptal", "sure", "mevcut"])
def test_gecersiz_davet_hesap_acamaz(env, owner, reason):
    client, factory, _, _ = env
    body = _invite(owner)
    [invite] = owner.get(ACCESS).json()["davetler"]
    if reason == "iptal":
        response = owner.delete(f"{INVITES}/{invite['id']}")
        assert response.status_code == 200
    elif reason == "sure":
        with factory.begin() as db:
            db.get(YoneticiDaveti, invite["id"]).bitis = int(time.time()) - 1
    else:
        # Davet beklerken aynı adresle bir uzman başvurusu yapılmış.
        with factory.begin() as db:
            db.add(Kullanici(email=EMAIL, parola_ozeti="korunacak"))
    result = client.post(ACCEPT, json=body)
    assert result.status_code == (409 if reason == "mevcut" else 400)
    if reason != "mevcut":
        assert owner.get(ACCESS).json()["davetler"] == []
    with factory() as db:
        user = db.scalar(select(Kullanici).where(Kullanici.email == EMAIL))
        if reason == "mevcut":
            assert user.rol == "uzman" and user.parola_ozeti == "korunacak"
        else:
            assert user is None


@pytest.mark.parametrize(
    "reason", ["pasif", "arsiv", "onay", "inceleme", "mfa"]
)
def test_uygun_olmayan_uzmana_yetki_verilmez(env, owner, reason):
    _, factory, ids, _ = env
    with factory.begin() as db:
        profile = db.get(Uzman, ids[0])
        user = db.get(Kullanici, profile.kullanici_id)
        user.aktif = reason != "pasif"
        profile.arsivli = reason == "arsiv"
        profile.onayli = reason != "onay"
        if reason == "inceleme":
            db.scalar(
                select(TerapistDogrulama).where(
                    TerapistDogrulama.uzman_id == profile.id
                )
            ).durum = "pending"
        if reason != "mfa":
            user.mfa_sirri = sifrele({"anahtar": pyotp.random_base32()})
    target = {"kullanici_adi": profile.kullanici_adi}
    assert owner.post(GRANT, json=target).status_code in (404, 409)
    with factory() as db:
        assert not db.get(Kullanici, user.id).ek_yonetici


def test_uzman_yetkisi_iki_paneli_acar_kendi_profilini_onaylayamaz(env, owner):
    client, factory, ids, _ = env
    login(client)
    profile = client.get("/api/uzman/profil").json()
    secret = pyotp.random_base32()
    with factory.begin() as db:
        user_id = db.get(Uzman, ids[0]).kullanici_id
        user = db.get(Kullanici, user_id)
        user.mfa_sirri = sifrele({"anahtar": secret})
    username = profile["kullanici_adi"]
    partial = {"kullanici_adi": username[:-1]}
    assert owner.post(GRANT, json=partial).status_code == 404
    grant = owner.post(GRANT, json={"kullanici_adi": username})
    assert grant.status_code == 200, grant.text
    assert grant.json()["mesaj"]
    assert client.get(ME).status_code == 401
    assert username in owner.get(ACCESS).text
    session = _login(client, user.email, secret)
    assert session["rol"] == "uzman"
    assert session["yonetici_erisimi"] is True
    assert session["yonetim_sahibi"] is False
    assert client.get("/api/uzman/profil").json()["id"] == ids[0]
    assert client.get("/api/yonetim/uzmanlar").status_code == 200
    _cannot_delegate(client)
    own = f"/api/yonetim/uzmanlar/{ids[0]}"
    update = {key: profile[key] for key in ProfilGirdi.model_fields}
    assert client.patch(own, json={"onayli": True}).status_code == 403
    assert client.put(own, json=update).status_code == 403

    assert owner.delete(f"{ADMINS}/{user_id}").status_code == 200
    assert client.get(ME).status_code == 401
    session = _login(client, user.email, secret, offset=1)
    assert session["yonetici_erisimi"] is False
    assert client.get("/api/yonetim/uzmanlar").status_code == 403
    assert client.get("/api/uzman/profil").json() == profile


def test_uzman_basvurusunda_yetki_istenemez(env):
    client, _, ids, _ = env
    profile = client.get(f"/api/uzmanlar/{ids[0]}").json()
    body = {
        "email": EMAIL,
        "parola": PAROLA,
        "profil": {key: profile[key] for key in ProfilGirdi.model_fields},
    }
    url = "/api/oturum/basvuru"
    assert (
        client.post(url, json={**body, "rol": "yonetici"}).status_code == 422
    )
    for field in ("ek_yonetici", "yonetim_sahibi", "yonetici_erisimi"):
        assert client.post(url, json={**body, field: True}).status_code == 422
    accepted = client.post(url, json=body)
    assert accepted.status_code == 201
    session = _login(client, EMAIL, accepted.json()["mfa_anahtari"])
    assert session["rol"] == "uzman"
    assert not session["yonetici_erisimi"] and not session["yonetim_sahibi"]
    _cannot_delegate(client)

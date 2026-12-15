"""Birden fazla bileşenin birlikte çalıştığı entegrasyon senaryoları.

Başvuru/TOTP/onay ve arama SQLite ile PostgreSQL'de çalışır. Eşzamanlı yazma
gerçek PostgreSQL gerektirir; bellek içi SQLite bunun yerine geçmez. Redis
testi ayrı iki sınırlayıcının aynı sayacı paylaşmasını gerçek serviste ölçer.
"""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor

import pyotp
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from redis import Redis
from sqlalchemy import select

from app.main import app
from app.models import Kullanici, Uzman
from app.security import HizSiniri
from tests.conftest import PAROLA, login
from tests.test_appointments import payload


def test_basvuru_mfa_profil_onayi(env):
    """Ayrı TOTP sırları, şifreli saklama, giriş ve yönetici onayını
    birlikte sınar.
    """
    client, factory, ids, _ = env
    profile = client.get(f"/api/uzmanlar/{ids[0]}").json()
    for field in [
        "id",
        "kullanici_adi",
        "uye_olma",
        "kurucu_no",
        "onayli",
        "arsivli",
    ]:
        profile.pop(field)
    profile["egitim_derece"] = "Lisans"
    profile["ek_diplomalar"] = [
        {
            "derece": "Yüksek Lisans",
            "program": "Klinik Psikoloji",
            "universite": "Örnek Üniversitesi, Ankara",
        },
        {"derece": "Doktora (PhD)", "program": "Psikoloji", "universite": ""},
    ]
    profile["egitim"] = ["Şema Terapi, Temel Eğitim"]
    body = {"email": "yeni@example.com", "parola": PAROLA, "profil": profile}
    created = client.post("/api/oturum/basvuru", json=body)
    assert created.status_code == 201, created.text
    secret = created.json()["mfa_anahtari"]
    authenticator = pyotp.parse_uri(created.json()["mfa_uri"])
    assert authenticator.secret == secret
    assert authenticator.name == body["email"]
    assert authenticator.issuer == "Terapist.co"
    assert authenticator.digits == 6
    assert authenticator.interval == 30
    other = client.post(
        "/api/oturum/basvuru",
        json={**body, "email": "diger@example.com"},
    )
    assert other.status_code == 201
    other_authenticator = pyotp.parse_uri(other.json()["mfa_uri"])
    assert other_authenticator.name == "diger@example.com"
    assert other_authenticator.secret != secret
    with factory() as db:
        user = db.scalar(
            select(Kullanici).where(Kullanici.email == "yeni@example.com")
        )
        expert = db.scalar(select(Uzman).where(Uzman.kullanici_id == user.id))
        expert_id = expert.id
        assert not expert.onayli
        assert user.parola_ozeti.startswith("$argon2id$")
        assert secret not in user.mfa_sirri
    response = client.post(
        "/api/oturum/giris",
        json={
            "email": body["email"],
            "parola": PAROLA,
            "dogrulama_kodu": authenticator.now(),
        },
    )
    assert response.status_code == 200
    login(client, 2)
    assert (
        client.patch(
            f"/api/yonetim/uzmanlar/{expert_id}", json={"onayli": True}
        ).status_code
        == 204
    )
    published = client.get(f"/api/uzmanlar/{expert_id}")
    assert published.status_code == 200
    assert published.json()["egitim_derece"] == "Lisans"
    assert published.json()["ek_diplomalar"] == profile["ek_diplomalar"]
    assert published.json()["egitim"] == profile["egitim"]


def test_kullanici_adi_secimi_ve_cakisma(env):
    client, factory, ids, _ = env
    profile = client.get(f"/api/uzmanlar/{ids[0]}").json()
    for field in [
        "id",
        "kullanici_adi",
        "uye_olma",
        "kurucu_no",
        "onayli",
        "arsivli",
    ]:
        profile.pop(field)
    status = client.get("/api/oturum/kullanici-adi/ornekterapist")
    assert status.status_code == 200
    assert status.json()["musait"] is True
    body = {
        "email": "slug@example.com",
        "parola": PAROLA,
        "profil": profile,
        "kullanici_adi": "ornekterapist",
    }
    assert client.post("/api/oturum/basvuru", json=body).status_code == 201
    with factory() as db:
        assert db.scalar(
            select(Uzman.id).where(Uzman.kullanici_adi == "ornekterapist")
        )
    taken = client.get("/api/oturum/kullanici-adi/ornekterapist").json()
    assert taken["musait"] is False
    assert "ornekterapist2" in taken["oneriler"]
    duplicate = client.post(
        "/api/oturum/basvuru", json={**body, "email": "other-slug@example.com"}
    )
    assert duplicate.status_code == 409
    assert (
        client.get("/api/oturum/kullanici-adi/ornek-terapist").status_code
        == 422
    )
    assert client.get("/api/oturum/kullanici-adi/Bad_Name").status_code == 422
    assert client.get("/api/oturum/kullanici-adi/kesfet").status_code == 422
    assert (
        client.post(
            "/api/oturum/basvuru",
            json={
                **body,
                "email": "reserved@example.com",
                "kullanici_adi": "kesfet",
            },
        ).status_code
        == 422
    )


def test_turkce_arama_json_filtreleri(env):
    """Türkçe harfler doğru eşleşmeli; yüzde işareti SQL jokeri
    olmamalıdır.
    """
    client, factory, ids, _ = env
    with factory() as db:
        expert = db.get(Uzman, ids[0])
        expert.ad = "ÖZGÜR IŞIK"
        expert.ekoller = ["BDT"]
        expert.uzmanliklar = ["Kaygı"]
        db.commit()
    response = client.get(
        "/api/uzmanlar",
        params={
            "arama": "özgür ışık",
            "ekol": "BDT",
            "uzmanlik": "Kaygı",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["toplam"] == 1
    assert client.get("/api/uzmanlar?arama=%25").json()["toplam"] == 0
    assert client.get("/api/uzmanlar?ekol=EMDR").json()["toplam"] == 0


def test_es_zamanli_postgresql_talepleri(env):
    """Aynı saate iki istemciden yarışan talebin yalnızca biri 201
    almalıdır.
    """
    client, factory, ids, _ = env
    if factory.kw["bind"].dialect.name != "postgresql":
        pytest.skip("Eşzamanlılık gerçek PostgreSQL üzerinde sınanır.")
    body = payload(client, ids[0])

    def send():
        """Her iş parçacığında ayrı istemciyle aynı kurgusal talebi
        gönderir.
        """
        with TestClient(app, raise_server_exceptions=False) as other:
            return other.post(
                "/api/randevular",
                json=body,
                headers={"Origin": "http://localhost:5173"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = list(pool.map(lambda _: send(), range(2)))
    assert sorted(codes) == [201, 409]


@pytest.mark.skipif(not os.environ.get("TEST_REDIS_URL"), reason="Redis yok")
def test_redis_ortak_hiz_siniri():
    """İki sınırlayıcı örneği tek Redis kotasını paylaşmalı, ikincisi
    reddedilmelidir.
    """
    url = os.environ["TEST_REDIS_URL"]
    assert url == "redis://127.0.0.1:56379/0"
    first, second = HizSiniri(), HizSiniri()
    first.redis = Redis.from_url(url)
    second.redis = Redis.from_url(url)
    key = "test:" + secrets.token_urlsafe(32)
    first.kontrol(key, 1, 5)
    with pytest.raises(HTTPException) as error:
        second.kontrol(key, 1, 5)
    assert error.value.status_code == 429
    first.redis.close()
    second.redis.close()

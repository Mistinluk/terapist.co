"""Terminalde oluşturma, sahiplik ve erişim değişiklikleri."""

import sys
import time

import pytest
from sqlalchemy import select

from app import cli
from app.models import Kullanici, YoneticiDaveti
from app.security import sifrele
from tests.conftest import PAROLA


def test_sahip_olusturma_ve_yetki_devri(env, monkeypatch):
    _, factory, _, _ = env
    monkeypatch.setattr(cli, "SessionLocal", factory)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: PAROLA)
    email = "owner@example.com"

    def run(command, *args):
        monkeypatch.setattr(
            sys, "argv", ["cli", command, "--email", email, *args]
        )
        cli.main()

    def account():
        with factory() as db:
            return db.scalar(select(Kullanici).where(Kullanici.email == email))

    run("yonetici", "--sahip")
    owner = account()
    assert owner.yetki_yonetebilir
    with pytest.raises(SystemExit):
        run("yetki-al")
    with factory.begin() as db:
        db.add(
            YoneticiDaveti(
                email="invite@example.com",
                sahip_id=owner.id,
                token_ozeti="a" * 64,
                bitis=int(time.time()) + 60,
            )
        )
    run("sahipligi-al")
    with factory() as db:
        assert db.scalar(select(YoneticiDaveti)) is None
    assert account().yonetici_erisimi and not account().yonetim_sahibi
    run("yetki-al")
    assert not account().aktif
    run("yetki-ver")
    assert account().aktif and not account().yonetim_sahibi
    run("sahip-yap")
    assert account().yetki_yonetebilir


def test_terminal_uzman_rolunu_korur(env, monkeypatch):
    _, factory, _, _ = env
    monkeypatch.setattr(cli, "SessionLocal", factory)
    email = "uzman0@example.com"
    with factory.begin() as db:
        user = db.scalar(select(Kullanici).where(Kullanici.email == email))
        user.mfa_sirri = sifrele({"anahtar": "test"})
        user_id = user.id
    with pytest.raises(SystemExit):
        cli.yetki_degistir(email, "sahip-yap")
    for command, allowed in [("yetki-ver", True), ("yetki-al", False)]:
        cli.yetki_degistir(email, command)
        with factory() as db:
            user = db.get(Kullanici, user_id)
            assert user.aktif and user.rol == "uzman"
            assert user.yonetici_erisimi is allowed
            assert not user.yetki_yonetebilir

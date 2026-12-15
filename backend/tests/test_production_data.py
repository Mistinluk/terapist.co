"""Üretim işçileri kurgusal bir veritabanını açmamalıdır."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import cli, db, main
from app.config import get_settings
from app.eslestirme_verisi import UretimAyarlari, veri_ekle
from app.models import Kullanici, TerapistDogrulama, Uzman
from app.ornek_profiller import DEMO_BIYOGRAFI, uretim_verisini_dogrula
from scripts import railway_release


@pytest.fixture
def isolated_db(monkeypatch):
    """Yalnız bellekteki tabloları ve sahte bir Alembic çağrısını kullan."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    db.Base.metadata.create_all(engine)
    factory = sessionmaker(engine)
    monkeypatch.setattr(cli, "SessionLocal", factory)
    monkeypatch.setattr(db, "SessionLocal", factory)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(railway_release, "engine", engine)
    monkeypatch.setattr(railway_release, "subprocess", Mock())
    monkeypatch.delenv("SEED_DEMO", raising=False)
    try:
        yield factory
    finally:
        engine.dispose()


def test_railway_onizlemesi_ornekleri_bir_kez_kurar_ve_yayinlar(
    isolated_db, monkeypatch
):
    monkeypatch.setattr(get_settings(), "ortam", "onizleme")
    railway_release.main()
    railway_release.subprocess.run.assert_called_once_with(
        ["alembic", "upgrade", "head"], check=True
    )
    with isolated_db() as session:
        assert session.scalar(select(Uzman.id)) is None
    monkeypatch.setenv("SEED_DEMO", "1")
    railway_release.main()
    railway_release.main()
    with isolated_db() as session:
        assert not session.scalar(
            select(Kullanici.id).where(Kullanici.aktif.is_(True))
        )
    with TestClient(main.app) as client:
        results = client.get("/api/uzmanlar").json()
        assert results["toplam"] == 1006
        slug = results["sonuclar"][0]["kullanici_adi"]
        assert client.get(f"/{slug}").status_code == 200
        for host in ("terapist.co", "www.terapist.co"):
            headers = {"Host": host}
            assert client.get(f"/{slug}", headers=headers).status_code == 503
            assert (
                client.get("/api/uzmanlar", headers=headers).status_code == 503
            )


@pytest.mark.parametrize("source", ["demo", "tam-profil", "eslestirme"])
def test_uretim_eski_ve_arsivli_orneklerle_baslamaz(
    isolated_db, monkeypatch, source
):
    settings = get_settings()
    monkeypatch.setattr(settings, "ortam", "onizleme")
    if source == "demo":
        cli.demo()
    elif source == "tam-profil":
        cli.tam_profil()
    else:
        with isolated_db.begin() as session:
            veri_ekle(session, UretimAyarlari(adet=1, giris_hesabi=1))
    with TestClient(main.app) as client:
        assert client.get("/api/hazir").status_code == 200

    # Önceki sürümlerde doğrulama notu olmayabilir.
    with isolated_db.begin() as session:
        session.execute(update(TerapistDogrulama).values(notlar=""))
        session.execute(update(Uzman).values(onayli=False, arsivli=True))
        rows = session.execute(select(Uzman.id, Uzman.ad)).all()

    monkeypatch.setattr(settings, "ortam", "uretim")
    with pytest.raises(RuntimeError, match="VERITABANI_URL") as error:
        with TestClient(main.app):
            pytest.fail("Kurgusal verilerle üretim başlatıldı.")
    assert all(name not in str(error.value) for _, name in rows)
    with pytest.raises(RuntimeError, match="VERITABANI_URL"):
        railway_release.main()
    with isolated_db() as session:
        assert session.execute(select(Uzman.id, Uzman.ad)).all() == rows


def test_duzenlenmis_ornek_hesap_onay_notundan_taninir(
    isolated_db, monkeypatch
):
    monkeypatch.setattr(get_settings(), "ortam", "gelistirme")
    with isolated_db.begin() as session:
        veri_ekle(session, UretimAyarlari(adet=1, giris_hesabi=1))
        session.execute(update(Uzman).values(biyografi="Yeni açıklama"))
    monkeypatch.setattr(get_settings(), "ortam", "uretim")
    with pytest.raises(RuntimeError, match="VERITABANI_URL"):
        uretim_verisini_dogrula(main.engine)


def test_basvuru_metni_tek_basina_uretimi_durduramaz(env, monkeypatch):
    _, factory, ids, _ = env
    with factory.begin() as session:
        profile = session.get(Uzman, ids[0])
        profile.onayli = False
        profile.biyografi = DEMO_BIYOGRAFI
        user = session.get(Kullanici, profile.kullanici_id)
        user.email = "ornek0@example.com"
        session.execute(
            update(TerapistDogrulama)
            .where(TerapistDogrulama.uzman_id == profile.id)
            .values(durum="pending", incelenme=None)
        )
    monkeypatch.setattr(get_settings(), "ortam", "uretim")
    monkeypatch.delenv("SEED_DEMO", raising=False)
    uretim_verisini_dogrula(factory.kw["bind"])


def test_uretimde_ornek_komutlari_ve_yayin_ayari_reddedilir(
    isolated_db, monkeypatch
):
    monkeypatch.setattr(get_settings(), "ortam", "uretim")
    for command in (cli.demo, cli.tam_profil):
        with pytest.raises(SystemExit, match="Üretimde"):
            command()
    with isolated_db() as session:
        assert session.scalar(select(Uzman.id)) is None
    monkeypatch.setenv("SEED_DEMO", "1")
    with pytest.raises(RuntimeError, match="SEED_DEMO"):
        railway_release.main()
    railway_release.subprocess.run.assert_not_called()
    with pytest.raises(RuntimeError, match="SEED_DEMO"), TestClient(main.app):
        pytest.fail("Üretim, SEED_DEMO açıkken başlatıldı.")
    monkeypatch.setenv("SEED_DEMO", "0")
    railway_release.main()
    with TestClient(main.app) as client:
        assert client.get("/api/hazir").status_code == 200


def test_uretim_dogrulama_hatasinda_sirlari_yazdirmaz(monkeypatch):
    monkeypatch.setattr(get_settings(), "ortam", "uretim")
    monkeypatch.delenv("SEED_DEMO", raising=False)
    broken = Mock()
    broken.connect.side_effect = OperationalError(
        "gizli_sorgu", {}, RuntimeError("gizli_adres")
    )
    with pytest.raises(RuntimeError, match="denetlenemedi") as error:
        uretim_verisini_dogrula(broken)
    assert "gizli" not in str(error.value)
    assert error.value.__suppress_context__

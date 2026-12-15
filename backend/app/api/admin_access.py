"""Sahibin yönettiği erişim ve ayrı yönetici hesabına tek kullanımlık davet."""

import secrets
import time
from datetime import UTC, datetime

import pyotp
from fastapi import APIRouter, HTTPException, Request
from pydantic import EmailStr, Field, SecretStr
from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError

from app.accounts import mfa_yaniti
from app.admin_access import yetki_al, yetki_ver
from app.config import get_settings
from app.models import Kullanici, Uzman, YoneticiDaveti
from app.schemas import Sema
from app.security import (
    Db,
    YonetimSahibi,
    denetle,
    hiz_siniri,
    istemci,
    ozet,
    parolalar,
    sifrele,
)

router = APIRouter(tags=["Yönetici erişimi"])


class DavetGirdi(Sema):
    email: EmailStr = Field(max_length=254)


class KabulGirdi(DavetGirdi):
    token: SecretStr = Field(min_length=1, max_length=128)
    parola: SecretStr = Field(min_length=14, max_length=128)


class UzmanGirdi(Sema):
    kullanici_adi: str = Field(min_length=1, max_length=80)


def bitis_zamani(invite: YoneticiDaveti) -> str:
    return datetime.fromtimestamp(invite.bitis, UTC).isoformat()


@router.get("/yonetim/erisim")
def erisimler(sahip: YonetimSahibi, db: Db):
    admins = db.execute(
        select(Kullanici, Uzman.kullanici_adi)
        .outerjoin(Uzman, Uzman.kullanici_id == Kullanici.id)
        .where(
            Kullanici.aktif.is_(True),
            or_(Kullanici.rol == "yonetici", Kullanici.ek_yonetici.is_(True)),
        )
        .order_by(Kullanici.yonetim_sahibi.desc(), Kullanici.email)
    )
    invites = db.scalars(
        select(YoneticiDaveti)
        .where(YoneticiDaveti.bitis > int(time.time()))
        .order_by(YoneticiDaveti.bitis)
    )
    return {
        "yoneticiler": [
            {
                "id": user.id,
                "email": user.email,
                "rol": user.rol,
                "sahip": user.yonetim_sahibi,
                "kullanici_adi": username,
            }
            for user, username in admins
        ],
        "davetler": [
            {"id": d.id, "email": d.email, "bitis": bitis_zamani(d)}
            for d in invites
        ],
    }


@router.post("/yonetim/erisim/uzman")
def uzman_yetkilendir(body: UzmanGirdi, sahip: YonetimSahibi, db: Db):
    target = db.scalar(
        select(Kullanici)
        .join(Uzman, Uzman.kullanici_id == Kullanici.id)
        .where(Uzman.kullanici_adi == body.kullanici_adi.lower())
        .with_for_update()
    )
    if not target:
        raise HTTPException(404, "Uzman bulunamadı.")
    try:
        yetki_ver(db, target, sahip.id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    db.commit()
    return {"mesaj": "Yönetici erişimi verildi. Uzman tekrar giriş yapmalı."}


@router.delete("/yonetim/erisim/yoneticiler/{hesap_id}")
def yetki_kaldir(hesap_id: str, sahip: YonetimSahibi, db: Db):
    target = db.get(Kullanici, hesap_id, with_for_update=True)
    if not target:
        raise HTTPException(404, "Hesap bulunamadı.")
    if target.yonetim_sahibi:
        raise HTTPException(403, "Sahip erişimi panelden kaldırılamaz.")
    try:
        yetki_al(db, target, sahip.id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    db.commit()
    return {"mesaj": "Yönetici erişimi kaldırıldı ve oturumlar kapatıldı."}


@router.post("/yonetim/erisim/davetler", status_code=201)
def davet_et(body: DavetGirdi, sahip: YonetimSahibi, db: Db):
    hiz_siniri.kontrol("yonetici-davet:" + sahip.id, 20, 3600)
    email = body.email.lower()
    if db.scalar(select(Kullanici.id).where(Kullanici.email == email)):
        raise HTTPException(409, "Bu e-posta adresiyle bir hesap zaten var.")
    now = int(time.time())
    db.execute(delete(YoneticiDaveti).where(YoneticiDaveti.bitis <= now))
    token = secrets.token_urlsafe(32)
    invite = YoneticiDaveti(
        email=email,
        sahip_id=sahip.id,
        token_ozeti=ozet(token),
        bitis=now + 86400,
    )
    db.add(invite)
    try:
        db.flush()
        denetle(db, "yonetici.davet", sahip.id, invite.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Önce bekleyen daveti iptal edin.") from None
    host = get_settings().uygulama_adresi.rstrip("/")
    return {
        "baglanti": f"{host}/yonetim/davet#{token}",
        "bitis": bitis_zamani(invite),
    }


@router.delete("/yonetim/erisim/davetler/{davet_id}")
def iptal_et(davet_id: str, sahip: YonetimSahibi, db: Db):
    if not db.execute(
        delete(YoneticiDaveti).where(YoneticiDaveti.id == davet_id)
    ).rowcount:
        raise HTTPException(404, "Davet bulunamadı.")
    denetle(db, "yonetici.davet_iptal", sahip.id, davet_id)
    db.commit()
    return {"mesaj": "Davet iptal edildi."}


@router.post("/oturum/yonetici-daveti", status_code=201)
def daveti_kabul_et(body: KabulGirdi, request: Request, db: Db):
    hiz_siniri.kontrol("yonetici-kabul:" + istemci(request), 10)
    email = body.email.lower()
    # Silme ve hesap açma aynı işlemde. Eşzamanlı iki kabulden biri kazanır.
    invite = db.scalar(
        delete(YoneticiDaveti)
        .where(
            YoneticiDaveti.token_ozeti == ozet(body.token.get_secret_value()),
            YoneticiDaveti.email == email,
            YoneticiDaveti.bitis > int(time.time()),
        )
        .returning(YoneticiDaveti)
    )
    owner = db.get(Kullanici, invite.sahip_id) if invite else None
    if not owner or not owner.yetki_yonetebilir:
        raise HTTPException(400, "Davet geçersiz veya süresi dolmuş.")
    secret = pyotp.random_base32()
    user = Kullanici(
        email=email,
        rol="yonetici",
        parola_ozeti=parolalar.hash(body.parola.get_secret_value()),
        mfa_sirri=sifrele({"anahtar": secret}),
    )
    db.add(user)
    try:
        db.flush()
        denetle(db, "yonetici.davet_kabul", user.id, invite.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Bu adres için hesap açılamadı.") from None
    return mfa_yaniti(user, secret, "Yönetici hesabınız oluşturuldu.")

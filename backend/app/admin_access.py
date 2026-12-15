"""Panel ve işletici komutları aynı yetki ve oturum kurallarını uygular."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import (
    Kullanici,
    Oturum,
    TerapistDogrulama,
    Uzman,
    YoneticiDaveti,
)
from app.security import denetle


def erisim_degisti(
    db: Session, hedef: Kullanici, islem: str, sahip_id: str | None
) -> None:
    db.execute(delete(Oturum).where(Oturum.kullanici_id == hedef.id))
    denetle(db, islem, sahip_id, hedef.id)


def yetki_ver(
    db: Session, hedef: Kullanici, sahip_id: str | None = None
) -> None:
    """Yalnız işletici, kapatılmış bir yönetici hesabını yeniden açabilir."""
    if hedef.yonetici_erisimi:
        raise ValueError("Hesabın zaten yönetici erişimi var.")
    if not hedef.mfa_sirri:
        raise ValueError("İki adımlı doğrulama gereklidir.")
    if hedef.rol == "yonetici" and sahip_id is None:
        hedef.aktif = True
    elif hedef.rol == "uzman" and hedef.aktif:
        verified = db.scalar(
            select(Uzman.id)
            .join(TerapistDogrulama, TerapistDogrulama.uzman_id == Uzman.id)
            .where(
                Uzman.kullanici_id == hedef.id,
                Uzman.onayli.is_(True),
                Uzman.arsivli.is_(False),
                TerapistDogrulama.durum == "verified",
            )
            .with_for_update()
        )
        if not verified:
            raise ValueError("Uzman onaylı ve doğrulanmış olmalıdır.")
        hedef.ek_yonetici = True
    else:
        raise ValueError("Bu hesaba yönetici erişimi verilemez.")
    erisim_degisti(db, hedef, "yonetici.yetki_ver", sahip_id)


def yetki_al(
    db: Session, hedef: Kullanici, sahip_id: str | None = None
) -> None:
    if hedef.yonetim_sahibi:
        raise ValueError("Önce terminalden sahipliği kaldırın.")
    if hedef.rol == "uzman" and hedef.ek_yonetici:
        hedef.ek_yonetici = False
    elif hedef.rol == "yonetici" and hedef.aktif:
        hedef.aktif = False
    else:
        raise ValueError("Hesabın yönetici erişimi yok.")
    erisim_degisti(db, hedef, "yonetici.yetki_al", sahip_id)


def sahipligi_degistir(db: Session, hedef: Kullanici, ver: bool) -> None:
    """Sahiplik, sadece sunucu terminalinden verilir veya kaldırılır."""
    if hedef.rol != "yonetici" or not hedef.aktif or not hedef.mfa_sirri:
        raise ValueError("İki adımlı doğrulamalı yönetici hesabı gereklidir.")
    if hedef.yonetim_sahibi == ver:
        raise ValueError("Hesap zaten bu durumda.")
    hedef.yonetim_sahibi = ver
    if not ver:
        db.execute(
            delete(YoneticiDaveti).where(YoneticiDaveti.sahip_id == hedef.id)
        )
    action = "yonetici.sahip_yap" if ver else "yonetici.sahipligi_al"
    erisim_degisti(db, hedef, action, None)

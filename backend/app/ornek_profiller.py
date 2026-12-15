"""Kurgusal profilleri önizlemede onarır ve üretimden uzak tutar.

Eski üreticiler onayli=True yazıyor, fakat profil sayfasının gerektirdiği
TerapistDogrulama kaydını oluşturmuyordu. E-posta ve biyografi birlikte
tanınır; gerçek başvurulara veya mevcut inceleme kararlarına dokunulmaz.
"""

import os
import re
import time

from sqlalchemy import Engine, and_, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Kullanici, TerapistDogrulama, Uzman

DEMO_BIYOGRAFI = (
    "Bu profil uygulamayı göstermek için hazırlanmış kurgusal bir örnektir. "
    "Gerçek bir uzmana ait değildir."
)
ESLESTIRME_ETIKETI = "[Kurgusal eşleştirme verisi v1]"
DEMO_EPOSTA = r"ornek[0-5]@example\.com"
ESLESTIRME_EPOSTA = r"eslestirme[0-9]{4,}@example\.com"
DEMO_ONAY_NOTU = "Kurgusal önizleme; gerçek mesleki onay değildir."
TAM_PROFIL_ADRESI = "uzm-psk-deniz-yalin-demo"
TAM_PROFIL_EPOSTA = "deniz.yalin.demo@example.com"
TAM_PROFIL_ONAY_NOTU = "Yalnız geliştirme ortamı için kurgusal profil."


def ornek_kurulum_istendi(ortam: str) -> bool:
    """SEED_DEMO üretimde yanlışlıkla açık bırakılırsa dağıtımı durdur."""
    value = os.environ.get("SEED_DEMO", "").strip().lower()
    if ortam == "uretim" and value not in {"", "0", "false", "off", "no"}:
        raise RuntimeError("Üretimde SEED_DEMO değişkenini kaldırın.")
    if value == "1" and ortam != "onizleme":
        raise RuntimeError("SEED_DEMO yalnızca önizlemede kullanılabilir.")
    return value == "1"


def uretim_verisini_dogrula(engine: Engine) -> None:
    """Yalnız varlık sorgusu yapar. Hiçbir kaydı değiştirmez veya yazdırmaz."""
    if get_settings().ortam != "uretim":
        return
    ornek_kurulum_istendi("uretim")
    # Eski veri üreticileri doğrulama notu bırakmıyordu. Başvuranın kendi
    # yazdığı e-posta ve metin tek başına sunucunun açılmasını engellememeli.
    legacy = and_(
        or_(
            Uzman.onayli.is_(True),
            Uzman.arsivli.is_(True),
            Kullanici.aktif.is_(False),
            TerapistDogrulama.id.is_(None),
        ),
        or_(
            and_(
                Kullanici.email.regexp_match(f"^{DEMO_EPOSTA}$"),
                Uzman.biyografi == DEMO_BIYOGRAFI,
            ),
            and_(
                Kullanici.email.regexp_match(f"^{ESLESTIRME_EPOSTA}$"),
                Uzman.biyografi.startswith(ESLESTIRME_ETIKETI),
            ),
            Kullanici.email == TAM_PROFIL_EPOSTA,
        ),
    )
    demo = (
        select(1)
        .select_from(Uzman)
        .join(Kullanici, Kullanici.id == Uzman.kullanici_id)
        .outerjoin(TerapistDogrulama, TerapistDogrulama.uzman_id == Uzman.id)
        .where(
            or_(
                TerapistDogrulama.notlar.in_(
                    [DEMO_ONAY_NOTU, TAM_PROFIL_ONAY_NOTU]
                ),
                Uzman.kullanici_adi == TAM_PROFIL_ADRESI,
                legacy,
            )
        )
    )
    try:
        with engine.connect() as connection:
            found = connection.scalar(select(demo.exists()))
    except SQLAlchemyError:
        raise RuntimeError(
            "Üretim veritabanı denetlenemedi. Bağlantıyı ve şema "
            "geçişlerini kontrol edin."
        ) from None
    if found:
        raise RuntimeError(
            "Kurgusal profiller bulundu. VERITABANI_URL için örnek veri "
            "içermeyen ayrı bir üretim veritabanı kullanın."
        )


def ornek_dogrulamalarini_tamamla(db: Session) -> int:
    """Eksik demo doğrulamalarını ekler; tekrar çalıştırma kararları ezmez.

    İşlem çağıranın transaction'ındadır. Üretimde çalışmaz, hesap/parola ve
    randevu değiştirmez; girişe kapalı örneklerin girişini de açmaz.
    """
    if get_settings().ortam not in {"gelistirme", "test", "onizleme"}:
        raise ValueError("Kurgusal profil onarımı üretimde çalıştırılamaz.")
    rows = db.execute(
        select(Uzman, Kullanici.email)
        .join(Kullanici, Kullanici.id == Uzman.kullanici_id)
        .outerjoin(TerapistDogrulama, TerapistDogrulama.uzman_id == Uzman.id)
        .where(
            Uzman.onayli.is_(True),
            Uzman.arsivli.is_(False),
            TerapistDogrulama.id.is_(None),
        )
    )
    added = 0
    now = int(time.time())
    for profile, email in rows:
        basic = (
            re.fullmatch(DEMO_EPOSTA, email)
            and profile.biyografi == DEMO_BIYOGRAFI
        )
        matching = re.fullmatch(
            ESLESTIRME_EPOSTA, email
        ) and profile.biyografi.startswith(ESLESTIRME_ETIKETI)
        if not basic and not matching:
            continue
        db.add(
            TerapistDogrulama(
                uzman_id=profile.id,
                durum="verified",
                gonderilme=now,
                incelenme=now,
                notlar=DEMO_ONAY_NOTU,
            )
        )
        added += 1
    db.flush()
    return added

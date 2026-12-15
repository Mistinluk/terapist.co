import { FormEvent, useState } from "react";
import { Copy, MailPlus, ShieldPlus } from "lucide-react";
import { api, tarih } from "../lib/api";
import { useApi } from "../lib/useApi";
import { Status } from "./Status";
import "./AdminAccess.css";

type Admin = {
  id: string;
  email: string;
  rol: "uzman" | "yonetici";
  sahip: boolean;
  kullanici_adi: string | null;
};
type PendingInvite = { id: string; email: string; bitis: string };
type AccessList = { yoneticiler: Admin[]; davetler: PendingInvite[] };
type Invitation = { baglanti: string; bitis: string };

const endpoint = "/yonetim/erisim";

function InvitationLink({
  invitation,
  onClose,
}: {
  invitation: Invitation & { email: string };
  onClose: () => void;
}) {
  const [feedback, setFeedback] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(invitation.baglanti);
      setFeedback("Davet bağlantısı kopyalandı.");
    } catch {
      setFeedback("Bağlantıyı yukarıdaki alandan elle kopyalayın.");
    }
  }
  return (
    <div>
      <h3 role="status">Davet bağlantısı hazır</h3>
      <p className="muted small">
        Bağlantıyı yalnızca <strong>{invitation.email}</strong> adresinin
        sahibiyle özel olarak paylaşın. Bu ekranı kapattığınızda bağlantıyı
        tekrar göremezsiniz.
      </p>
      <label className="field">
        {tarih(invitation.bitis)} tarihine kadar geçerli
        <input
          type="text"
          readOnly
          value={invitation.baglanti}
          autoComplete="off"
          onFocus={(event) => event.currentTarget.select()}
          aria-label="Tek kullanımlık davet bağlantısı"
        />
      </label>
      <div className="actions">
        <button type="button" className="button" onClick={copy}>
          <Copy size={16} aria-hidden="true" /> Bağlantıyı kopyala
        </button>
        <button type="button" className="button secondary" onClick={onClose}>
          Kapat
        </button>
      </div>
      {feedback && (
        <p className="small" role="status">
          {feedback}
        </p>
      )}
    </div>
  );
}

export function AdminAccess() {
  const { data, loading, error, reload } = useApi<AccessList>(endpoint);
  const [invitation, setInvitation] = useState<
    Invitation & { email: string }
  >();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [failure, setFailure] = useState("");
  const disabled = busy || loading || !!error;

  async function change(
    path: string,
    body?: { email: string } | { kullanici_adi: string },
  ) {
    if (disabled) return false;
    setBusy(true);
    setFailure("");
    setMessage("");
    try {
      const result = await api<Invitation | { mesaj: string }>(
        `${endpoint}/${path}`,
        body
          ? { method: "POST", body: JSON.stringify(body) }
          : { method: "DELETE" },
      );
      if ("mesaj" in result) setMessage(result.mesaj);
      else if (body && "email" in body)
        setInvitation({ ...result, email: body.email });
      reload();
      return true;
    } catch (cause) {
      setFailure((cause as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function invite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email")).trim();
    void change("davetler", { email });
  }

  async function grant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const username = String(new FormData(form).get("kullanici_adi"))
      .trim()
      .replace(/^@/, "");
    if (
      !window.confirm(
        `@${username} hesabına yönetici yetkisi verilsin mi? Uzmanın açık oturumları kapanır. Yeniden giriş yaptığında hem uzman hem yönetim paneline erişebilir.`,
      )
    )
      return;
    if (await change("uzman", { kullanici_adi: username })) form.reset();
  }

  function revoke(admin: Admin) {
    const effect =
      admin.rol === "uzman"
        ? "Uzman hesabı ve profili korunur."
        : "Bu yönetici hesabı devre dışı kalır.";
    if (
      window.confirm(
        `${admin.email} için yönetici yetkisi kaldırılsın mı? Açık oturumlar kapanır. ${effect}`,
      )
    ) {
      void change(`yoneticiler/${admin.id}`);
    }
  }

  async function cancel(invite: PendingInvite) {
    if (
      !window.confirm(
        `${invite.email} için davet iptal edilsin mi? Bağlantı artık kullanılamaz.`,
      )
    )
      return;
    if (
      (await change(`davetler/${invite.id}`)) &&
      invite.email.toLowerCase() === invitation?.email.toLowerCase()
    ) {
      setInvitation(undefined);
    }
  }

  return (
    <div className="admin-section-stack admin-access">
      <Status loading={loading && !data} error={error} retry={reload} />
      {message && (
        <p role="status" className="notice">
          {message}
        </p>
      )}
      {failure && (
        <p role="alert" className="notice error">
          {failure}
        </p>
      )}
      {data && (
        <>
          <div className="admin-access-forms">
            <section className="admin-panel-card">
              {invitation ? (
                <InvitationLink
                  invitation={invitation}
                  onClose={() => setInvitation(undefined)}
                />
              ) : (
                <form onSubmit={invite}>
                  <h3>Yeni yönetici davet et</h3>
                  <p className="muted small">
                    Ayrı bir yönetici hesabı için 24 saat geçerli, tek
                    kullanımlık bağlantı oluşturun. E-posta otomatik
                    gönderilmez.
                  </p>
                  <label className="field">
                    Davet edilecek e-posta adresi
                    <input
                      type="email"
                      name="email"
                      autoComplete="off"
                      maxLength={254}
                      required
                      disabled={disabled}
                    />
                  </label>
                  <button type="submit" className="button" disabled={disabled}>
                    <MailPlus size={16} aria-hidden="true" /> Davet bağlantısı
                    oluştur
                  </button>
                </form>
              )}
            </section>
            <form className="admin-panel-card" onSubmit={grant}>
              <h3>Mevcut uzmana yetki ver</h3>
              <p className="muted small">
                Profili onaylanmış ve iki adımlı doğrulamayı kurmuş bir uzman
                kendi hesabıyla yönetim paneline de erişebilir.
              </p>
              <label className="field">
                Uzmanın kullanıcı adı
                <input
                  name="kullanici_adi"
                  autoComplete="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  pattern="@?[a-z0-9\-]+"
                  title="Profil adresinin sonundaki kullanıcı adını yazın."
                  maxLength={81}
                  required
                  disabled={disabled}
                />
              </label>
              <button type="submit" className="button" disabled={disabled}>
                <ShieldPlus size={16} aria-hidden="true" /> Yönetici yetkisi ver
              </button>
            </form>
          </div>

          <section className="admin-panel-card" aria-labelledby="active-admins">
            <div className="admin-card-header">
              <h3 id="active-admins">Yöneticiler</h3>
              <strong>{data.yoneticiler.length} hesap</strong>
            </div>
            <div className="admin-reference-list">
              {data.yoneticiler.map((admin) => (
                <article key={admin.id}>
                  <div>
                    <strong>{admin.email}</strong>
                    <p>
                      {admin.sahip
                        ? "Platform sahibi"
                        : admin.rol === "uzman"
                          ? `Uzman ve yönetici · @${admin.kullanici_adi}`
                          : "Yönetici"}
                    </p>
                  </div>
                  {!admin.sahip && (
                    <button
                      type="button"
                      className="button danger"
                      disabled={disabled}
                      onClick={() => revoke(admin)}
                      aria-label={`${admin.email} için yetkiyi kaldır`}
                    >
                      Yetkiyi kaldır
                    </button>
                  )}
                </article>
              ))}
            </div>
          </section>
          <section
            className="admin-panel-card"
            aria-labelledby="pending-admins"
          >
            <div className="admin-card-header">
              <h3 id="pending-admins">Bekleyen yönetici davetleri</h3>
              <strong>{data.davetler.length} davet</strong>
            </div>
            {!data.davetler.length && (
              <p className="muted small">Bekleyen davet yok.</p>
            )}
            <div className="admin-reference-list">
              {data.davetler.map((invite) => (
                <article key={invite.id}>
                  <div>
                    <strong>{invite.email}</strong>
                    <p>
                      <time dateTime={invite.bitis}>{tarih(invite.bitis)}</time>{" "}
                      tarihine kadar geçerli
                    </p>
                  </div>
                  <button
                    type="button"
                    className="button secondary"
                    disabled={disabled}
                    onClick={() => cancel(invite)}
                    aria-label={`${invite.email} için daveti iptal et`}
                  >
                    Daveti iptal et
                  </button>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}

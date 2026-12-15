import { FormEvent, useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { MfaSetup } from "../components/MfaSetup";
import { api, type MfaSonucu } from "../lib/api";
import { usePageMetadata } from "../lib/seoMetadata";

export function AdminInvitation() {
  usePageMetadata({
    title: "Yönetici daveti | terapist.co",
    description: "Davetinizle yönetici hesabınızı oluşturun.",
    path: "/yonetim/davet",
    robots: "noindex, nofollow",
  });
  const { hash, pathname } = useLocation();
  const navigate = useNavigate();
  const [token, setToken] = useState(() => hash.slice(1));
  const [result, setResult] = useState<MfaSonucu>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    // Aynı sekmede yeni bir davet açıldığında da anahtarı yalnız bellekte tut.
    if (!hash) return;
    setToken(hash.slice(1));
    setError("");
    void navigate(pathname, { replace: true });
  }, [hash, pathname, navigate]);

  async function accept(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || busy) return;
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const setup = await api<MfaSonucu>("/oturum/yonetici-daveti", {
        method: "POST",
        body: JSON.stringify({
          token,
          email: String(form.get("email")).trim(),
          parola: form.get("parola"),
        }),
      });
      setResult(setup);
      setToken("");
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (result) return <MfaSetup result={result} />;
  return (
    <section className="auth-card">
      <span className="auth-icon">
        <ShieldCheck aria-hidden="true" />
      </span>
      <span className="eyebrow">YÖNETİCİ DAVETİ</span>
      {!token ? (
        <>
          <h1>Davet bağlantısı eksik</h1>
          <p className="muted">
            Size iletilen bağlantının tamamını yeniden açın. Daveti zaten kabul
            ettiyseniz hesabınıza giriş yapın.
          </p>
          <Link className="button" to="/giris">
            Giriş yap
          </Link>
        </>
      ) : (
        <>
          <h1>Yönetici hesabınızı oluşturun</h1>
          <p className="muted">
            Davet edildiğiniz e-posta adresini kullanın. Bir sonraki adımda iki
            adımlı doğrulamayı kuracaksınız.
          </p>
          <form method="post" onSubmit={accept}>
            <label className="field">
              E-posta adresi
              <input
                name="email"
                type="email"
                autoComplete="username"
                maxLength={254}
                required
              />
            </label>
            <label className="field">
              Parola (en az 14 karakter)
              <input
                name="parola"
                type="password"
                autoComplete="new-password"
                minLength={14}
                maxLength={128}
                required
              />
            </label>
            {error && (
              <p className="notice error" role="alert">
                {error}
              </p>
            )}
            <button className="button full-width" type="submit" disabled={busy}>
              {busy
                ? "Hesap oluşturuluyor…"
                : "Daveti kabul et ve hesabı oluştur"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}

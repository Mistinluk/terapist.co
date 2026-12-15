import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { AuthContext, type User } from "../lib/auth";

const therapist: User = { id: "t", rol: "uzman", csrf: "" };
const administrator: User = { id: "a", rol: "yonetici", csrf: "" };
const dual = { ...therapist, yonetici_erisimi: true };

function renderPage(path: string, user: User | null) {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <AuthContext.Provider
        value={{ user, ready: true, login: vi.fn(), logout: vi.fn() }}
      >
        <App />
      </AuthContext.Provider>
    </MemoryRouter>,
  );
}

describe("Yönetim ve uzman panelleri", () => {
  it("yetki verilmeyen uzman yönetim bağlantısını ve paneli göremez", () => {
    const html = renderPage("/yonetim?sekme=erisim", therapist);
    expect(html).toContain('href="/panel"');
    expect(html).not.toContain('href="/yonetim"');
    expect(html).toContain("Bu sayfa için yetkiniz yok");
    expect(html).not.toContain("Yönetici erişimi");
  });

  it("yönetici olan uzman iki panel arasında hesabını değiştirmeden geçebilir", () => {
    for (const [path, title] of [
      ["/panel", "Uzman çalışma alanı"],
      ["/yonetim", "Yönetim çalışma alanı"],
    ]) {
      const html = renderPage(path, dual);
      expect(html).toContain('href="/panel"');
      expect(html).toContain('href="/yonetim"');
      expect(html).toContain(`aria-label="${title}"`);
      expect(html).toMatch(
        new RegExp(`<a [^>]*aria-current="page"[^>]*href="${path}"`),
      );
      expect(html).not.toContain("Bu sayfa için yetkiniz yok");
    }
  });

  it("ayrı yönetici hesabına uzman paneli sunulmaz", () => {
    const html = renderPage("/panel", administrator);
    expect(html).not.toContain('href="/panel"');
    expect(html).toContain('href="/yonetim"');
    expect(html).toContain("Bu sayfa için yetkiniz yok");
  });

  it("sahip olmayan yönetici doğrudan bağlantıyla da erişim sekmesini açamaz", () => {
    for (const user of [administrator, dual]) {
      const html = renderPage("/yonetim?sekme=erisim", user);
      expect(html).toContain("<h2>Genel bakış ve analitik</h2>");
      expect(html).not.toContain("Yönetici erişimi");
      expect(html).not.toContain("admin-access");
    }
  });

  it("sahip hesabı her iki menüden yönetici erişimi sekmesini açabilir", () => {
    const html = renderPage("/yonetim?sekme=erisim", {
      ...administrator,
      yonetim_sahibi: true,
    });
    expect(html.match(/href="\/yonetim\?sekme=erisim"/g)).toHaveLength(2);
    expect(html).toContain("<h2>Yönetici erişimi</h2>");
    expect(html).toContain("admin-access");
  });

  it("yönetici daveti giriş gerektirmez, anahtar ekrana yazılmaz", () => {
    const html = renderPage("/yonetim/davet#SENTINEL", null);
    expect(html).toContain("Yönetici hesabınızı oluşturun");
    expect(html).not.toContain("SENTINEL");
    expect(html).not.toContain("admin-dashboard");
  });
});

import { StrictMode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { useApi } from "../lib/useApi";
import { AdminInvitation } from "../pages/AdminInvitation";
import { AdminAccess } from "./AdminAccess";

vi.mock("../lib/useApi", () => ({ useApi: vi.fn() }));

describe("Yönetici erişimi", () => {
  it("sahibi korur, diğer hesapların yetkilerini ve davetleri ayrı yönetir", () => {
    vi.mocked(useApi).mockReturnValue({
      loading: false,
      error: "",
      reload: vi.fn(),
      data: {
        yoneticiler: [
          {
            id: "1",
            email: "owner@example.org",
            rol: "yonetici",
            sahip: true,
            kullanici_adi: null,
          },
          {
            id: "2",
            email: "admin@example.org",
            rol: "yonetici",
            sahip: false,
            kullanici_adi: null,
          },
          {
            id: "3",
            email: "therapist@example.org",
            rol: "uzman",
            sahip: false,
            kullanici_adi: "uzmantest",
          },
        ],
        davetler: [
          {
            id: "4",
            email: "invite@example.org",
            bitis: "2026-01-24T00:00:00Z",
          },
        ],
      },
    });
    const html = renderToStaticMarkup(<AdminAccess />);
    expect(useApi).toHaveBeenCalledWith("/yonetim/erisim");
    expect(html).toContain("Davet bağlantısı oluştur");
    expect(html).toContain("Yönetici yetkisi ver");
    expect(html).toContain("Platform sahibi");
    expect(html).not.toContain("owner@example.org için yetkiyi kaldır");
    expect(html).toContain("admin@example.org için yetkiyi kaldır");
    expect(html).toContain("Uzman ve yönetici · @uzmantest");
    expect(html).toContain("therapist@example.org için yetkiyi kaldır");
    expect(html).toContain("invite@example.org için daveti iptal et");
    expect(html).not.toContain("/yonetim/davet#");
  });

  it("erişim reddedilirse form göstermez", () => {
    vi.mocked(useApi).mockReturnValue({
      loading: false,
      error: "Yetkiniz yok.",
      reload: vi.fn(),
      data: undefined,
    });
    const html = renderToStaticMarkup(<AdminAccess />);
    expect(html).toContain("Yetkiniz yok.");
    expect(html).not.toContain("<form");
  });
});

function page(path: string) {
  return renderToStaticMarkup(
    <StrictMode>
      <MemoryRouter initialEntries={[path]}>
        <AdminInvitation />
      </MemoryRouter>
    </StrictMode>,
  );
}

describe("Yönetici daveti kabulü", () => {
  it("yalnızca bağlantının # bölümünü kullanır ve anahtarı HTML'e yazmaz", () => {
    const html = page("/yonetim/davet#secret-invite-token");
    expect(html).not.toContain("secret-invite-token");
    expect(html).toContain('type="email"');
    expect(html).toContain('type="password"');
    expect(html).toContain('minLength="14"');
    expect(html).toContain('maxLength="128"');
    expect(html).toContain("iki adımlı doğrulamayı");
    expect(html).not.toContain('name="rol"');
  });
  it.each(["/yonetim/davet", "/yonetim/davet?token=secret-invite-token"])(
    "bağlantı eksikse kayıt sunmaz (%s)",
    (path) => {
      const html = page(path);
      expect(html).toContain("Davet bağlantısı eksik");
      expect(html).not.toContain("<form");
    },
  );
});

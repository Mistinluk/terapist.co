/**
 * FormData → API dönüşümü ve cihazdan bağımsız Türkçe gösterim testleri.
 * Kapalı günün saat alanları dolu kalsa bile programa eklenmemesi gerekir.
 * Gerçek DOM veya API kullanılmaz; form ve biçimlendirme kuralları yalıtılır.
 */
import { describe, expect, it } from "vitest";
import { readProfile } from "./components/ProfileForm";
import { slugifyTurkishName } from "./components/UsernameField";
import { para, tarih } from "./lib/api";
import { profileDiplomas } from "./lib/education";

describe("Türkçe profil ve tarih dönüşümleri", () => {
  it("kapalı günleri dışarıda bırakır, virgüllü alanları normalize eder", () => {
    const data = new FormData();
    data.set("ad", "  Örnek Uzman  ");
    data.set("ekoller", "BDT, EMDR, ");
    data.set("ucret", "1800");
    data.set("gun_0", "on");
    data.set("bas_0", "9");
    data.set("bit_0", "17");
    data.set("bas_1", "9");
    data.set("bit_1", "17");
    data.append("formatlar", "Çevrim içi");
    expect(readProfile(data)).toMatchObject({
      ad: "Örnek Uzman",
      ekoller: ["BDT", "EMDR"],
      ucret: 1800,
      calisma_saatleri: [{ gun: 0, baslangic: 9, bitis: 17 }],
    });
  });
  it("cihaz saatinden bağımsız Türkiye saatini gösterir", () => {
    expect(tarih("2026-09-14T06:00:00Z")).toContain("09:00");
    expect(para(1800)).toContain("1.800");
  });
  it("kullanıcı adlarını Türkçe karakterlerden ve tirelerden arındırarak üretir", () => {
    expect(slugifyTurkishName("Arda Ekin Tuncay")).toBe("ardaekintuncay");
    expect(slugifyTurkishName("Uzm. Psk. Şeyma Çelik-Öztürk")).toBe(
      "uzmpskseymacelikozturk",
    );
  });
});

describe("Profilde eğitim kayıtları", () => {
  it("yüksek lisans ve doktorayı ayrı satırlarda, girilen sırayla saklar", () => {
    const form = new FormData();
    form.append("egitim_derece", "Yüksek Lisans");
    form.append("egitim_program", "Klinik Psikoloji");
    form.append("egitim_universite", "Ege Üniversitesi");
    form.append("egitim_derece", "Doktora (PhD)");
    form.append("egitim_program", "Psikoloji");
    form.append("egitim_universite", "Ankara Üniversitesi");
    form.append("egitim", " Şema Terapi, Temel Eğitim ");
    form.append("egitim", "  ");
    form.append("egitim", "EMDR");
    form.append("kurumlar", "Danışmanlık Merkezi, İzmir");

    const profile = readProfile(form);
    const phd = {
      derece: "Doktora (PhD)",
      program: "Psikoloji",
      universite: "Ankara Üniversitesi",
    };
    expect(profile).toMatchObject({
      egitim_derece: "Yüksek Lisans",
      egitim_program: "Klinik Psikoloji",
      egitim_universite: "Ege Üniversitesi",
      ek_diplomalar: [phd],
      egitim: ["Şema Terapi, Temel Eğitim", "EMDR"],
      kurumlar: ["Danışmanlık Merkezi, İzmir"],
    });
    expect(profileDiplomas(profile)).toEqual([
      {
        derece: "Yüksek Lisans",
        program: "Klinik Psikoloji",
        universite: "Ege Üniversitesi",
      },
      phd,
    ]);
  });

  it("boş bölümler sonraki diploma ile karışmaz, özel adlar korunur", () => {
    const form = new FormData();
    form.append("egitim_derece", "Lisansüstü");
    form.append("egitim_program", "");
    form.append("egitim_universite", "Üniversite, İzmir");
    form.append("egitim_derece", " PsyD ");
    form.append("egitim_program", "Psikoloji");
    form.append("egitim_universite", "");
    expect(profileDiplomas(readProfile(form))).toEqual([
      { derece: "Lisansüstü", program: "", universite: "Üniversite, İzmir" },
      { derece: "PsyD", program: "Psikoloji", universite: "" },
    ]);
  });

  it("eski tek alanlı kaydı okur, son diploma da silinince listeyi temizler", () => {
    const blank = readProfile(new FormData());
    expect(
      profileDiplomas({
        ...blank,
        ek_diplomalar: undefined,
        egitim_universite: "Ege Üniversitesi",
      }),
    ).toEqual([{ derece: "", program: "", universite: "Ege Üniversitesi" }]);
    expect(blank.ek_diplomalar).toEqual([]);
    expect(profileDiplomas(blank)).toEqual([]);
  });
});

import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { DEGREE_OPTIONS } from "../lib/education";
import { EducationEditor } from "./EducationEditor";
import { readProfile } from "./ProfileForm";

describe("Diploma seçenekleri", () => {
  it("başvuru boş başlar ve listedeki her derece için bir ekleme düğmesi vardır", () => {
    const html = renderToStaticMarkup(
      <EducationEditor onRowsChange={() => {}} />,
    );
    expect(html).not.toContain('name="egitim_derece"');
    expect(DEGREE_OPTIONS).toContain("Yüksek Lisans");
    expect(DEGREE_OPTIONS).toContain("Doktora (PhD)");
    for (const degree of DEGREE_OPTIONS) {
      expect(html).toContain(degree + "</button>");
    }
  });

  it("aynı seçenekleri düzenleme menüsünde sunar ve eski özel adı saklar", () => {
    const profile = readProfile(new FormData());
    profile.egitim_derece = "Yüksek Lisans";
    profile.ek_diplomalar = [
      { derece: "Uzmanlık derecesi", program: "", universite: "" },
    ];
    const html = renderToStaticMarkup(
      <EducationEditor profile={profile} onRowsChange={() => {}} />,
    );
    for (const degree of DEGREE_OPTIONS) {
      expect(html).toContain(degree + "</option>");
    }
    expect(html.match(/name="egitim_derece"/g)).toHaveLength(2);
    expect(html).toContain('value="Uzmanlık derecesi"');
  });
});

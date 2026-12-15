import type { Diploma, ProfilGirdi } from "./api";

// Yeni bir derece için bu listeye bir satır ekleyin. Ekleme düğmeleri
// ve düzenleme menüsü aynı listeyi kullanır. Yazılan ad profilde saklanır.
export const DEGREE_OPTIONS = [
  "Lisans",
  "Yüksek Lisans",
  "Doktora (PhD)",
  "Tıpta Uzmanlık",
  "Ön Lisans",
];

type Education = Pick<
  ProfilGirdi,
  | "egitim_derece"
  | "egitim_program"
  | "egitim_universite"
  | "ek_diplomalar"
  | "egitim"
  | "kurumlar"
>;

function hasContent({ derece, program, universite }: Diploma) {
  return Boolean(derece || program || universite);
}

// İlk diploma eski profil alanlarında tutulur. Form ve profil tek liste görür.
export function profileDiplomas(profile?: Education): Diploma[] {
  if (!profile) return [];
  return [
    {
      derece: profile.egitim_derece,
      program: profile.egitim_program,
      universite: profile.egitim_universite,
    },
    ...(profile.ek_diplomalar ?? []),
  ].filter(hasContent);
}

export function readEducation(form: FormData): Education {
  // getAll her kutuyu ayrı okur. Bir kutunun içindeki virgül metnin parçasıdır.
  const values = (name: string) =>
    form.getAll(name).map((value) => String(value).trim());
  const programs = values("egitim_program");
  const universities = values("egitim_universite");
  // Aynı sıradaki üç alan aynı diplomaya aittir. Boş alanları önce silmeyin.
  // [yüksek lisans, doktora] için first yüksek lisans, rest ise [doktora] olur.
  const [first, ...rest] = values("egitim_derece")
    .map((derece, index) => ({
      derece,
      program: programs[index] ?? "",
      universite: universities[index] ?? "",
    }))
    .filter(hasContent);
  return {
    egitim_derece: first?.derece ?? "",
    egitim_program: first?.program ?? "",
    egitim_universite: first?.universite ?? "",
    ek_diplomalar: rest,
    egitim: values("egitim").filter(Boolean),
    kurumlar: values("kurumlar").filter(Boolean),
  };
}

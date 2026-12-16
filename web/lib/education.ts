// BPS category names are long; the interface uses the short labels people say.
export const EDUCATION_LEVELS = [
  {
    key: "sd",
    label: "Tidak sekolah/SD",
    category: "Tidak/Belum Pernah Sekolah/Belum Tamat & Tamat SD",
  },
  { key: "smp", label: "SMP", category: "SMP" },
  { key: "sma", label: "SMA", category: "SMA umum" },
  { key: "smk", label: "SMK", category: "SMA Kejuruan" },
  { key: "diploma", label: "Diploma", category: "Diploma I/II/III" },
  { key: "universitas", label: "Universitas", category: "Universitas" },
] as const;

export type EducationKey = (typeof EDUCATION_LEVELS)[number]["key"];

export type UnemploymentRow = { year: number } & Partial<
  Record<EducationKey, number>
>;

export function educationLabel(category: string) {
  return (
    EDUCATION_LEVELS.find((level) => level.category === category)?.label ??
    category
  );
}

import type { Diploma } from "../lib/api";

export function DiplomaItems({ diplomas }: { diplomas: Diploma[] }) {
  return diplomas.map(({ derece, program, universite }, index) => {
    const details = [program, universite].filter(Boolean).join(" · ");
    return (
      <li key={index}>
        {derece && details && <span>{derece}</span>}
        <strong>{details || derece}</strong>
      </li>
    );
  });
}

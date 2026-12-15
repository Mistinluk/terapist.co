import { useRef, useState } from "react";
import { GraduationCap, Plus, Trash2 } from "lucide-react";
import type { Diploma, ProfilGirdi } from "../lib/api";
import { DEGREE_OPTIONS, profileDiplomas } from "../lib/education";

const MAX_ENTRIES = 15;
const OTHER = "other";

// Sabit anahtarlar sayesinde bir satır silindiğinde kalan girdiler değişmez.
function useRows<T>(initial: T[], onRowsChange: () => void) {
  const [rows, setRows] = useState(() =>
    initial.map((value, id) => ({ id, value, added: false })),
  );
  const nextId = useRef(initial.length);

  function add(value: T) {
    setRows([...rows, { id: nextId.current++, value, added: true }]);
    onRowsChange();
  }

  function remove(id: number) {
    setRows(rows.filter((row) => row.id !== id));
    onRowsChange();
  }

  return { rows, add, remove };
}

function DiplomaFields({
  diploma,
  added,
  onRowsChange,
}: {
  diploma: Diploma;
  added: boolean;
  onRowsChange: () => void;
}) {
  const preset = DEGREE_OPTIONS.includes(diploma.derece);
  const legacyWithoutDegree = !added && !diploma.derece;
  const [degree, setDegree] = useState(
    preset || legacyWithoutDegree ? diploma.derece : OTHER,
  );
  const [customName, setCustomName] = useState(preset ? "" : diploma.derece);
  const custom = degree === OTHER;
  return (
    <div className="diploma-fields">
      <label className="field">
        Akademik derece
        {/* Her satırda egitim_derece adını yalnızca bir alan taşır. */}
        <select
          name={custom ? undefined : "egitim_derece"}
          value={degree}
          onChange={(event) => {
            setDegree(event.target.value);
            onRowsChange();
          }}
        >
          {legacyWithoutDegree && <option value="">Derece seçin</option>}
          {DEGREE_OPTIONS.map((value) => (
            <option key={value}>{value}</option>
          ))}
          <option value={OTHER}>Diğer</option>
        </select>
      </label>
      {custom && (
        <label className="field">
          <span>
            Derecenin adı{" "}
            <span className="required-mark" aria-hidden="true">
              *
            </span>
          </span>
          <input
            name="egitim_derece"
            value={customName}
            onChange={(event) => setCustomName(event.target.value)}
            placeholder="Örn. PsyD"
            required
            pattern=".*\S.*"
            maxLength={100}
            autoFocus={added}
          />
        </label>
      )}
      <label className="field">
        Program / bölüm
        <input
          name="egitim_program"
          defaultValue={diploma.program}
          placeholder="Programın adı"
          maxLength={150}
          autoFocus={added && !custom}
        />
      </label>
      <label className="field">
        Üniversite
        <input
          name="egitim_universite"
          defaultValue={diploma.universite}
          placeholder="Üniversitenin adı"
          maxLength={150}
        />
      </label>
    </div>
  );
}

function EntryList({
  name,
  title,
  label,
  placeholder,
  initial,
  onRowsChange,
}: {
  name: "egitim" | "kurumlar";
  title: string;
  label: string;
  placeholder: string;
  initial: string[];
  onRowsChange: () => void;
}) {
  const { rows, add, remove } = useRows(initial, onRowsChange);
  return (
    <div className="education-list">
      <div className="education-heading">
        <strong>{title}</strong>
        {rows.length < MAX_ENTRIES ? (
          <button
            type="button"
            className="education-add"
            onClick={() => add("")}
          >
            <Plus size={15} aria-hidden="true" /> {label} ekle
          </button>
        ) : (
          <small>En fazla {MAX_ENTRIES} kayıt</small>
        )}
      </div>
      {rows.map(({ id, value, added }, index) => (
        <div key={id} className="education-entry">
          <input
            name={name}
            aria-label={label + " " + (index + 1)}
            defaultValue={value}
            maxLength={100}
            placeholder={placeholder}
            autoFocus={added}
          />
          <button
            type="button"
            className="education-remove"
            aria-label={label + " " + (index + 1) + " kaydını kaldır"}
            onClick={() => remove(id)}
          >
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
    </div>
  );
}

export function EducationEditor({
  profile,
  onRowsChange,
}: {
  profile?: ProfilGirdi;
  onRowsChange: () => void;
}) {
  const { rows, add, remove } = useRows(profileDiplomas(profile), onRowsChange);
  return (
    <div className="education-editor">
      <div className="education-list">
        <h3>
          <GraduationCap size={21} aria-hidden="true" /> Diplomalarınız
        </h3>
        <p>
          Her diploma için bir derece seçin. Profilinizde eklediğiniz sıra
          korunur.
        </p>
        {rows.map(({ id, value, added }, index) => (
          <fieldset key={id} className="diploma-row">
            <legend>{index + 1}. Diploma</legend>
            <button
              type="button"
              className="education-remove"
              aria-label={index + 1 + ". diplomayı kaldır"}
              onClick={() => remove(id)}
            >
              <Trash2 size={14} aria-hidden="true" /> Kaldır
            </button>
            <DiplomaFields
              diploma={value}
              added={added}
              onRowsChange={onRowsChange}
            />
          </fieldset>
        ))}
        {rows.length < MAX_ENTRIES ? (
          <div
            className="degree-options"
            role="group"
            aria-label="Diploma ekle"
          >
            {[...DEGREE_OPTIONS, ""].map((degree) => (
              <button
                key={degree}
                type="button"
                className="education-add"
                onClick={() =>
                  add({ derece: degree, program: "", universite: "" })
                }
              >
                <Plus size={15} aria-hidden="true" /> {degree || "Diğer"}
              </button>
            ))}
          </div>
        ) : (
          <small>En fazla {MAX_ENTRIES} diploma ekleyebilirsiniz.</small>
        )}
      </div>
      <EntryList
        name="egitim"
        title="Ek eğitim ve sertifikalar"
        label="Eğitim"
        placeholder="Eğitim veya sertifika adı"
        initial={profile?.egitim ?? []}
        onRowsChange={onRowsChange}
      />
      <EntryList
        name="kurumlar"
        title="Çalıştığınız kurumlar"
        label="Kurum"
        placeholder="Kurum adı"
        initial={profile?.kurumlar ?? []}
        onRowsChange={onRowsChange}
      />
    </div>
  );
}

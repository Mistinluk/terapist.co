# Adding a degree to therapist signup

## Make a new button in one edit

1. Open [`frontend/src/lib/education.ts`](../frontend/src/lib/education.ts#L5).
2. Find `DEGREE_OPTIONS`. To offer **PsyD** beside **Doktora (PhD)**, insert the highlighted line. The leading `+` marks the change. Type only `"PsyD",`.

   ```diff
     "Yüksek Lisans",
     "Doktora (PhD)",
   + "PsyD",
     "Tıpta Uzmanlık",
   ```

3. Save and run these commands from the repository root with the frontend dependencies installed.

   ```powershell
   Set-Location frontend
   pnpm exec vitest run src/components/EducationEditor.test.tsx src/forms.test.ts
   pnpm build
   Set-Location ..
   ```

4. In the running development app, open `/basvuru` and click **Tümünü tek sayfada aç**. Under **Diplomalarınız**, click **Yüksek Lisans**, then **PsyD**. Check that both rows appear and both dropdowns offer PsyD. Remove the first row and check that the second keeps its program and university. You can stop before submitting.

The current form already accepts PsyD through **Diğer**. The edit above gives it a dedicated button. Each label is saved as text, so adding a choice requires no database change. Renaming a label leaves earlier spellings editable under **Diğer**.

## How I added a second diploma, in code order

The example below follows a master's degree and a PhD. The screenshot uses local test input. A new application starts empty.

![Two editable diplomas, one certificate and one workplace in step 3](egitim-diplomalar.png)

### 1. Give the second diploma somewhere to go

In [`schemas.py`](../backend/app/schemas.py#L66) I defined a diploma and added a field to `ProfilGirdi`.

```python
class Diploma(Sema):
    derece: KisaMetin
    universite: str = Field(default="", max_length=150)
    program: str = Field(default="", max_length=150)

# Inside the existing ProfilGirdi class
ek_diplomalar: list[Diploma] = Field(default_factory=list, max_length=14)
```

The first diploma already had three columns. Keeping those gives us one original diploma and up to 14 more. In [`models.py`](../backend/app/models.py#L112) I added the following line to `Uzman`.

```python
ek_diplomalar: Mapped[list] = mapped_column(JSON, default=list)
```

The [Alembic migration](../backend/migrations/versions/f6c1b8d4a903_ek_diplomalar.py) adds that column to existing databases with `[]` as its default. Apply the migration once per environment before running the updated API. The project's `make baslat` runs `alembic upgrade head` automatically.

### 2. Match the API in TypeScript

In [`api.ts`](../frontend/src/lib/api.ts#L76) I used the same keys as Python.

```ts
export type Diploma = {
  derece: string;
  program: string;
  universite: string;
};

// Inside the existing ProfilGirdi type
ek_diplomalar?: Diploma[];
```

The `?` lets the form read a profile that predates the new field.

### 3. Turn a button click into a row

[`EducationEditor.tsx`](../frontend/src/components/EducationEditor.tsx#L206) uses `[...DEGREE_OPTIONS, ""]` for the buttons. The extra empty string opens **Diğer**. The [dropdown](../frontend/src/components/EducationEditor.tsx#L59) uses the same array.

```tsx
onClick={() =>
  add({ derece: degree, program: "", universite: "" })
}
```

Clicking **Doktora (PhD)** calls `add({ derece: "Doktora (PhD)", program: "", universite: "" })`. [`useRows`](../frontend/src/components/EducationEditor.tsx#L10) assigns a stable ID so deleting the master's row leaves the PhD inputs intact.

### 4. Read the two rows without splitting commas

In [`ProfileForm.tsx`](../frontend/src/components/ProfileForm.tsx#L164) I replaced the five education and workplace assignments with one call.

```diff
- egitim: list("egitim"),
- egitim_universite: text("egitim_universite"),
- egitim_program: text("egitim_program"),
- egitim_derece: text("egitim_derece"),
- kurumlar: list("kurumlar"),
+ ...readEducation(form),
```

[`readEducation()`](../frontend/src/lib/education.ts#L40) uses `form.getAll(name)`. Each row contributes one value per field. Keep the empty values until the three fields have been paired by index.

```ts
const [first, ...rest] = values("egitim_derece")
  .map((derece, index) => ({
    derece,
    program: programs[index] ?? "",
    universite: universities[index] ?? "",
  }))
  .filter(hasContent);
```

Here `first` is the master's object, and `rest` is an array containing the PhD object. Removing the master's row makes the PhD `first` on the next read.

### 5. Inspect the request and the saved result

[`Apply.tsx`](../frontend/src/pages/Apply.tsx#L120) already sends `profil` to `POST /api/oturum/basvuru`. The education portion of `profil` for the screenshot is

```json
{
  "egitim_derece": "Yüksek Lisans",
  "egitim_program": "Klinik Psikoloji",
  "egitim_universite": "Ege Üniversitesi",
  "ek_diplomalar": [
    {
      "derece": "Doktora (PhD)",
      "program": "Psikoloji",
      "universite": "Ankara Üniversitesi"
    }
  ],
  "egitim": ["Şema Terapi, Temel Eğitim"],
  "kurumlar": ["Danışmanlık Merkezi, İzmir"]
}
```

[`accounts.py`](../backend/app/accounts.py#L55) already passes `**profil.model_dump(mode="json")` to `Uzman`. This saves the new field for both signup paths. For edits, [`guncelleme_alanlari()`](../backend/app/schemas.py#L106) preserves extra diplomas if an older client omits the field. Sending `"ek_diplomalar": []` clears them. A therapist's own diploma changes [return the profile to review](../backend/app/api/profiles.py#L150).

### 6. Read the same two rows back

[`profileDiplomas()`](../frontend/src/lib/education.ts#L28) combines the original fields with `...(profile.ek_diplomalar ?? [])`. [`DiplomaItems.tsx`](../frontend/src/components/DiplomaItems.tsx) renders one list item per diploma in the signup preview and public profile. [`public_pages.py`](../backend/app/api/public_pages.py#L59) also groups each diploma in the HTML served before React loads.

To trace this locally, put a breakpoint on `const [first, ...rest]` and click the PhD button. Step over the assignment and inspect both variables. [The two-row test](../frontend/src/forms.test.ts#L43) builds the form above without creating an account. [The signup test](../backend/tests/test_integration.py#L41) checks what the API returns after approval.

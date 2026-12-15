/**
 * Minimal RFC 4180 CSV parser.
 *
 * `line.split(",")` is wrong for real exports: a single quoted field
 * containing a comma — "Acme, Inc." is everywhere in Apollo and Sales
 * Navigator output — shifts every column after it, so the row imports with an
 * email in the phone column and nobody notices.
 *
 * Handles quoted fields, escaped quotes (""), embedded newlines, and CRLF.
 */
export const parseCsv = (text: string): string[][] => {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;
  // A quote only opens a quoted field at the start of one. Treating any `"`
  // as an opener meant a stray inch mark — `5" pipe` — swallowed the entire
  // rest of the file into one field, losing every row after it silently.
  let atFieldStart = true;
  let sawRowContent = false;
  let i = 0;

  // A leading BOM otherwise ends up glued to the first header name.
  if (text.charCodeAt(0) === 0xfeff) i = 1;

  const endField = () => {
    row.push(field);
    field = "";
    atFieldStart = true;
  };
  const endRow = () => {
    endField();
    // Drop only the empty row a trailing newline produces — a row that was
    // genuinely present but blank (a lone `""`) is kept.
    if (row.length > 1 || row[0] !== "" || sawRowContent) rows.push(row);
    row = [];
    sawRowContent = false;
  };

  while (i < text.length) {
    const char = text[i];

    if (inQuotes) {
      if (char === '"') {
        if (text[i + 1] === '"') {
          field += '"'; // escaped quote
          i += 2;
          continue;
        }
        inQuotes = false;
        i += 1;
        continue;
      }
      field += char;
      i += 1;
      continue;
    }

    if (char === '"' && atFieldStart) {
      inQuotes = true;
      sawRowContent = true;
      atFieldStart = false;
      i += 1;
    } else if (char === ",") {
      endField();
      i += 1;
    } else if (char === "\r") {
      // CRLF or a lone CR both terminate the row.
      if (text[i + 1] === "\n") i += 1;
      endRow();
      i += 1;
    } else if (char === "\n") {
      endRow();
      i += 1;
    } else {
      // Includes a `"` mid-field, which is kept literally — matching what
      // Python's csv module and Papa Parse do with malformed input.
      field += char;
      atFieldStart = false;
      i += 1;
    }
  }

  if (inQuotes) {
    throw new Error(
      "The file has an unclosed quote, so the rows after it can't be read. " +
        "Check for a stray \" character."
    );
  }

  if (field !== "" || row.length) endRow();
  return rows;
};

/** Parse into objects keyed by header. */
export const parseCsvRows = (text: string): Record<string, string>[] => {
  const [header, ...rest] = parseCsv(text);
  if (!header) return [];
  const keys = header.map((h) => h.trim());
  return rest.map((values) =>
    Object.fromEntries(keys.map((key, i) => [key, (values[i] ?? "").trim()]))
  );
};

/**
 * Match a CSV column to a lead field.
 *
 * Exact matches win before substring matches, because `includes("name")`
 * matches "Company Name" and appends the company to the person's name.
 */
const EXACT: Record<string, string> = {
  name: "name",
  "full name": "name",
  "full_name": "name",
  "first name": "first",
  first_name: "first",
  firstname: "first",
  "last name": "last",
  last_name: "last",
  lastname: "last",
  surname: "last",
  email: "email",
  "email address": "email",
  email_address: "email",
  phone: "phone",
  "phone number": "phone",
  phone_number: "phone",
  mobile: "phone",
  telephone: "phone",
  company: "company",
  "company name": "company",
  company_name: "company",
  organization: "company",
  "company size": "company_size",
  company_size: "company_size",
  employees: "company_size",
  headcount: "company_size",
  id: "source_id",
  url: "source_id",
  "profile url": "source_id",
  profile_url: "source_id",
  linkedin: "source_id",
  website: "source_id",
};

export type LeadField =
  | "name"
  | "first"
  | "last"
  | "email"
  | "phone"
  | "company"
  | "company_size"
  | "source_id"
  | null;

export const matchLeadField = (header: string): LeadField => {
  const key = header.trim().toLowerCase();
  if (EXACT[key]) return EXACT[key] as LeadField;

  // Fall back to substrings, most specific first.
  if (key.includes("email")) return "email";
  if (key.includes("phone") || key.includes("mobile")) return "phone";
  // The panel's own Apollo and Sales Navigator templates end in "Apollo ID"
  // and "LinkedIn URL". Without these the stable external id never reached
  // source_id and dedup fell back to email alone — the re-import duplication
  // this work set out to fix.
  if (key.includes("linkedin") || key.includes("url") || key.includes("domain"))
    return "source_id";
  if (/(^|[^a-z])id([^a-z]|$)/.test(key)) return "source_id";
  if (key.includes("employee") || key.includes("headcount")) return "company_size";
  if (key.includes("company") && key.includes("size")) return "company_size";
  if (key.includes("first")) return "first";
  if (key.includes("last") || key.includes("surname")) return "last";
  // "company name" must not be read as the person's name.
  if (key.includes("company") || key.includes("organi")) return "company";
  if (key.includes("name")) return "name";
  return null;
};

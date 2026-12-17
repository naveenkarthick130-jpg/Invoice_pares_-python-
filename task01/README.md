# Task 01 – Parse invoice CSV (Python Developer Internship, Swynex)

**Deliverables:** parser (`invoice_parser.py`) + log (`output/malformed_rows.log`), validation evidence, this README.

## Quick start (3 steps)
1. Install Python 3.8 or newer (nothing else to install).
2. Open a terminal in this folder.
3. Run: `python invoice_parser.py`  (checks `input/practice-data.csv` by default)

You will see a short summary like this:
```
  Rows read     : 160
  [OK] Good rows: 160   -> saved to output/clean_invoices.csv
  Grand total   : 258819.00   (sum of quantity x unit_price)
  [OK] No problems found. Your file is clean.
```
If a file has problems, each bad row is listed with its line number and the reason, plus a tip on how to fix it.
To check another file: `python invoice_parser.py path/to/file.csv`

## How the code is organised (easy tour of `invoice_parser.py`)
| Part | Functions | Job |
|---|---|---|
| 1. Check one row | `check_text`, `check_date`, `check_quantity`, `check_decimal`, `check_row` | Convert each value to its type; raise a plain-English error if it is wrong |
| 2. Read the file | `read_invoices` | Check the header, loop over rows, collect good rows and problems (never crashes on a bad row) |
| 3. Save results | `save_clean_rows`, `save_log`, `save_error_log` | Write the clean CSV and the log |
| 4. Talk to the user | `explain_file_error`, `main` | Read options, print the friendly summary, return the result code |

## Workflow (original → output)
```
input/practice-data.csv  (original, untouched)
        │  python invoice_parser.py input/practice-data.csv
        ▼
output/clean_invoices.csv      typed, validated rows
output/malformed_rows.log      START/END summary + one WARNING per bad row (line no., reason, raw row)
```
Setup: Python 3.8+, standard library only. No credentials, no personal data, local files only.

```
python invoice_parser.py input/practice-data.csv      # main run
python run_validation.py                              # re-runs all validation cases -> validation_results.csv
```
Exit codes: `0` all rows valid · `1` some rows malformed (logged) · `2` file missing / empty / wrong header.

## Inputs
`practice-data.csv`: 160 records, 6 fields (fictional). `data-dictionary.csv` describes the fields.
Extra test inputs in `synthetic/` are **synthetic, hand-written practice files** created for validation only.

## Extra feature: totals
Each clean row gets a `line_total` column = `quantity x unit_price` (rounded to 2 decimals, tax not included).
The screen summary also shows the grand total of all good rows. The clean file therefore has 7 columns (the input has 6).

## Explicit types and rules (assumptions)
| Field | Type | Rule |
|---|---|---|
| invoice_id | str | required; kept as text; must be unique (dictionary: "preserve as text") |
| date | `date` | ISO `YYYY-MM-DD` (a date/time like `2026-02-11T10:30:00` is accepted; time part dropped) |
| customer_code | str | required, non-blank |
| quantity | int | whole number, > 0 |
| unit_price | `Decimal` | numeric, ≥ 0 (Decimal avoids float rounding errors in money) |
| tax_rate | `Decimal` | percent (data dictionary gives no unit; values like 15 imply percent), 0–100 |

Missing values are **never replaced**: the row is rejected and logged. Blank lines are ignored (not records).
The dictionary does not state ranges, so the > 0 / ≥ 0 / 0–100 limits are my documented assumptions.

## Results
- `practice-data.csv`: **160 total, 160 valid, 0 malformed** (the clean output has the same 160 rows plus one extra `line_total` column); grand total = 258819.00.
- `synthetic/malformed_mix.csv`: 11 rows → 2 valid, 9 malformed, each logged with line number and reason.

## Validation (see `validation_results.csv`, evidence in `evidence/`)
| ID | Case | Expected | Observed |
|---|---|---|---|
| V1 | Normal | exit 0, 160 valid | PASS |
| V2 | Empty (header only) | exit 0, 0 rows, no crash | PASS |
| V3 | Empty (0 bytes) | exit 2, "empty" error | PASS |
| V4 | Missing file | exit 2, "not found" error | PASS |
| V5 | Constraint violations (9 kinds) | exit 1, 9 logged | PASS |
| V6 | Wrong header | exit 2, header error | PASS |

## Limitations
- Whole-file duplicate check is held in memory (fine for thousands of rows, not for huge files).
- Assumes UTF-8 and comma delimiter; quoted fields with embedded commas are handled by the `csv` module.
- Only the first occurrence of a duplicate `invoice_id` is kept.
- Business-rule limits (ranges) are assumptions, not from the dictionary.

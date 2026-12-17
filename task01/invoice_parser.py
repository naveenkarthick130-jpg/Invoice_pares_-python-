

import csv
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation   # Decimal = exact numbers, good for money
from pathlib import Path

EXPECTED_COLUMNS = ["invoice_id", "date", "customer_code",
                    "quantity", "unit_price", "tax_rate"]

DEFAULT_INPUT = "input/practice-data.csv"
DEFAULT_OUTPUT = "output/clean_invoices.csv"
DEFAULT_LOG = "output/malformed_rows.log"



def check_text(value, field_name):
    value = value.strip()
    if value == "":
        raise ValueError(f"{field_name} is missing/empty")
    return value


def check_date(value):
    value = value.strip()
    if value == "":
        raise ValueError("date is missing/empty")
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        raise ValueError(f"date is not ISO format (YYYY-MM-DD): '{value}'")


def check_quantity(value):
    value = value.strip()
    if value == "":
        raise ValueError("quantity is missing/empty")
    try:
        number = int(value)
    except ValueError:
        raise ValueError(f"quantity is not a whole number: '{value}'")
    if number <= 0:
        raise ValueError(f"quantity must be > 0, got {number}")
    return number


def check_decimal(value, field_name, minimum, maximum=None):
    value = value.strip()
    if value == "":
        raise ValueError(f"{field_name} is missing/empty")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{field_name} is not numeric: '{value}'")
    if not number.is_finite():                       # rejects 'NaN' and 'Infinity'
        raise ValueError(f"{field_name} is not a finite number: '{value}'")
    if number < minimum:
        raise ValueError(f"{field_name} must be >= {minimum}, got {number}")
    if maximum is not None and number > maximum:
        raise ValueError(f"{field_name} must be between {minimum} and {maximum}, got {number}")
    return number


def check_row(raw_row):
    if len(raw_row) != len(EXPECTED_COLUMNS):
        raise ValueError(f"expected {len(EXPECTED_COLUMNS)} columns, found {len(raw_row)}")

    invoice_id, date, customer, quantity, unit_price, tax_rate = raw_row
    return [
        check_text(invoice_id, "invoice_id"),                  
        check_date(date),                                      
        check_quantity(quantity),                              
        check_decimal(unit_price, "unit_price", minimum=0),    
        check_decimal(tax_rate, "tax_rate", minimum=0, maximum=100),  
    ]



def read_invoices(input_path):
    """
    Read the CSV file.
    Returns: (good_rows, problems, total_rows)
      good_rows  = list of checked rows
      problems   = list of (line_number, reason, raw_row)
      total_rows = how many data rows were read
    Raises FileNotFoundError / ValueError if the file itself is unusable.
    """
    path = Path(input_path)
    if not path.is_file():
        raise FileNotFoundError(path)

    good_rows = []
    problems = []
    total_rows = 0
    seen_ids = {}                  

    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.reader(file)

        # Step A: check the header line.
        header = next(reader, None)
        if header is None:
            raise ValueError("empty input file")
        if [name.strip() for name in header] != EXPECTED_COLUMNS:
            raise ValueError("unexpected header")

        for line_number, raw_row in enumerate(reader, start=2):
            if not any(cell.strip() for cell in raw_row):
                continue                              # skip completely blank lines
            total_rows += 1

            try:
                row = check_row(raw_row)

                invoice_id = row[0]
                if invoice_id in seen_ids:            # same invoice twice?
                    raise ValueError(f"duplicate invoice_id '{invoice_id}' "
                                     f"(first seen on line {seen_ids[invoice_id]})")
                seen_ids[invoice_id] = line_number

                good_rows.append(row)
            except ValueError as error:               # row is bad: remember why, keep going
                problems.append((line_number, str(error), raw_row))

    return good_rows, problems, total_rows


def line_total(row):
    quantity, unit_price = row[3], row[4]
    return round(quantity * unit_price, 2)


def save_clean_rows(good_rows, output_path):
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(EXPECTED_COLUMNS + ["line_total"])
        for row in good_rows:
            writer.writerow(row + [line_total(row)])


def save_log(log_path, input_path, total, good, problems):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "w", encoding="utf-8") as file:
        file.write(f"{now} INFO START input={input_path}\n")
        for line_number, reason, raw_row in problems:
            file.write(f"{now} WARNING line {line_number} | {reason} | raw={raw_row}\n")
        file.write(f"{now} INFO END total={total} valid={good} malformed={len(problems)}\n")


def save_error_log(log_path, input_path, message):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "w", encoding="utf-8") as file:
        file.write(f"{now} INFO START input={input_path}\n")
        file.write(f"{now} ERROR {message}\n")




def explain_file_error(error, input_path):
    if isinstance(error, FileNotFoundError):
        return (f"input file not found: {input_path}",
                f"I could not find the file: {input_path}",
                "Check the file name and folder, e.g. input/practice-data.csv")
    if "empty" in str(error):
        return (f"input file is empty: {input_path}",
                f"The file is empty: {input_path}",
                "Open it and make sure it has a header line and data rows.")
    return (f"unexpected header (expected {EXPECTED_COLUMNS})",
            "The first line (header) is not what I expected.",
            "It must be exactly: " + ",".join(EXPECTED_COLUMNS))


def main():
    args = sys.argv[1:]
    input_path, output_path, log_path = DEFAULT_INPUT, DEFAULT_OUTPUT, DEFAULT_LOG
    i = 0
    while i < len(args):
        if args[i] == "--out":
            output_path = args[i + 1]; i += 2
        elif args[i] == "--log":
            log_path = args[i + 1]; i += 2
        else:
            input_path = args[i]; i += 1

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)

    print(f"\n  Invoice CSV checker\n  Checking: {input_path}\n")

    try:
        good_rows, problems, total = read_invoices(input_path)
    except (FileNotFoundError, ValueError) as error:
        log_message, problem, tip = explain_file_error(error, input_path)
        save_error_log(log_path, input_path, log_message)
        print(f"  [X] {problem}\n      Tip: {tip}\n")
        return 2

    save_clean_rows(good_rows, output_path)
    save_log(log_path, input_path, total, len(good_rows), problems)

    grand_total = sum(line_total(row) for row in good_rows)   # add up every line total
    print(f"  Rows read     : {total}")
    print(f"  [OK] Good rows: {len(good_rows)}   -> saved to {output_path}")
    print(f"  Grand total   : {grand_total}   (sum of quantity x unit_price)")

    if problems:
        print(f"  [!!] Problems : {len(problems)}   -> details in {log_path}")
        print("\n  Problem rows (line number: reason):")
        for line_number, reason, _ in problems:
            print(f"    - line {line_number}: {reason}")
        print("\n  Fix those lines in the original file and run again.\n")
        return 1

    print("  [OK] No problems found. Your file is clean.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

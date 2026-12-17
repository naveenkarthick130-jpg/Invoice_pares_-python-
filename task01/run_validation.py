import csv, subprocess, sys
from pathlib import Path

CASES = [
 ("V1","Normal case","input/practice-data.csv",0,"total=160 valid=160 malformed=0","Exit 0; 160 rows parsed; 0 malformed; log has only START/END"),
 ("V2","Empty input (header only)","synthetic/empty_header_only.csv",0,"total=0 valid=0 malformed=0","Exit 0; 0 rows; clean output has header only; no crash"),
 ("V3","Empty input (0-byte file)","synthetic/empty_zero_bytes.csv",2,"input file is empty","Exit 2; clear 'empty' error; nothing written"),
 ("V4","Missing input file","synthetic/does_not_exist.csv",2,"input file not found","Exit 2; clear 'not found' error"),
 ("V5","Constraint violations (bad type, missing value, wrong columns, duplicate, negative qty, tax>100, bad date)","synthetic/malformed_mix.csv",1,"total=11 valid=2 malformed=9","Exit 1; 9 malformed rows each logged with line number + reason; 2 valid rows kept"),
 ("V6","Wrong header","synthetic/bad_header.csv",2,"unexpected header","Exit 2; header mismatch reported"),
]
rows = []
for cid, ctype, inp, exp_code, exp_text, exp_sum in CASES:
    log = f"evidence/{cid}.log"; out = f"output/{cid}_clean.csv"
    p = subprocess.run([sys.executable,"invoice_parser.py",inp,"--out",out,"--log",log],capture_output=True,text=True)
    console = (p.stdout + p.stderr).strip()
    logtxt = Path(log).read_text()
    ok = p.returncode == exp_code and (exp_text in console or exp_text in logtxt)
    Path(f"evidence/{cid}_console.txt").write_text(f"$ python invoice_parser.py {inp}\n{console}\n[exit code {p.returncode}]\n")
    rows.append([cid,ctype,inp,exp_sum,f"Exit {p.returncode}; {' '.join(l.strip() for l in console.splitlines() if l.strip().startswith(('Rows read','[X]','[OK] Good','[!!]')))}",
                 f"evidence/{cid}_console.txt; {log}","PASS" if ok else "FAIL"])
with open("validation_results.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["case_id","case_type","input_file","expected_result","observed_result","evidence","status"]); w.writerows(rows)
for r in rows: print(r[0],r[-1],"|",r[4])

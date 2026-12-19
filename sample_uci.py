"""Optional reproduction from the ORIGINAL UCI zip. The included CSV needs no download."""
import csv, hashlib, io, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = """encounter_id patient_nbr age time_in_hospital medical_specialty num_lab_procedures
num_procedures num_medications number_inpatient number_diagnoses insulin change diabetesMed readmitted""".split()
ARCHIVE_SHA256 = "f82ac129da2ddd2299391ff6fbae3a6a58b3edcf59ac9d7bd480c00fe453112a"

def sample(archive, out):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("The source archive differs from the study version. Check SOURCE.md.")
    with zipfile.ZipFile(archive) as z, z.open('diabetic_data.csv') as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8'))
        rows = [[r[f] for f in FIELDS] for r in reader]
    assert len(rows) == 101766 and len(set(r[0] for r in rows)) == len(rows)
    # Stable pseudo-random ordering independent of the outcome and the source row order.
    rows.sort(key=lambda r: hashlib.sha256(('KDD42-'+r[0]).encode()).digest())
    ids = {}
    with out.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file,lineterminator='\n')
        writer.writerow(FIELDS)
        for i,r in enumerate(rows[:5000],1):
            writer.writerow([i,ids.setdefault(r[1],len(ids)+1),*r[2:]])
    print(f'{len(ids):,} patients in 5,000 encounters. Wrote {out}')

if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit("Usage: python sample_uci.py /path/to/uci.zip")
    sample(Path(sys.argv[1]), ROOT/'uci_5000.csv')

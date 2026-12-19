"""Rebuild Return30 from the public extract. Run from the project root."""
import csv
import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")
import hashlib
import json
import sqlite3
import threading
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

from mining import compare

ROOT = Path(__file__).resolve().parent
CSV = ROOT/'uci_5000.csv'
STORE = ROOT/'storage'
OUT = STORE/'study.json'
LOCK = threading.Lock()
FEATURES = ['time_in_hospital','num_lab_procedures','num_procedures','num_medications','number_inpatient']
BANDS = {'All stays':(1,14),'1–3 days':(1,3),'4–6 days':(4,6),'7–14 days':(7,14)}

def clean():
    with CSV.open(encoding='utf-8',newline='') as source:
        rows = list(csv.DictReader(source))
    visits = {r['encounter_id']:r for r in rows}
    missing = 0
    for r in visits.values():
        if r['medical_specialty'] in ('?', ''):
            r['medical_specialty'] = 'Unknown'
            missing += 1
    with (STORE/'visits.csv').open('w',encoding='utf-8',newline='') as target:
        writer = csv.DictWriter(target,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(visits.values())
    return list(visits.values()), dict(unknown=missing, duplicates=len(rows)-len(visits), fields=len(rows[0]))

def group_rates(rows):
    con = sqlite3.connect(STORE/'return30.db')
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.execute('CREATE TABLE IF NOT EXISTS visits (visit INTEGER PRIMARY KEY, patient INT, days INT, prior INT, early INT)')
            con.execute('DELETE FROM visits')
            con.executemany('INSERT INTO visits VALUES (?, ?, ?, ?, ?)', (
                (r['encounter_id'],r['patient_nbr'],r['time_in_hospital'],r['number_inpatient'],
                 int(r['readmitted']=='<30')) for r in rows))
            sql = """SELECT CASE WHEN prior=0 THEN '0' WHEN prior IN (1,2) THEN '1–2'
                     ELSE '3+' END AS band, count(*) AS n, sum(early) AS early
                     FROM visits WHERE days BETWEEN ? AND ? GROUP BY band ORDER BY band"""
            return {key:[dict(x) for x in con.execute(sql,limits)] for key,limits in BANDS.items()}
    finally:
        con.close()

def profiles(values, outcome):
    scaled = StandardScaler().fit_transform(values)
    # Apple Accelerate can leave stale floating-point flags during matrix products.
    # Validate the returned scores directly as well as checking the input.
    if not np.isfinite(scaled).all(): raise ValueError("Invalid feature matrix")
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        labels = KMeans(n_clusters=5, random_state=42, n_init=10).fit_predict(scaled)
    groups = []
    for i in range(5):
        mask = labels == i
        groups.append(dict(n=int(mask.sum()), prior=float(values[mask,-1].mean()),
                           early=int(outcome[mask].sum())))
    # Label groups by mean prior stays so the order is meaningful and stable.
    groups.sort(key=lambda g:g['prior'])
    assert sum(g["n"] for g in groups) == len(values) and sum(g["early"] for g in groups) == int(outcome.sum())
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        quality = silhouette_score(scaled, labels, sample_size=500, random_state=42)
    if not np.isfinite(quality): raise ValueError("Invalid silhouette")
    return dict(groups=groups, silhouette=float(quality), features=FEATURES)

def classify(values, y, ids):
    split = GroupShuffleSplit(n_splits=1, test_size=.25, random_state=42)
    train, test = next(split.split(values, y, groups=ids))
    overlaps = len(set(ids[train]) & set(ids[test]))
    assert overlaps == 0
    model = DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=42)
    model.fit(values[train], y[train])
    scores = model.predict_proba(values[test])[:,1]
    truth = y[test].astype(bool)
    choices = []
    for cutoff in (.35, .15):
        flag = scores >= cutoff
        choices.append(dict(cutoff=cutoff,tp=int((flag & truth).sum()),fp=int((flag & ~truth).sum()),
                            tn=int((~flag & ~truth).sum()),fn=int((~flag & truth).sum())))
    return dict(train=len(train), test=len(test), train_patients=len(set(ids[train])),
                test_patients=len(set(ids[test])), overlap=overlaps, positive=int(truth.sum()),
                auc=float(roc_auc_score(truth,scores)), choices=choices, features=FEATURES+['number_diagnoses'])

def run():
    with LOCK, threadpool_limits(limits=1):
        STORE.mkdir(exist_ok=True)
        rows, audit = clean()
        X = np.array([[int(r[k]) for k in FEATURES] for r in rows])
        y = np.array([int(r['readmitted']=='<30') for r in rows])
        ids = np.array([int(r['patient_nbr']) for r in rows])
        X6 = np.column_stack((X, [int(r['number_diagnoses']) for r in rows]))
        data = dict(source='https://doi.org/10.24432/C5230J',sha256=hashlib.sha256(CSV.read_bytes()).hexdigest(),
                    n=len(rows),patients=len(set(ids)),early=int(y.sum()),audit=audit,
                    slices=group_rates(rows),mining=compare(rows),km=profiles(X,y),tree=classify(X6,y,ids))
        temp = OUT.with_suffix('.tmp')
        temp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
        temp.replace(OUT)
        return data

if __name__=='__main__':
    print(json.dumps(run(),indent=2,ensure_ascii=False))

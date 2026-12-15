"""Print compact, read-only source records for a selected official case."""
from __future__ import annotations
import argparse, json, sqlite3
from pathlib import Path

def rows(path, sql, params=()):
    con=sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True)
    con.row_factory=sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",default="dataset")
    p.add_argument("--case-id",default="case_01")
    a=p.parse_args()
    root=Path(a.dataset)
    scopes=rows(root/"case_scopes.sqlite","SELECT * FROM case_scopes WHERE case_id=?",(a.case_id,))
    print("CASE_SCOPES",json.dumps(scopes,default=str))
    ids=[r["scope_id"] for r in scopes]
    if not ids: return
    marks=",".join("?" for _ in ids)
    deliveries=rows(root/"delivery_report.sqlite",f"SELECT * FROM delivery_report WHERE scope_id IN ({marks})",ids)
    print("DELIVERIES",json.dumps(deliveries,default=str))
    dids=[r["delivery_id"] for r in deliveries]
    aids=sorted({r["ad_id"] for r in deliveries})
    if dids:
        m=",".join("?" for _ in dids)
        print("OUTCOMES",json.dumps(rows(root/"outcome_reports.sqlite",f"SELECT * FROM outcome_reports WHERE delivery_id IN ({m})",dids),default=str))
        print("SECONDARY",json.dumps(rows(root/"secondary_reports.sqlite",f"SELECT * FROM secondary_reports WHERE delivery_id IN ({m})",dids),default=str))
        print("AB_TESTS",json.dumps(rows(root/"ab_tests.sqlite",f"SELECT * FROM ab_tests WHERE delivery_id IN ({m})",dids),default=str))
        print("VIDEO_SEGMENTS",json.dumps(rows(root/"video_segment_metrics.sqlite",f"SELECT * FROM video_segment_metrics WHERE delivery_id IN ({m})",dids),default=str))
    if aids:
        m=",".join("?" for _ in aids)
        print("ADS",json.dumps(rows(root/"ads.sqlite",f"SELECT * FROM ads WHERE ad_id IN ({m})",aids),default=str))
        print("AD_LIMITS",json.dumps(rows(root/"ad_limits.sqlite",f"SELECT * FROM ad_limits WHERE scope_id IN ({marks}) AND ad_id IN ({m})",ids+aids),default=str))
    print("ALL_OUTCOME_EVENTS",json.dumps(rows(root/"outcome_reports.sqlite","SELECT event,stage,measurement_definition,COUNT(*) AS n FROM outcome_reports GROUP BY event,stage,measurement_definition")))
    print("ALL_SECONDARY_METRICS",json.dumps(rows(root/"secondary_reports.sqlite","SELECT metric,window_days,COUNT(*) AS n FROM secondary_reports GROUP BY metric,window_days")))
if __name__=="__main__": main()

"""Bounded offline ZCM maintenance runtime; no network or self-modification."""
import argparse, sqlite3, time, json, math
from pathlib import Path
from guarded_units import delivery, period

def cycle(db):
    with sqlite3.connect(db, timeout=5) as con:
        con.execute('CREATE TABLE IF NOT EXISTS cycles(id INTEGER PRIMARY KEY, ts REAL, evidence TEXT)')
        con.execute('BEGIN IMMEDIATE')
        checks = {'burette': math.isclose(delivery((1200,"uL"),(.0248,"L"),(50,"mL"))["value"],23.6), 'pendulum': math.isclose(period((100,"cm"),(981,"cm/s^2"),(5,"deg"))["value"],2.0060666807,rel_tol=1e-8)}
        for name, fn, args in [('capacity_rejection',delivery,((0,'mL'),(51,'mL'),(50,'mL'))),('amplitude_rejection',period,((1,'m'),(9.81,'m/s^2'),(11,'deg'))),('ambiguous_unit',delivery,((0,'ml'),(1,'mL'),(50,'mL')))]:
            try: fn(*args)
            except ValueError: checks[name]=True
            else: checks[name]=False
        evidence={'checks':checks,'passed':all(checks.values()),'kind':'software regression, not experimental evidence'}
        con.execute('INSERT INTO cycles(ts,evidence) VALUES (?,?)',(time.time(),json.dumps(evidence)))
    return evidence

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default='zcm-state.sqlite'); p.add_argument('--interval',type=int,default=3600); p.add_argument('--once',action='store_true'); a=p.parse_args()
    if a.interval<60: p.error('interval must be at least 60 seconds')
    while True:
        result=cycle(a.db); print(json.dumps(result),flush=True)
        if not result['passed']: return 1
        if a.once: return 0
        time.sleep(a.interval)
if __name__=='__main__': raise SystemExit(main())

#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = Path(__file__).resolve().parents[1]
LEDGER = BASE / "ledger.csv"
TASKS = BASE / "tasks/manifest.json"


def wilson(successes: int, total: int, z: float = 1.96):
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    d = 1 + z*z/total
    center = (p + z*z/(2*total))/d
    half = z*math.sqrt(p*(1-p)/total + z*z/(4*total*total))/d
    return max(0.0, center-half), min(1.0, center+half)


def summary(rows):
    n=len(rows); s=sum(r['full_success']=='true' for r in rows)
    low,high=wilson(s,n)
    return {
        'trials':n, 'full_successes':s, 'full_success_rate':s/n if n else 0,
        'wilson_95_low':low, 'wilson_95_high':high,
        'statuses':dict(Counter(r['status'] for r in rows)),
        'partial_classes':dict(Counter(r['partial_class'] for r in rows)),
        'evaluator_passes':sum(r['evaluator_result']=='pass' for r in rows),
        'agent_test_results':dict(Counter(r['agent_test_result'] for r in rows)),
    }


def paired(rows):
    pairs={}
    for r in rows:
        pairs.setdefault((r['task_id'],r['repeat']),{})[r['arm']]=r['full_success']=='true'
    b=sum(p.get('task_scoped') is True and p.get('pi_default') is False for p in pairs.values())
    c=sum(p.get('task_scoped') is False and p.get('pi_default') is True for p in pairs.values())
    both=sum(p.get('task_scoped') is True and p.get('pi_default') is True for p in pairs.values())
    neither=sum(p.get('task_scoped') is False and p.get('pi_default') is False for p in pairs.values())
    n=len(pairs); diff=(b-c)/n if n else 0
    se=math.sqrt((b+c-(b-c)*(b-c)/n)/(n*n)) if n else 0
    return {'pairs':n,'both_success':both,'task_scoped_only':b,'pi_default_only':c,'neither':neither,
            'paired_difference':diff,'paired_difference_95_low':diff-1.96*se,'paired_difference_95_high':diff+1.96*se}


def main():
    rows=list(csv.DictReader(LEDGER.open(newline='',encoding='utf-8')))
    manifest=json.loads(TASKS.read_text())
    family={tid:meta['family'] for tid,meta in manifest.items()}
    analysis={'matched':paired(rows),'by_arm':{},'by_task':{},'by_family':{}}
    for arm in ('task_scoped','pi_default'):
        analysis['by_arm'][arm]=summary([r for r in rows if r['arm']==arm])
    for tid in sorted(set(r['task_id'] for r in rows)):
        analysis['by_task'][tid]={arm:summary([r for r in rows if r['task_id']==tid and r['arm']==arm]) for arm in ('task_scoped','pi_default')}
    for fam in sorted(set(family.values())):
        analysis['by_family'][fam]={arm:summary([r for r in rows if family[r['task_id']]==fam and r['arm']==arm]) for arm in ('task_scoped','pi_default')}
    (BASE/'analysis.json').write_text(json.dumps(analysis,indent=2)+'\n')
    fields=['scope','scope_id','arm','trials','full_successes','full_success_rate','wilson_95_low','wilson_95_high']
    with (BASE/'analysis.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for arm,s in analysis['by_arm'].items():
            w.writerow({'scope':'arm','scope_id':arm,'arm':arm,'trials':s['trials'],'full_successes':s['full_successes'],'full_success_rate':s['full_success_rate'],'wilson_95_low':s['wilson_95_low'],'wilson_95_high':s['wilson_95_high']})
        for tid,arms in analysis['by_task'].items():
            for arm,s in arms.items():
                w.writerow({'scope':'task','scope_id':tid,'arm':arm,'trials':s['trials'],'full_successes':s['full_successes'],'full_success_rate':s['full_success_rate'],'wilson_95_low':s['wilson_95_low'],'wilson_95_high':s['wilson_95_high']})
    print(json.dumps(analysis,indent=2))

if __name__=='__main__':
    main()

from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];H=Path(__file__).parent
paths={
 'a':'experiments/citation_ablation_20261128/results/summary.json',
 'b':'experiments/generation_factors_20261202/results/summary.json',
 'c':'experiments/generation_transfer_20261204/results/summary.json',
 'diagnostic':'experiments/final_validation_20261205/results/summary.json',
 'audit':'experiments/final_validation_20261205/results/evidence_audit.json',
 'spec':'experiments/final_validation_20261205/results/method_specification.json',
 'cohorts':'output/2026-11-10/질문확대분석/analysis.json',
 'car':'experiments/car_study/results/summary.json',
 'taak':'experiments/taak_study/results/summary.json',
 'order':'experiments/recomp_order_20261110/results/summary.json',
 'trend':'experiments/generation_transfer_20261204/results/test_trend.json'}
d={k:json.loads((R/v).read_text()) for k,v in paths.items()}
d['a']=d['a']['evaluation'];d['b']=d['b']['evaluation'];d['c']=d['c']['test']
assert len(d['a']['methods'])==11 and d['a']['methods']['top10']['n']==200
assert d['b']['methods']['f10']['correct']==73 and d['c']['methods']['recomp:short']['correct']==61
assert d['diagnostic']['complete'] and d['diagnostic']['methods']['final64']['correct']==66
d['provenance']={k:{'path':v,'sha256':hashlib.sha256((R/v).read_bytes()).hexdigest()} for k,v in paths.items()}
(H/'build/data.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
print('Verified A200, B100, C100 and diagnostic100. Sources saved.')

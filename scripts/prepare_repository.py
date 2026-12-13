"""Prepare an explicit, auditable import of the existing RAG research workspace.

Does not execute experiments, change raw results, commit, or access the network.
"""
from pathlib import Path
import collections
import gzip
import hashlib
import json
import os
import re

ROOT = Path(__file__).resolve().parents[1]
GROUPS = [
    ('car', '2026-09-20~22', 'CAR 독립 구현과 MultiHop-RAG 고정 Top-40 검색', ['car']),
    ('car-normalization', '2026-10-06', 'CAR 순위 정규화와 선택량 및 근거 보존 비교', ['car_study']),
    ('taak', '2026-10-06', 'TAA-k 구현과 공식 코드 대조', ['taak']),
    ('taak-range', '2026-10-06', 'TAA-k 절단 후보 범위 확대', ['taak_study']),
    ('recomp', '2026-10-06', 'RECOMP 공식 추출 모델을 공통 검색 후보에 적용', ['recomp']),
    ('recomp-dedup', '2026-10-07', '동일 기사 동일 문장 중복 제거 비교', ['recomp_study']),
    ('recomp-budget', '2026-10-07', 'RECOMP 문장 수와 토큰 예산 비교', ['recomp_count_study', 'recomp_playground']),
    ('adaptive-rag', '2026-10-07', 'Adaptive-RAG 경로 분류와 저자 저장 답변 재평가', ['adaptive_rag']),
    ('tradeoff', '2026-10-07', '고정 기준선과 품질 및 비용 공동 비교', ['tradeoff']),
    ('dps', '2026-10-15', 'DPS 공개 모델 조사와 재현 보류 기록', ['dps_study']),
    ('longllmlingua', '2026-10-15', 'CPU 소규모 압축 실험과 문서 예산 변경', ['longllmlingua_study']),
    ('longllmlingua-timing', '2026-10-22', 'LongLLMLingua 공통 질문 반복 시간 측정', ['longllmlingua_full_20261022']),
    ('answer-pilot', '2026-10-29', '로컬 LLM 답변 평가 예비 실행', ['answer_pilot_20261029']),
    ('answer-24', '2026-10-29', '공통 24질문 답변과 전처리 비용 평가', ['answer_eval_20261029']),
    ('duplicate-audit', '2026-10-29', 'RECOMP 중복 실제 사례 분석', ['recomp_duplicate_audit_20261029', 'meeting_brief_20261029']),
    ('answer-100', '2026-11-03', '공통 평가를 100질문으로 확대', ['answer_eval100_20261103']),
    ('answer-cases', '2026-11-08', '입력 근거와 실제 오답 사례 대조', ['answer_case_audit_20261108']),
    ('answer-200', '2026-11-10', '신규 100질문 추가와 코호트별 상승폭 분석', ['answer_eval200_20261110', 'result_interpretation_20261111']),
    ('recomp-order', '2026-11-10~11', '기사 묶음 및 원문 순서 변경 비교', ['recomp_order_20261110', 'recomp_order_case_20261111', 'meeting_brief_20261111']),
    ('recomp-aspects', '2026-11-18', '정보 항목 점수와 반복 선택 감점 실험', ['recomp_aspects_20261118']),
    ('recomp-long-hybrid', '2026-11-18', 'RECOMP 핵심 문장과 LongLLMLingua 보조 압축 결합', ['recomp_long_hybrid_20261118']),
    ('adaptive-prefix', '2026-11-24', '근거 판단을 이용한 Top-10에서 Top-40 확대', ['adaptive_prefix_20261124', 'adaptive_prefix_analysis_20261125']),
    ('answer-first', '2026-11-25', 'unknown 조건 확대와 답변 및 근거 번호 동시 출력', ['answer_first_20261125']),
    ('citation-ablation', '2026-11-28', '평가 A 200질문의 생성 지시 및 출력 형식 비교', ['citation_ablation_20261128']),
    ('generation-factors', '2026-12-02', '평가 B에서 조건 확인과 근거 요구 요인 분리', ['generation_factors_20261202']),
    ('generation-transfer', '2026-12-04', '평가 C에서 RECOMP와 LongLLMLingua로 생성 방식 적용', ['generation_transfer_20261204']),
    ('final-validation', '2026-12-05', '번호 및 출력 상한 진단과 통계 및 실패 사례 검증', ['final_validation_20261205']),
    ('presentation', '2026-12-10~13', '최종 발표 자료와 결과 집계', ['final_presentation_20261210', 'final_story_20261213']),
    ('report', '2026-12-14', '최종 보고서와 그래프 및 근거 파일 해시', ['final_report_20261214']),
]
SKIP_PARTS = {'.git', '.venv', 'node_modules', '__pycache__', '.cache', '.mplcache', 'models', 'model', 'renders', 'demo_preview', 'previews'}
SKIP_NAMES = {'launcher.json', 'timing_only_launcher.json', 'STOP', '.DS_Store', 'sleep_events.txt', 'meeting_transcript.txt'}
SKIP_PREFIX = ('experiments/recomp-source/', 'experiments/car/multihop-rag-source/', 'experiments/adaptive_rag/official/', 'experiments/longllmlingua_study/sources/LLMLingua-')
def exclusion(p):
    s=p.as_posix()
    if p.is_symlink(): return 'symlink'
    if any(x in SKIP_PARTS or x.startswith('render') or x.startswith('meeting_confirmation') for x in p.parts):return 'runtime, model, third-party checkout, or private material'
    if s.startswith(SKIP_PREFIX):return 'external source checkout; restore from upstream revision'
    if p.name in SKIP_NAMES or p.name.startswith(('~$', '.env')):return 'runtime state or private material'
    if p.suffix in {'.log','.pid','.pyc','.safetensors','.gguf','.arrow','.bin'} or (p.name.endswith('.lock') and not 'requirements' in p.name):return 'runtime state or downloaded binary'
    if s.endswith('sentence_embeddings.npy'):return 'regenerable sentence embedding cache'
    if p.suffix=='.gz' and 'adaptive_rag/sources/' in s:return 'upstream source archive'
    if p.suffix in {'.pdf','.zip'} and ('sources' in p.parts or 'dps_study' in p.parts):return 'third-party document archive'
    if any(x in s for x in ['면담확인','보고메일','회신','서명']):return 'private correspondence or administrative document'
    return None

def main():
    included=[];excluded=[];groups=[];archives=[]
    for scope,date,title,folders in GROUPS:
        paths=[]
        for folder in folders:
            base=ROOT/'experiments'/folder
            for d,dirs,files in os.walk(base):
                for name in list(dirs):
                    rel=(Path(d)/name).relative_to(ROOT)
                    reason=exclusion(rel)
                    if reason:
                        excluded.append({'path':str(rel)+'/', 'reason':reason});dirs.remove(name)
                for name in sorted(files):
                    rel=(Path(d)/name).relative_to(ROOT);reason=exclusion(rel)
                    if reason:excluded.append({'path':str(rel),'reason':reason});continue
                    paths.append(rel)
        groups.append({'scope':scope,'experiment_period':date,'subject':title,'paths':paths})
    report_paths=[]
    for base in [ROOT/'scripts',ROOT/'output']:
        for d,dirs,files in os.walk(base):
            if base.name=='output':
                dirs[:]=[x for x in dirs if x not in ('pdf','episodes','검증','전달용','PPT_모듈')]
            dirs[:]=[x for x in dirs if x not in SKIP_PARTS]
            for n in files:
                p=(Path(d)/n).relative_to(ROOT)
                if exclusion(p) or p.name=='prepare_repository.py':continue
                if base.name=='output' and len(p.parts)==2 and p.suffix=='.zip':continue
                if 'output/2026-12-14/' in str(p):groups[-1]['paths'].append(p)
                elif any('output/'+x+'/' in str(p) for x in ['2026-12-10','2026-12-13']):groups[-2]['paths'].append(p)
                else:report_paths.append(p)
    groups.append({'scope':'research-reports','experiment_period':'2026-10~12','subject':'중간 결과 보고서와 HTML 생성 도구','paths':report_paths})
    for g in groups:
        actual=[]
        for rel in sorted(set(g['paths'])):
            data=(ROOT/rel).read_bytes();sha=hashlib.sha256(data).hexdigest()
            # Keep exact raw bytes recoverable while avoiding large Git blobs.
            if len(data)>8*1024*1024:
                dst=Path('artifacts')/str(rel.parent)/(rel.name+'.gz');(ROOT/dst).parent.mkdir(parents=True,exist_ok=True)
                with (ROOT/dst).open('wb') as f:
                    with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:z.write(data)
                if (ROOT/dst).stat().st_size>45*1024*1024:raise RuntimeError(f'Archive too large: {dst}')
                archives.append({'path':str(rel),'archive':str(dst),'sha256':sha,'bytes':len(data),'scope':g['scope']});actual.append(str(dst))
            else:actual.append(str(rel))
            included.append({'path':str(rel),'sha256':sha,'bytes':len(data),'scope':g['scope']})
        g['paths']=actual
    meta=ROOT/'docs/repository';meta.mkdir(parents=True,exist_ok=True)
    for n,data in [('import_plan',groups),('file_manifest',included),('excluded',excluded),('archives',archives)]:
        (meta/(n+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'groups':len(groups),'files':len(included),'archives':len(archives),'source_mb':round(sum(x['bytes'] for x in included)/1048576,1),'archive_mb':round(sum((ROOT/x['archive']).stat().st_size for x in archives)/1048576,1)},ensure_ascii=False))
if __name__=='__main__':main()

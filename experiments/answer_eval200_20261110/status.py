"""Read-only progress display. No changes to old reports."""
from pathlib import Path
import json

H = Path(__file__).resolve().parent
O = H / 'results'


def count(name):
    p = O / name
    return sum(bool(line.strip()) for line in p.open()) if p.exists() else 0


def render_progress():
    state = json.loads((O / 'pipeline_status.json').read_text()) if (O / 'pipeline_status.json').exists() else {}
    cfg = json.loads((H / 'protocol.json').read_text()) if (H / 'protocol.json').exists() else {}
    lines = [f"단계: {state.get('stage', '준비')} / {state.get('state', '미실행')}",
             f"LongLLMLingua 입력: {count('long_details.jsonl')}/100",
             f"나머지 전처리 기록: {count('preprocessing.jsonl')}",
             f"답변 생성: {count('answers.jsonl')}/{cfg.get('distinct_generation_requests', '입력 확정 후 결정')}",
             '신규 100질문 결과는 완료 후 기존 100질문과 합산합니다.']
    return '\n'.join(lines)


if __name__ == '__main__':
    print(render_progress())

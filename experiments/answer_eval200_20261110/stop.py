"""Request a clean stop after the current question/request finishes."""
from pathlib import Path
H = Path(__file__).resolve().parent
(H / 'STOP').write_text('User requested pause. Finish current item, then stop.\n')
(H.parent/'recomp_order_20261110/STOP').write_text('User requested pause.\n')
print('현재 질문/요청을 마친 뒤 중단합니다. 완료된 결과는 남습니다.')

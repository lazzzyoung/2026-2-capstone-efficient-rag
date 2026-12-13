import os,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
os.environ['HF_HUB_DISABLE_XET']='1'
from huggingface_hub import HfApi,snapshot_download
info=HfApi().model_info('openai-community/gpt2')
(ROOT/'sources/model_metadata.json').write_text(json.dumps(dict(model_id=info.id,revision=info.sha,files=[s.rfilename for s in info.siblings]),indent=2))
print('revision',info.sha,flush=True)
p=snapshot_download(info.id,revision=info.sha,local_dir=ROOT/'model',allow_patterns=['config.json','generation_config.json','tokenizer.json','tokenizer_config.json','vocab.json','merges.txt','model.safetensors'])
print(p,flush=True)

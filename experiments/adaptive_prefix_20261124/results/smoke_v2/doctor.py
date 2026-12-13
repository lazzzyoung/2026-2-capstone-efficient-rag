"""Synthetic semantic smoke tests; excluded from development/test results."""
from study import *
def main():
 enc=tokenizer();c=cfg();assert api('/api/version')==c['expected_ollama_version']
 assert next(m for m in api('/api/tags')['models'] if m['name']==c['model'])['digest']==c['model_tag_digest']
 q={'query':'Did Aria launch its tablet before Boreal launched its tablet?'}
 req=['Find when Aria launched its tablet.','Find when Boreal launched its tablet.']
 cases=[('sufficient',[{'title':'Aria launch','text':'Aria launched its tablet on January 10, 2025.'},{'title':'Boreal launch','text':'Boreal launched its tablet on March 20, 2025.'}],True),
        ('missing',[{'title':'Aria launch','text':'Aria launched its tablet on January 10, 2025.'},{'title':'Boreal office','text':'Boreal opened a new office in Harbor City in 2024. No tablet launch date is provided here.'}],False)]
 results=[]
 for name,docs,expected in cases:
  p=gate_prompt(q,req,docs);out=call_cached('synthetic',name,enc,p,768,gate_schema(2,len(docs)))
  checked=validate_gate(out,2,docs);results.append(dict(case=name,expected_ready=expected,**checked))
 save(O/'synthetic_checks.json',results)
 assert all(r['parse_valid'] and r['ready']==r['expected_ready'] for r in results),results
 print(json.dumps(results,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

import unittest, copy, re
from study import *
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.data=previous.inputs();cls.q=next(iter(cls.data[0].values()))
 def test_factor_checks_only_difference(self):
  for a,b in [('f10','f00'),('f11','f01')]:
   aa,bb=build(self.q,a,self.data),build(self.q,b,self.data)
   self.assertEqual(aa['prompt'].replace(CHECKS+'\n',''),bb['prompt'])
   self.assertEqual(aa['schema'],bb['schema']);self.assertEqual(aa['limit'],bb['limit'])
 def test_common_numbered_input_and_limit(self):
  ss=[build(self.q,m,self.data) for m in FACTORS]
  self.assertEqual(len({s['prompt'].split('Document 1:',1)[1] for s in ss}),1)
  self.assertEqual({s['limit'] for s in ss},{640})
 def test_body_unchanged(self):
  docs=[self.data[1][x['chunk_id']] for x in self.q['top40'][:10]]
  raw,_=previous.context(docs,self.data[2],self.data[3]);numbered,_=previous.context(docs,self.data[2],self.data[3],True)
  self.assertEqual(raw,re.sub(r'\[D\d+S\d+\] ','',numbered))
 def test_no_gold_influence(self):
  q=copy.deepcopy(self.q);q['answer']='POISON';q['gold_fact_chunk_options']=[[999999]]
  for m in METHODS+['top5','top10','top20','top40']:
   self.assertEqual(signature(build(self.q,m,self.data)),signature(build(q,m,self.data)))
 def test_legacy_references(self):
  for m in ['task_json10','citation10','top10']:
   self.assertEqual(signature(build(self.q,m,self.data)),signature(previous.build(self.q,m,self.data,None)))
 def test_combination_exact_addition(self):
  a=build(self.q,'combined10',self.data);b=build(self.q,'citation10',self.data)
  self.assertEqual(a['prompt'].replace(CHECKS+'\n\n',''),b['prompt']);self.assertEqual(a['schema'],b['schema'])
 def test_split(self):
  prepare();p=read(H/'protocol.json');self.assertEqual(len(set(p['test_ids'])),100)
  self.assertEqual(len(set(p['excluded_ids'])),764);self.assertFalse(set(p['test_ids'])&set(p['excluded_ids']))
 def test_invalid_output_not_unknown(self):
  s=build(self.q,'f11',self.data);pred,valid,_=previous.parse({'server':{'response':'{"answer":','done_reason':'length'}},s)
  self.assertFalse(valid);self.assertNotEqual(pred,'unknown')
if __name__=='__main__':unittest.main()

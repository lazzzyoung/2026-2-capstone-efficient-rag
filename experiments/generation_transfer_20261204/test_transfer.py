from transfer import *
import unittest

class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=previous.inputs();cls.q=next(iter(cls.data[0].values()));qid=cls.q['query_id'];sids=cls.data[2][cls.q['top40'][0]['chunk_id']]['sentence_ids'][:3]
  common=dict(query_id=qid,preprocessing_seconds=.1,selector_seconds=.01,sleep_suspected=False,all_evidence=0,fact_recall=0.,evidence_kept=[])
  cls.prepared={'recomp':{qid:dict(**common,sids=sids)},'long':{qid:dict(**common,compression_only='Company A launched in May. Company B launched in June.',compression_sha256='fixture',coarse_documents=2)}}
 def test_top_reference_parity(self):
  for mode,oldmode in [('direct','top10'),('short','f10'),('evidence','citation10')]:
   self.assertEqual(sig(build(self.q,'top10:'+mode,self.data,self.prepared)),f.signature(f.build(self.q,oldmode,self.data)))
 def test_selector_input_kept(self):
  for src in ['recomp','long']:
   a=build(self.q,src+':direct',self.data,self.prepared);b=build(self.q,src+':short',self.data,self.prepared)
   raw=a['prompt'].split(previous.INSTRUCTIONS+'\n\n',1)[1].split('\n\nQuestion:',1)[0]
   numbered=b['prompt'].split(f.BASE+f.CHECKS+'\n'+f.ANSWER,1)[1].split('\n\nQuestion:',1)[0]
   self.assertEqual(raw,re.sub(r'\[D\d+S\d+\] ','',numbered));self.assertEqual(a['selection_detail'],b['selection_detail'])
 def test_compressed_roundtrip(self):
  for t in ['A. B.','Hello? ??? Yes!','Dr. Smith said 3.5.\n\nAt 10 a.m. the event began.','No punctuation here','']:
   n,ids=number_compressed(t);self.assertEqual(t,re.sub(r'\[D1S\d+\] ','',n));self.assertTrue(all(v in t for v in ids.values()))
 def test_noids_only_difference(self):
  a=build(self.q,'top10:short',self.data,self.prepared);b=build(self.q,'top10:short_noids',self.data,self.prepared)
  self.assertEqual(re.sub(r'\[D\d+S\d+\] ','',a['prompt']),b['prompt']);self.assertEqual(a['schema'],b['schema']);self.assertEqual(a['limit'],b['limit'])
 def test_limit_only_difference(self):
  a=build(self.q,'top10:short',self.data,self.prepared);b=build(self.q,'top10:short64',self.data,self.prepared)
  self.assertEqual(a['prompt'],b['prompt']);self.assertEqual(a['schema'],b['schema']);self.assertEqual((a['limit'],b['limit']),(640,64))
 def test_gold_independent(self):
  q=copy.deepcopy(self.q);q['answer']='POISON';q['gold_fact_chunk_options']=[[999999]]
  for src in ['top10','recomp','long']:
   for mode in MODES:self.assertEqual(sig(build(self.q,src+':'+mode,self.data,self.prepared)),sig(build(q,src+':'+mode,self.data,self.prepared)))
 def test_split(self):
  prepare();p=config();self.assertEqual(len(set(p['test_ids'])),100);self.assertEqual(len(p['dev_ids']),6)
  self.assertEqual(len(set(p['excluded_ids'])),864);self.assertFalse(set(p['test_ids'])&set(p['excluded_ids']))
if __name__=='__main__':unittest.main()

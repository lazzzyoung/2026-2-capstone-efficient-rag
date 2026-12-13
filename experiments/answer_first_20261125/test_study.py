import unittest,json
from study import unknown,visited_path,number_body,parse_citation
class RoutingInvariants(unittest.TestCase):
 def test_only_explicit_unknown_expands(self):
  self.assertTrue(unknown(' UNKNOWN. '));self.assertFalse(unknown('No'));self.assertFalse(unknown('unknown reason'))
  self.assertEqual(visited_path({10:'Apple',20:'Google',40:'Google'},[10,20,40]),[10])
  self.assertEqual(visited_path({10:'unknown',20:'Yes',40:'No'},[10,20,40]),[10,20])
  self.assertEqual(visited_path({10:'unknown',20:'unknown',40:'unknown'},[10,40]),[10,40])
 def test_numbering_preserves_all_original_characters(self):
  body=' Alpha won.  Beta lost!\n'
  ss=[{'start':1,'end':11,'text':'Alpha won.'},{'start':13,'end':23,'text':'Beta lost!'}]
  text,ids=number_body(body,ss,2);self.assertEqual(set(ids),{'D2S1','D2S2'});self.assertIn('  [D2S2]',text)
 def parse(self,j,reason='stop'):
  return parse_citation({'server':{'response':json.dumps(j),'done_reason':reason}},{'D1S1','D2S1'})
 def test_invalid_ids_and_missing_trigger_gap_policy(self):
  j={'answer':'Google','evidence':[{'condition':'contract','sentence_ids':['D1S1']},{'condition':'hardware','sentence_ids':['D2S1']}],'missing':[]}
  self.assertTrue(self.parse(j)['ready']);j['evidence'][1]['sentence_ids']=['D99S1'];self.assertFalse(self.parse(j)['ready'])
  j['evidence'][1]['sentence_ids']=['D2S1'];j['missing']=['publisher claim'];self.assertFalse(self.parse(j)['ready'])
 def test_truncated_structured_output_never_stops_early(self):
  r=self.parse({'answer':'Google'},'length');self.assertFalse(r['parse_valid']);self.assertFalse(r['ready'])
 def test_cached_trimmed_text_keeps_raw_whitespace(self):
  numbered,ids=number_body('Alpha won.  ',[{'start':0,'end':12,'text':'Alpha won.'}],1)
  self.assertEqual(ids['D1S1'],'Alpha won.  ');self.assertEqual(numbered,'[D1S1] Alpha won.  ')
if __name__=='__main__':unittest.main()

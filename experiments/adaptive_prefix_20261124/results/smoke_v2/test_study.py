import unittest,json
from study import validate_gate,parse_requirements
class SafetyInvariants(unittest.TestCase):
 def out(self,j,reason='stop'):return {'server':{'response':json.dumps(j),'done_reason':reason}}
 def test_unsupported_or_invented_quote_cannot_stop(self):
  d=[{'text':'Company A launched its tablet in March 2025.'}]
  j={'sufficient':True,'checks':[{'requirement_id':1,'supported':True,'citations':[{'document':1,'quote':'Company A launched its tablet in May 2025.'}]}]}
  self.assertFalse(validate_gate(self.out(j),1,d)['ready'])
  j['checks'][0]['citations'][0]['quote']=d[0]['text'];self.assertTrue(validate_gate(self.out(j),1,d)['ready'])
  j['checks'][0]['supported']=False;self.assertFalse(validate_gate(self.out(j),1,d)['ready'])
 def test_duplicate_or_missing_requirement_expands(self):
  j={'sufficient':True,'checks':[{'requirement_id':1,'supported':True,'citations':[]}]*2}
  self.assertFalse(validate_gate(self.out(j),2,[{'text':'example'}])['parse_valid'])
 def test_truncation_always_expands(self):
  j={'sufficient':True,'checks':[]};self.assertFalse(validate_gate(self.out(j,'length'),0,[])['ready'])
  req={'requirements':['Find the launch date of Company A.','Find the launch date of Company B.']}
  self.assertEqual(parse_requirements(self.out(req,'length'))[0],[])
 def test_quote_must_come_from_the_cited_document(self):
  quote='Company A launched its tablet in March 2025.'
  j={'sufficient':True,'checks':[{'requirement_id':1,'supported':True,'citations':[{'document':2,'quote':quote}]}]}
  self.assertFalse(validate_gate(self.out(j),1,[{'text':quote},{'text':'Other article.'}])['ready'])
if __name__=='__main__':unittest.main()

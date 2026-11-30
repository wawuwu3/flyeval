"""Data-quality guards: KV/version isolation, source scope and test conditions."""
import unittest
from bs4 import BeautifulSoup
from collect_motor_knowledge import grid
from build_motor_knowledge import match_motor, facts

class KnowledgeQuality(unittest.TestCase):
 def row(self,model='HK-2520 KV1360',kv='1360',brand='Scorpion'):
  return {'num':'1','brand':brand,'type':model,'KV':kv}
 def doc(self,title,tables=None,text=''):
  return {'id':'source','url':'https://example.org/spec','h1':[title],'title':title,'tables':tables or [],'text':text}
 def test_other_kv_is_not_exact(self):
  self.assertEqual(match_motor(self.row(),self.doc('Scorpion HK-2520-1580KV motor (3.5mm shaft)')),'different_kv')
 def test_matching_full_variant(self):
  self.assertEqual(match_motor(self.row(),self.doc('Scorpion HK-2520-1360KV motor (3.5mm shaft)')),'exact_variant')
 def test_new_generation_is_not_old_generation(self):
  r=self.row('MN2212 KV920','920','T-MOTOR')
  self.assertNotEqual(match_motor(r,self.doc('MN2212 V2.0 KV920')),'exact_variant')
 def test_no_kv_no_exact_claim(self):
  self.assertEqual(match_motor(self.row(),self.doc('Scorpion HK-2520')),'family_only')
 def test_multiple_kv_needs_section_scope(self):
  d=self.doc('Scorpion HK-2520',[[['Motor Kv','1360']],[['Motor Kv','1580']]])
  self.assertEqual(match_motor(self.row(),d),'multi_variant_requires_scope')
 def test_rowspan_keeps_voltage_and_prop_on_all_rows(self):
  b=BeautifulSoup('<table><tr><th>Voltage</th><th>Prop</th><th>Current</th></tr><tr><td rowspan="2">14.8 V</td><td rowspan="2">10x4.5</td><td>4 A</td></tr><tr><td>9 A</td></tr></table>','html.parser')
  self.assertEqual(grid(b.table)[2],['14.8 V','10x4.5','9 A'])
 def test_test_table_is_not_a_compatibility_limit(self):
  d=self.doc('Scorpion HK-2520-1360KV',[[['Propeller','Voltage','Current'],['10x4.5','14.8 V','9 A']]])
  e=facts(self.row(),d)
  self.assertTrue(any(x['kind']=='published_setup_or_test_table'for x in e))
  self.assertFalse(any(x['field']=='battery_voltage_limit'for x in e))
  self.assertFalse(any(x['field']in('propeller_limit','propeller_size_statement')for x in e))
 def test_recommended_cross_sell_not_extracted(self):
  d=self.doc('Scorpion HK-2520-1360KV',text='Motor specifications\nMax current 34 A\nRelated Products\nRecommended ESC 100 A\nOther motor')
  self.assertFalse(any(x['category']=='esc'for x in facts(self.row(),d)))
 def test_kde_bare_speed_suffix_requires_technical_kv(self):
  r=self.row('KDE1806XF KV2350','2350','KDEDirect')
  d=self.doc('KDE1806XF-2350',[[['Kv (Motor Velocity Constant)','2,350 RPM/V']]])
  self.assertEqual(match_motor(r,d),'exact_variant')
  d['tables']=[[['Kv (Motor Velocity Constant)','2,000 RPM/V']]]
  self.assertEqual(match_motor(r,d),'different_kv')
 def test_airflow_footnote_is_preserved_with_current(self):
  d=self.doc('Scorpion HK-2520-1360KV',[[['Maximum Continuous Current*','18 A (180 s)']]],'*: Requires airflow of 5 mph or greater.')
  f=next(x for x in facts(self.row(),d)if x['field']=='motor_current_limit')
  self.assertIn('airflow',f['quote'])
 def test_recommendation_is_not_a_size_limit(self):
  d=self.doc('Scorpion HK-2520-1360KV',[[['Recommended Propellers','APC 10x4.5']]])
  e=facts(self.row(),d)
  self.assertTrue(any(x['field']=='propeller_recommendation'for x in e))
  self.assertFalse(any(x['field']=='propeller_size_statement'for x in e))
if __name__=='__main__':unittest.main()

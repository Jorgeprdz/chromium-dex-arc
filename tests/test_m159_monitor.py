import runpy
from pathlib import Path
import unittest
from unittest.mock import patch

M = runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/monitoring/linux-m159.py'))


class Monitor(unittest.TestCase):
    def test_sizes(self):
        for w,h in [(80,24),(100,30),(120,40),(160,50),(218,64)]:
            for v in (0,1,2,3,4,6,7,8,9):
                rows=M['render'](dict(rid='50708476155',steps=['[ OK ] x']*24,
                     logs=['x'*500],stage='GN Generation'),w,h,v)
                self.assertEqual(len(rows),h)
                self.assertTrue(all(sum(len(t) for t,_ in line)<=w for line in rows))
                self.assertIn('Q Exit',rows[-1][0][0])
                if not v:
                    self.assertIn('GN Generation',str(rows))

    def test_failure_types(self):
        self.assertEqual(M['classify']('No space left on device','','failure'),'Espacio insuficiente')
        self.assertEqual(M['classify']('','Checkpoint','failure'),'Checkpoint o continuidad')
        self.assertEqual(M['classify']('','','cancelled'),'Cancelación')

    def test_other_branch(self):
        data=dict(id=1,head_sha=M['SHA'],head_branch='main')
        with self.assertRaises(ValueError):
            M['identify'](data,'1')

    def test_unrelated_dispatch(self):
        s=dict(transition='pending',rid='1',dispatch_start='1',dispatch_end='3')
        runs=[dict(id=2,head_sha=M['SHA'],actor={'login':'other'},created_at='2')]
        with patch.dict(M['next_run'].__globals__,api=lambda _:dict(workflow_runs=runs)):
            with self.assertRaises(ValueError):
                M['next_run'](s)

    def test_adb_status_is_visible_without_opening_a_menu(self):
        for width,height in [(80,24),(100,30),(120,40),(160,50)]:
            state={'auto_install':True,'install':'Esperando APK verificado'}
            for view in (0,4):
                frame=M['render'](state,width,height,view)
                self.assertIn('ADB Wi-Fi',str(frame))
                self.assertIn('Esperando APK',str(frame))

    def test_no_repeat_after_terminal_install_result(self):
        state={'install_final':True,'install':'INSTALL_RESULT_UNCONFIRMED'}
        M['install_phone'](state)
        self.assertEqual(state['install'],'INSTALL_RESULT_UNCONFIRMED')

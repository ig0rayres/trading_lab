import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from lab import signal,simulate,report
class LabTests(unittest.TestCase):
 def bars(self,n=14):
  return [{'timestamp':f'2026-10-19T09:{30+i*2:02d}:00-04:00','session':'2026-10-19','open':100.,'high':101.,'low':99.,'close':100.,'volume':100.} for i in range(n)]
 def test_no_future_leak(self):
  b=self.bars();b[5]['close']=102;b[5]['high']=103
  self.assertFalse(signal('orb',b,4));self.assertTrue(signal('orb',b,5))
 def test_next_bar_entry(self):
  b=self.bars();b[5]['close']=102;b[5]['high']=103;b[6]['open']=104;b[6]['high']=105;b[6]['low']=103;b[6]['close']=104
  t=simulate(b,'orb',0,0);self.assertEqual(len(t),1);self.assertEqual(t[0]['entry'],104)
 def test_no_trade_missing_data(self):self.assertEqual(report([])['status'],'INSUFFICIENT_DATA')
 def test_stop_priority(self):
  b=self.bars();b[5]['close']=102;b[5]['high']=103;b[6].update(open=102,high=110,low=90,close=102)
  t=simulate(b,'orb',0,0);self.assertAlmostEqual(t[0]['exit'],102*(1-.0075))


def _upstream_ready():
    import os
    root=Path(os.environ.get('UPSTREAM_DIR','/home/igor/cursor/trading-lab/vendor/day-trader-skill'))
    return (root/'trader-exit'/'exit.py').is_file()


def _bar(day,k,c,v=100.):
    return {'timestamp':f'{day}T{9+k//30:02d}:{(k%30)*2:02d}:00-04:00','session':day,
            'open':c,'high':c+0.5,'low':c-0.5,'close':c,'volume':v}


def _momentum_fixture(swing=True,tail=None):
    """Day 1 builds a ZigZag swing low (or a straight climb); day 2 breaks out with volume at bar 8."""
    path1=[100,99,98,97,96,95,96,97,98,99,100,101,102,101,100,99,100,101,102,103] if swing else [80.+i for i in range(20)]
    bars=[_bar('2026-10-19',k,c) for k,c in enumerate(path1)]
    base=103. if swing else 100.
    path2=[base]*8+[base+2]+(tail if tail is not None else [base+2.5]*7)
    bars+=[_bar('2026-10-20',k,c,300. if k==8 else 100.) for k,c in enumerate(path2)]
    return bars


@unittest.skipUnless(_upstream_ready(),'vendor trader-exit missing')
class N9913MomentumStructuralStopTests(unittest.TestCase):
    """N99.13 (F-035): momentum stop = ZigZag swing low (M=2 x ATR) minus K=1 x ATR, bars up to the signal."""

    def setUp(self):
        from original import load_original
        self.exit=load_original().exit

    def _expected_stop(self,bars,signal_idx,entry):
        from structural_levels import structure_levels_zigzag
        hl=[{'h':b['high'],'l':b['low'],'c':b['close']} for b in bars[:signal_idx+1]]
        atr,_=self.exit.atr_of(hl,self.exit.ATR_BARS)
        out=structure_levels_zigzag(hl,side='buy',entry=entry,threshold=2.0*atr,atr_k=1.0,atr=atr)
        self.assertIsNone(out.reason)
        return out.stop

    def test_stop_matches_zigzag_primitive_and_is_not_percent(self):
        import lab
        bars=_momentum_fixture()
        signal_idx=20+8
        entry=bars[signal_idx+1]['open']
        stop,reason=lab.momentum_structural_stop(bars[:signal_idx+1],entry,self.exit)
        self.assertIsNone(reason)
        self.assertAlmostEqual(stop,self._expected_stop(bars,signal_idx,entry))
        self.assertLess(stop,entry)
        self.assertNotAlmostEqual(stop,entry*(1-.0075),places=3)

    def test_trade_target_is_r_multiple_of_structural_risk(self):
        import lab
        probe=_momentum_fixture()
        entry=probe[29]['open']
        stop=self._expected_stop(probe,28,entry)
        target=entry+(entry-stop)*1.5
        bars=_momentum_fixture(tail=[105.5,105.5,target+1,target+1,target+1,target+1,target+1])
        trades=simulate(bars,'momentum',0,0,exit_mod=self.exit)
        self.assertEqual(len(trades),1)
        self.assertAlmostEqual(trades[0]['exit'],target)
        self.assertAlmostEqual(trades[0]['r'],((target-entry)/entry)/((entry-stop)/entry))

    def test_no_structure_refuses_without_percent_fallback(self):
        refused=[]
        trades=simulate(_momentum_fixture(swing=False),'momentum',0,0,exit_mod=self.exit,refusals=refused)
        self.assertEqual(trades,[])
        self.assertEqual([r['reason'] for r in refused],['NO_STRUCTURE'])

    def test_history_ends_at_signal_bar(self):
        seen=[]
        exit_mod=self.exit

        class Recorder:
            ATR_BARS=exit_mod.ATR_BARS

            @staticmethod
            def atr_of(hl,n):
                seen.append(hl[-1]['c'])
                return exit_mod.atr_of(hl,n)

        bars=_momentum_fixture()
        simulate(bars,'momentum',0,0,exit_mod=Recorder)
        self.assertEqual(seen,[bars[28]['close']])

    def test_orb_keeps_percent_stop(self):
        b=LabTests().bars();b[5]['close']=102;b[5]['high']=103;b[6].update(open=102,high=110,low=90,close=102)
        self.assertAlmostEqual(simulate(b,'orb',0,0)[0]['exit'],102*(1-.0075))


if __name__=='__main__':unittest.main()

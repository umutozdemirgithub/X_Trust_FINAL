import unittest
from pathlib import Path
import subprocess
import shutil

class NavigationContract(unittest.TestCase):
    def test_skip_search_stages_before_navigation(self):
        if not shutil.which("node"):
            self.skipTest("Node unavailable")
        source=(Path(__file__).resolve().parents[1]/"src/xtrust/ui/Studio.qml").read_text(encoding="utf-8")
        start=source.index("function skipSearch(){")
        end=source.index("function selectVisibleModels()",start)
        js=source[start:end]+"""
let lockedCvReady=true, featureEnabled={checked:false}, stageProtocolChoice={currentIndex:1};
let ready=false, calls=[];
function stageSelection(force){if(!force)throw Error('not locked CV');calls.push('stage');return ready;}
let win={openTraining:()=>calls.push('navigate')};
skipSearch();if(calls.join()!=='stage')throw Error('failed stage navigated');
ready=true;calls=[];skipSearch();if(calls.join()!=='stage,navigate'||stageProtocolChoice.currentIndex!==0)throw Error('handoff');
lockedCvReady=false;calls=[];skipSearch();if(calls.length)throw Error('audit bypass');
lockedCvReady=true;featureEnabled.checked=true;skipSearch();if(calls.length)throw Error('unsupported feature queue');
"""
        subprocess.run(["node","-e",js],check=True)
    def test_controls_unique(self):
        source=(Path(__file__).resolve().parents[1]/"src/xtrust/ui/Studio.qml").read_text(encoding="utf-8")
        for name in ("openSelectedHPO","openSelectedAutoML","skipHpoToTraining","trainManualReady"):
            self.assertEqual(source.count('objectName:"'+name+'"'),1)
        self.assertIn('enabled:win.developmentOpen&&modelPane.manualQueueReady',source)

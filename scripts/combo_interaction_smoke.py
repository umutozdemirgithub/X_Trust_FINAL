"""Exercise actual mouse opening and keyboard selection, not signal injection."""
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QPoint, QPointF, Qt, QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from xtrust.ui.quick import Bridge
app=QApplication(sys.argv); bridge=Bridge(); engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty('backend',bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/'src/xtrust/ui/Studio.qml'))
assert engine.rootObjects()
root=engine.rootObjects()[0]; root.setProperty('width',1440); root.setProperty('height',900)
root.show(); QTest.qWait(500)
def find_item(name):
    # Repeater delegates may have a visual parent but no QObject ancestry
    # beneath the window. Search the QQuickItem tree as well.
    direct=root.findChild(QObject,name)
    if direct is not None:
        return direct
    def visit(item):
        if item.objectName()==name:
            return item
        for child in item.childItems():
            result=visit(child)
            if result is not None:
                return result
        return None
    return visit(root.contentItem())

def require_item(name):
    item=find_item(name)
    assert item is not None, f'{name}: missing from QObject and visual trees'
    return item

def exercise(name):
    item=require_item(name)
    assert item.property('visible') and item.property('enabled'),name
    old=item.property('currentIndex'); assert item.property('count')>1,name
    p=item.mapToScene(QPointF(item.width()/2,item.height()/2))
    QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(p.x()),round(p.y())))
    QTest.qWait(350)
    assert item.property('interactionPopupVisible') and item.property('interactionPopupHeight')>0,name
    QTest.keyClick(root,Qt.Key.Key_Down if old<item.property('count')-1 else Qt.Key.Key_Up)
    QTest.keyClick(root,Qt.Key.Key_Return); QTest.qWait(350)
    assert item.property('currentIndex')!=old,name
    assert not item.property('interactionPopupVisible'),name
    print(f'PASS {name}: {old} -> {item.property("currentIndex")}',flush=True)
root.setProperty('modelPage',True); QTest.qWait(300)
exercise('modelTask'); exercise('modelAlgorithm')
root.setProperty('modelPage',False)
bridge.load(QUrl.fromLocalFile(str(base/'CNN_REGRESSION_DEMO.csv')))
for _ in range(100):
    QTest.qWait(100)
    if not bridge.busy and bridge.profile.get('rows',0)==600: break
assert bridge.profile.get('rows')==600
def click_nav(name):
    item=require_item('nav_'+name)
    assert item.property('visible'),name
    p=item.mapToScene(QPointF(item.width()/2,item.height()/2))
    QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(p.x()),round(p.y())))
    QTest.qWait(400)
click_nav('data')
item=require_item('hubTab3')
assert item.property('visible')
p=item.mapToScene(QPointF(item.width()/2,item.height()/2))
QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(p.x()),round(p.y())))
QTest.qWait(400)
assert root.property('rolesPage') and not root.property('prepPage')
assert not require_item('prepMode').property('visible')
exercise('prepTarget')
selected=require_item('prepTarget').property('currentIndex')
assert require_item('prepTimestamp').property('visible')
click_nav('prep')
assert root.property('prepPage') and not root.property('rolesPage')
assert not require_item('prepTarget').property('visible')
assert require_item('prepTarget').property('currentIndex')==selected
assert not require_item('prepTimestamp').property('visible')
exercise('prepMode')
# Transformation method belongs to the separate Pipeline tab.
pane=require_item('preprocessingPane')
assert pane.property('tab')==0,'Expected Split tab before clicking Pipeline'
button=require_item('prepTab1')
assert button.property('visible') and button.property('enabled'),'Pipeline tab not interactive'
p=button.mapToScene(QPointF(button.width()/2,button.height()/2))
QTest.mouseClick(root,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(p.x()),round(p.y())))
for _ in range(20):
    QTest.qWait(100)
    if pane.property('tab')==1 and require_item('prepMethod').property('visible'):
        break
assert pane.property('tab')==1,'Pipeline tab did not activate after mouse click'
assert require_item('prepMethod').property('visible'),'Transformation menu not visible on Pipeline tab'
print('PASS prepTab1: real mouse click activated Pipeline',flush=True)
exercise('prepMethod')
# Actual sidebar navigation separates model configuration, training and CNN.
click_nav('models')
assert require_item('modelAlgorithm').property('visible')
assert require_item('singleMetricPanel').property('visible')
assert not require_item('modelValidation').property('visible')
assert not require_item('runModel').property('visible')
click_nav('training')
assert require_item('trainingControls').property('visible')
assert require_item('modelValidation').property('visible')
assert not require_item('modelAlgorithm').property('visible')
click_nav('models')
alg=require_item('modelAlgorithm')
# The sequence catalog entry is last; no auto-navigation on choosing it.
alg.setProperty('currentIndex',alg.property('count')-1)
QTest.qWait(200)
assert require_item('cnnParameterPanel').property('visible')
assert not require_item('runCNN').property('visible')
click_nav('training')
assert root.property('cnnPage')
assert require_item('cnnTrainingPane').property('visible')
assert require_item('cnnEditRoles').property('visible')
assert require_item('runCNN').property('visible')
assert not require_item('cnnParameterPanel').property('visible')
assert require_item('cnnTrainingPane').property('target')==selected-1
print('MODEL SELECTION / TRAINING ROUTES PASS',flush=True)
print('COMBO INTERACTION SMOKE PASS')

root.close()
app.processEvents()
del root
del engine

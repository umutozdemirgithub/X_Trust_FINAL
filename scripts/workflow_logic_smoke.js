// Executes selected actual QML JavaScript functions in a fixture; not a Qt UI test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const qml = fs.readFileSync(require("node:path").join(__dirname,"../src/xtrust/ui/Studio.qml"),"utf8");
function fn(name) {
    const start = qml.indexOf("function "+name+"(");
    assert(start>=0,name);
    let pos=qml.indexOf("{",start),depth=1,i=pos+1;
    for(;depth&&i<qml.length;i++){if(qml[i]==="{")depth++;if(qml[i]==="}")depth--;}
    assert.equal(depth,0,name);
    return qml.slice(start,i);
}
const nav = new Function(fn("openModels")+fn("openTraining")+fn("openCNNConfiguration")+`
let cnnPage=false, sciencePage=true, rolesPage=true, prepPage=true, arenaPage=false, modelPage=false;
let modelPane={tab:0, sequenceSelected:false,filtered:[{protocol:"tabular"},{protocol:"sequence"}]};
let compareMode={checked:false},cnnArena={checked:false},cnnConfirm={checked:true};
let familyFilter={currentIndex:0},modelSearch={text:"RF"},algorithm={currentIndex:0};
openTraining(false);
if(!modelPage||modelPane.tab!==1||cnnPage||sciencePage||rolesPage||prepPage) throw Error("tabular training navigation");
modelPane.sequenceSelected=true;openTraining(false);
if(!cnnPage||modelPage||arenaPage||cnnConfirm.checked) throw Error("CNN training route");
openTraining(true);
if(!cnnPage||!arenaPage||!cnnArena.checked) throw Error("sequence Arena route");
openCNNConfiguration();
if(!modelPage||cnnPage||modelPane.tab!==0||arenaPage||compareMode.checked||algorithm.currentIndex!==1) throw Error("CNN config route");
modelPane.sequenceSelected=true;compareMode.checked=true;openTraining(false);
if(cnnPage||!modelPage||modelPane.tab!==1)throw Error("comparison training route");
return true;`);
assert(nav());
const metrics = new Function(fn("metricDisplayed")+fn("selectSingleMetric")+`
let taskKey="regression", allSingleMetrics=true,singleMetrics=[],singleMetricChoices=["MAE","RMSE","R²"];
if(!metricDisplayed("MAE","regression"))throw Error("default all");
selectSingleMetric("RMSE",false);
if(metricDisplayed("RMSE","regression")||!metricDisplayed("MAE","regression"))throw Error("unchecked metric");
selectSingleMetric("RMSE",true);
if(!metricDisplayed("RMSE","regression"))throw Error("rechecked metric");
if(!metricDisplayed("Accuracy","classification"))throw Error("historical different task");
return true;`);
assert(metrics());
const cnn = new Function(fn("paramValue")+fn("validParams")+`
let params={},task="regression";
let backend={cnnSpecs:()=>[{key:"epochs",kind:"integer",default:10,minimum:1,maximum:100},{key:"optimizer",kind:"choice",choices:["Adam"],default:"Adam"}]};
if(!validParams())throw Error("valid defaults");
params={epochs:0};if(validParams())throw Error("range");
params={epochs:2.5};if(validParams())throw Error("integer");
params={optimizer:"invalid"};if(validParams())throw Error("choice");
params={epochs:20,optimizer:"Adam"};if(!validParams())throw Error("valid explicit");
return true;`);
assert(cnn());
console.log("HF05 workflow JS logic: navigation, display metrics, CNN parameter guards PASS");

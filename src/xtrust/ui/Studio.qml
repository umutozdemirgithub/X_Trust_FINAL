import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: win
    readonly property bool developmentOpen: { var refresh=backend.trainingBusy; var source=win.p.sha256; return backend.independentTestStatus()==="AVAILABLE" }
    visible: true
    width: 1440; height: 900; minimumWidth: 760; minimumHeight: 650
    title: "X-Trust | Research Studio — "+backend.releaseCandidate
    property bool workflowReady: false
    property bool localeSwitching: false
    function toggleLocale() {
        if(localeSwitching)return
        // Localized ComboBox models are rebuilt by Qt; preserve semantic
        // selections and avoid publishing transient empty roles.
        var controls=[targetBox,groupBox,timestampBox,idBox,modeBox,trainBox,valBox,imputationMode,
                      methodFamilyBox,featureBox,methodBox,predictorBox,predictor2,kBox,temporalCycle,unknownBox,taskBox,
                      cvMode,cvK,cvGap,cvTime,partitionBox,studioSource,studioOutput,studioFilter,
                      taskModel,familyFilter,algorithm,validationMode,foldCount,gapCount,imbalanceMethod,imbalanceK,multiTask,multiAlgorithm,stageProtocolChoice,searchTask,searchModel,searchStrategy,searchObjective,searchBudget,searchPatience]
        var indices=controls.map(function(c){return c.currentIndex})
        var params=modelPane.values,cnnParams=cnnPane.params,oldModel=modelPane.modelKey,oldTask=modelPane.taskKey
        localeSwitching=true
        turkish=!turkish
        Qt.callLater(function(){
            for(var i=0;i<controls.length;i++)if(indices[i]>=0&&indices[i]<controls[i].count)controls[i].currentIndex=indices[i]
            if(modelPane.modelKey===oldModel&&modelPane.taskKey===oldTask)modelPane.values=params
            if(modelPane.taskKey===oldTask)cnnPane.params=cnnParams
            localeSwitching=false
            prepPane.publishRoles()
            syncWorkflow("science",sciencePane.configSignature)
            syncWorkflow("analysis_preview",sciencePane.configSignature)
            syncWorkflow("prep",prepPane.configSignature)
            syncWorkflow("validation",prepPane.validationSignature)
            syncWorkflow("model",modelPane.runSignature)
            syncWorkflow("comparison",modelPane.comparisonSignature)
            syncWorkflow("cnn",cnnPane.signature)
            syncWorkflow("multi",modelPane.multiSignature)
            syncWorkflow("search",modelPane.searchSignature)
        })
    }
    function syncWorkflow(channel, signature) {
        if(workflowReady&&!localeSwitching)backend.updateWorkflow(channel,signature)
    }
    Component.onCompleted: {
        workflowReady=true
        prepPane.publishRoles()
        syncWorkflow("science",sciencePane.configSignature)
        syncWorkflow("analysis_preview",sciencePane.configSignature)
        syncWorkflow("prep",prepPane.configSignature)
        syncWorkflow("validation",prepPane.validationSignature)
        syncWorkflow("model",modelPane.runSignature)
        syncWorkflow("comparison",modelPane.comparisonSignature)
        syncWorkflow("cnn",cnnPane.signature)
        syncWorkflow("multi",modelPane.multiSignature)
        syncWorkflow("search",modelPane.searchSignature)
    }
    property var workflow: backend.workflowStatus
    property var workflowRunIds: backend.workflowRunIds
    function workflowLabel(key) {
        var status=workflow[key]||"NOT_RUN"
        return ({NOT_RUN:t("Not run","Çalıştırılmadı"),RUNNING:t("Running","Çalışıyor"),CURRENT:t("Current","Güncel"),STALE:t("Stale — rerun required","Eski — yeniden çalıştırın"),FAILED:t("Failed","Başarısız"),CANCELLED:t("Cancelled","İptal edildi")})[status]||status
    }
    property bool dark: true
    property bool turkish: false
    property bool compact: false
    property color bg: dark ? "#080e23" : "#eef0fa"
    property color panel: dark ? "#121d38" : "#ffffff"
    property color ink: dark ? "#edf3ff" : "#17233c"
    property color muted: dark ? "#a1b2cd" : "#536781"
    property color accent: dark ? "#36e6dc" : "#087e83"
    property var hues: dark ? ["#20fff1","#bb94ff","#ffca70","#ff89ed"] : ["#087e83","#6944b7","#a65c12","#a337a7"]
    property int numericCount: (p.types || []).filter(function(v){return v === "numeric"}).length
    property color edge: dark ? "#293850" : "#d5deeb"
    property var p: backend.profile
    property var cols: p.columns || []
    property var rows: p.preview || []
    property string query: ""
    property int page: 0
    property int pageSize: 25
    property int qualityFilter: 0
    property bool effects: true
    property color neon: dark ? "#38fff0" : "#008b91"
    property var telemetry: backend.telemetry
    property int sortColumn: -1
    property bool ascending: true
    property int missingCount: (p.missing || []).reduce(function(a,b){return a+b},0)
    property real completeness: p.rows && cols.length ? 1-missingCount/(p.rows*cols.length) : 0
    property int filterColumn: -1
    property string filterTerm: ""
    property int secondary: -1
    property bool secondaryAscending: true
    property var hiddenColumns: []
    property int pinnedColumn: -1
    property int columnWidth: 140
    property int selectedRow: -1
    property int selectedColumn: -1
    property var visibleColumns: cols.map(function(v,i){return i}).filter(function(i){return hiddenColumns.indexOf(i)<0 && i!==pinnedColumn})
    onSecondaryChanged: page = 0
    onSecondaryAscendingChanged: page = 0
    onSelectionChanged: { selectedRow = -1; selectedColumn = -1 }
    property var selection: { var revision = p; return backend.explore(query, qualityFilter, sortColumn, ascending, filterColumn, filterTerm, page, pageSize, secondary, secondaryAscending) }
    property var shown: selection.rows || []
    onQueryChanged: page = 0
    onQualityFilterChanged: page = 0
    onSortColumnChanged: page = 0
    onAscendingChanged: page = 0
    onFilterColumnChanged: page = 0
    onFilterTermChanged: page = 0
    onPChanged: { page = 0; sortColumn = -1; filterColumn = -1; secondary = -1; hiddenColumns = []; pinnedColumn = -1 }
    function t(en, tr) { return turkish ? tr : en }
    color: bg
    background: Rectangle {
        color: win.bg

    }
    font.family: "Segoe UI"
    component ThemeCheck: CheckBox {
        id: themed
        palette.windowText: win.ink
        palette.text: win.ink
        palette.buttonText: win.ink
        palette.base: win.bg
        palette.highlight: win.accent
        contentItem: Text { text: themed.text; color: win.ink; font: themed.font; leftPadding: themed.indicator.width + themed.spacing; verticalAlignment: Text.AlignVCenter; opacity: themed.enabled ? 1 : 0.55 }
        indicator: Rectangle { implicitWidth: 22; implicitHeight: 22; x: themed.leftPadding; y: (themed.height-height)/2; radius: 4; color: themed.checked ? win.accent : win.bg; border.color: themed.activeFocus ? win.accent : win.edge
            Text { anchors.centerIn: parent; text: themed.checked ? "✓" : ""; color: win.dark ? "#080e23" : "#ffffff"; font.bold: true }
        }
    }
    function metricLabel(key) { return key === "fit_ms" ? t("Training Time (ms)","Eğitim süresi (ms)") : key === "predict_ms" ? t("Inference Time (ms)","Tahmin süresi (ms)") : key }
    component TrainingPlot: ColumnLayout {
        id: plot
        property var values: []
        property string heading: ""
        property string axisLabel: ""
        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: plot.heading; font.bold: true }
        Txt { Layout.fillWidth: true; color: win.muted; wrapMode: Text.Wrap; text: plot.axisLabel }
        Canvas {
            id: graph
            Layout.fillWidth: true; Layout.preferredHeight: 105
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                var c=getContext("2d"); c.clearRect(0,0,width,height)
                var a=plot.values||[]; if(!a.length)return
                var lo=Math.min.apply(null,a), hi=Math.max.apply(null,a)
                if(!isFinite(lo)||!isFinite(hi))return
                c.strokeStyle=win.edge; c.beginPath(); c.moveTo(8,8); c.lineTo(8,height-8); c.lineTo(width-8,height-8); c.stroke()
                c.strokeStyle=win.accent; c.lineWidth=2; c.beginPath()
                for(var j=0;j<a.length;j++) {
                    var x=8+(width-16)*j/Math.max(1,a.length-1)
                    var y=height-8-(height-16)*(hi===lo?0.5:(a[j]-lo)/(hi-lo))
                    if(j===0)c.moveTo(x,y);else c.lineTo(x,y)
                    if(a.length===1){c.lineTo(x+1,y)}
                } c.stroke()
            }
        }
        onValuesChanged: graph.requestPaint()
        Txt { Layout.fillWidth:true; color:win.muted; wrapMode:Text.Wrap; text:plot.values.length?win.t("Min / Max: ","Min / Maks: ")+Math.min.apply(null,plot.values).toPrecision(4)+" / "+Math.max.apply(null,plot.values).toPrecision(4):win.t("No recorded samples","Kayıtlı örnek yok") }
    }
    component TrainingMonitor: ColumnLayout {
        property var ev: backend.trainingEvent
        property var curves: backend.trainingCurves
        property var history: backend.trainingHistory
        Txt { Layout.fillWidth:true; wrapMode:Text.Wrap; text:win.t("Training telemetry · fold boundaries","Eğitim telemetrisi · fold sınırları");font.bold:true }
        ProgressBar { Layout.fillWidth:true; from:0;to:100;value:parent.ev.percent===undefined?0:parent.ev.percent }
        Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;text:parent.ev.elapsed_seconds===undefined?"—":parent.ev.elapsed_seconds.toFixed(2)+" s · CPU "+parent.ev.cpu_percent.toFixed(1)+"% · RAM "+(parent.ev.rss_bytes/1048576).toFixed(1)+" MiB" }
        TrainingPlot { Layout.fillWidth:true;heading:"CPU (%)";axisLabel:win.t("Sample index","Örnek sırası");values:parent.history.map(function(e){return e.cpu_percent}) }
        TrainingPlot { Layout.fillWidth:true;heading:"RAM (MiB)";axisLabel:win.t("Sample index","Örnek sırası");values:parent.history.map(function(e){return e.rss_bytes/1048576}) }
        Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;text:parent.curves.fold===undefined?"—":win.t("Latest completed fold: ","Son tamamlanan fold: ")+parent.curves.candidate+" / "+parent.curves.fold }
        TrainingPlot { Layout.fillWidth:true;heading:win.t("Training loss","Eğitim kaybı");axisLabel:parent.curves.training_loss?parent.curves.training_loss.metric||"":"";values:parent.curves.training_loss?parent.curves.training_loss.values:[] }
        TrainingPlot { Layout.fillWidth:true;heading:win.t("Internal validation loss","İç doğrulama kaybı");values:parent.curves.validation_loss?parent.curves.validation_loss.values:[] }
        TrainingPlot { Layout.fillWidth:true;heading:win.t("Learning rate","Öğrenme oranı");values:parent.curves.learning_rate?parent.curves.learning_rate.values:[] }
    }
    component Txt: Text { renderType: Text.NativeRendering; color: win.ink; font.pixelSize: 14 }
    component SlimBar: ScrollBar {
        id: bar
        policy: ScrollBar.AsNeeded
        implicitWidth: 8; implicitHeight: 8
        padding: 2
        contentItem: Rectangle { implicitWidth: 4; implicitHeight: 4; radius: 2; color: bar.pressed ? win.accent : win.muted; opacity: bar.active ? 0.85 : 0.4 }
        background: Rectangle { color: "transparent" }
    }
    component Card: Rectangle { antialiasing: true; radius: 13; border.color: win.edge; border.width: 1
        gradient: Gradient { GradientStop { position: 0; color: win.dark ? "#192748" : "#ffffff" } GradientStop { position: 1; color: win.panel } }
    }
    component Action: Button {
        id: b
        property bool primary: false
        implicitHeight: 40
        contentItem: Text { renderType: Text.NativeRendering; text: b.text; color: b.primary ? (win.dark ? "#09262b" : "white") : win.ink; font.pixelSize: 13; font.bold: b.primary; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
        background: Rectangle { radius: 8; color: b.primary ? win.accent : win.panel; border.color: b.hovered ? win.accent : win.edge; opacity: b.enabled ? 1 : 0.45 }
    }
    property bool overviewPage: true
    onModelPageChanged: if(modelPage) overviewPage=false
    onPrepPageChanged: if(prepPage) overviewPage=false
    onSciencePageChanged: if(sciencePage) overviewPage=false
    onCnnPageChanged: if(cnnPage) overviewPage=false
    property bool advisorOpen: true
    property int hubTab: 0
    function openHub(tab) {
        overviewPage=false; cnnPage=false; sciencePage=false; prepPage=false; modelPage=false; arenaPage=false
        hubTab=tab; rolesPage=tab===3
    }
    property bool cnnPage: false
    property bool modelPage: false
    property bool arenaPage: false
    property bool prepPage: false
    property bool rolesPage: false
    function openScientificAudit() {
        overviewPage=false;cnnPage=false;sciencePage=false;rolesPage=false;modelPage=false;arenaPage=false
        prepPage=true;prepPane.tab=3
        Qt.callLater(function(){if(prepPane.contentItem)prepPane.contentItem.contentY=Math.max(0,scientificAuditCard.mapToItem(prepPane.contentItem,0,0).y())})
    }
    function openAuditApproval() {
        overviewPage=false;cnnPage=false;sciencePage=false;rolesPage=false;modelPage=false;arenaPage=false
        prepPage=true;prepPane.tab=4
        Qt.callLater(function(){if(prepPane.contentItem)prepPane.contentItem.contentY=Math.max(0,workflowAuditCard.mapToItem(prepPane.contentItem,0,0).y())})
    }
    function openModels() {
        overviewPage=false
        cnnPage=false;sciencePage=false;rolesPage=false;prepPage=false;arenaPage=false
        modelPage=true;modelPane.tab=0
    }
    function openCNNConfiguration() {
        openModels()
        compareMode.checked=false
        familyFilter.currentIndex=2;modelSearch.text=""
        algorithm.currentIndex=modelPane.filtered.findIndex(function(m){return m.protocol==="sequence"})
    }
    function openTraining(sequenceArena) {
        overviewPage=false
        sciencePage=false;rolesPage=false;prepPage=false
        arenaPage=!!sequenceArena
        if(sequenceArena||modelPane.sequenceSelected&&!compareMode.checked){
            cnnArena.checked=!!sequenceArena
            cnnConfirm.checked=false
            modelPage=false;cnnPage=true
        } else {
            cnnPage=false;modelPage=true;modelPane.tab=1
        }
    }
    onRolesPageChanged: { if(rolesPage) { overviewPage=false; hubTab=3 } else if(hubTab===3) hubTab=0; if (prepPane && prepPane.contentItem) prepPane.contentItem.contentY=0 }
    property bool sciencePage: false
    property int scienceTab: 0
    function openScience(tab) {
        overviewPage=false
        cnnPage = false
        arenaPage = false
        modelPage = false
        prepPage = false
        rolesPage = false
        scienceTab = tab
        sciencePage = true
        Qt.callLater(function(){sciencePane.autoCalculate()})
    }
    function fmt(v) {
        return v === undefined || v === null ? "—" : typeof v === "number" ? Number(v.toPrecision(6)).toString() : String(v)
    }
    component ScienceCombo: ComboBox {
        id: sc
        readonly property bool interactionPopupVisible: popup.visible
        readonly property real interactionPopupHeight: popup.height
        implicitHeight: 40
        contentItem: Text { text: sc.displayText; color: win.ink; font.pixelSize: 14; leftPadding: 10; rightPadding: 20; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        background: Rectangle { color: win.bg; radius: 7; border.color: sc.activeFocus ? win.accent : win.edge }
        indicator: Text { text: "▾"; color: win.accent; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter }
    }
    component Plot: Card {
        id: plot
        objectName: "scientificPlot"
        property string heading: ""
        property string subtitle: ""
        property string kind: "bar"
        property var points: []
        property var labels: []
        property string xLabel: ""
        property string yLabel: ""
        property string categoryUnit: t("Count","Adet")
        property var reference: []
        property var limits: []
        property real sharedYMax: 0
        property real histEnd: 0
        property bool histConstant: false
        property bool expanded: false
        property var hits: []
        property var selected: null
        property string sourceChannel: ""
        readonly property string runId: win.workflowRunIds[sourceChannel]||""
        readonly property string descriptor: JSON.stringify({kind:kind,heading:heading,subtitle:subtitle,points:points,labels:labels,xLabel:xLabel,yLabel:yLabel,categoryUnit:categoryUnit,reference:reference,limits:limits,sharedYMax:sharedYMax,histEnd:histEnd,histConstant:histConstant,theme:win.dark?"dark":"light",width:graph?graph.width:0,height:graph?graph.height:0})
        readonly property string renderStamp: runId+"|"+descriptor
        property string paintingStamp: ""
        property string renderedStamp: ""
        readonly property bool exportReady: points.length>0&&!!runId&&win.workflow[sourceChannel]==="CURRENT"&&renderedStamp===renderStamp&&!backend.busy&&!backend.scienceBusy&&!backend.prepBusy
        onRenderStampChanged: if(graph)graph.requestPaint()
        property string exportMessage: ""
        property color plotBg: win.dark ? "#0c152a" : "#f8fafc"
        property color gridColor: win.dark ? "#25334d" : "#dce5ee"
        property color violet: win.dark ? "#bca1ff" : "#7052c9"
        property color teal: win.dark ? "#34e8d8" : "#087e83"
        property color amber: win.dark ? "#ffbd69" : "#b46b0e"
        Layout.fillWidth: true
        Layout.preferredHeight: expanded ? 540 : 350
        Layout.alignment: Qt.AlignTop
        Layout.columnSpan: expanded && parent && parent.columns ? parent.columns : 1
        border.color: selected ? win.accent : win.edge
        function pngData() { return graph.toDataURL("image/png") }
        function exportPng() {
            if (!exportReady) return
            exportMessage=backend.saveWorkflowChart(pngData(),heading,win.turkish,sourceChannel,runId,descriptor)
            exportTimer.restart()
        }
        Timer { id: exportTimer; interval: 5000; onTriggered: plot.exportMessage="" }
        function selectAt(x,y) {
            var best=null, dist=1e20
            for(var i=0;i<hits.length;i++) {
                var z=hits[i]
                if(z.rect && x>=z.x && x<=z.x+z.w && y>=z.y && y<=z.y+z.h) { best=z; break }
                if(!z.rect) {
                    var d=(x-z.x)*(x-z.x)+(y-z.y)*(y-z.y)
                    if(d<dist && d<=625) { best=z;dist=d }
                }
            }
            selected=best
        }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 13; spacing: 7
            RowLayout {
                Layout.fillWidth: true; spacing: 6
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 3
                    Txt { text: plot.heading; font.bold: true; font.pixelSize: 16; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    Txt { text: plot.subtitle; color: muted; font.pixelSize: 11; Layout.fillWidth: true; wrapMode: Text.Wrap }
                }
                Action { text: plot.expanded ? t("Restore","Küçült") : t("Expand","Büyüt"); implicitHeight: 30; implicitWidth: 62; onClicked: plot.expanded=!plot.expanded
                    ToolTip.visible: hovered; ToolTip.text: plot.expanded?t("Restore chart","Grafiği küçült"):t("Expand chart","Grafiği büyüt") }
                Action { text: "PNG"; implicitHeight: 30; implicitWidth: 48; enabled: plot.exportReady; onClicked: plot.exportPng()
                    ToolTip.visible: hovered; ToolTip.text: t("Export high-resolution chart","Yüksek çözünürlüklü grafik kaydet") }
            }
            Rectangle {
                id: plotSurface
                Layout.fillWidth: true; Layout.fillHeight: true; color: plot.plotBg; radius: 9; clip: true; border.color: plot.gridColor
                Canvas {
                    id: graph
                    objectName: "scientificCanvas"
                    width: parent.width*2; height: parent.height*2; scale: .5; transformOrigin: Item.TopLeft
                    antialiasing: true
                    onWidthChanged: requestPaint()
                    onHeightChanged: requestPaint()
                    onVisibleChanged: if(visible) requestPaint()
                    Connections {
                        target: plot
                        function onPointsChanged(){plot.selected=null;graph.requestPaint()}
                        function onKindChanged(){graph.requestPaint()}
                        function onLabelsChanged(){graph.requestPaint()}
                        function onReferenceChanged(){graph.requestPaint()}
                        function onLimitsChanged(){graph.requestPaint()}
                        function onHistEndChanged(){graph.requestPaint()}
                        function onHistConstantChanged(){graph.requestPaint()}
                        function onXLabelChanged(){graph.requestPaint()}
                        function onYLabelChanged(){graph.requestPaint()}
                        function onHeadingChanged(){graph.requestPaint()}
                    }
                    Connections { target: win; function onDarkChanged(){graph.requestPaint()} function onTurkishChanged(){graph.requestPaint()} }
                    onPainted: plot.renderedStamp=plot.paintingStamp
                    onPaint: {
                        plot.paintingStamp=plot.renderStamp
                        var c=getContext("2d"); c.resetTransform(); c.clearRect(0,0,width,height);c.scale(2,2)
                        var w=width/2,h=height/2,p=plot.points||[],hits=[]
                        plot.selected=null;plot.hits=[]
                        if(w<120||h<80)return
                        c.fillStyle=plot.plotBg;c.fillRect(0,0,w,h)
                        c.font="11px sans-serif";c.textBaseline="middle"
                        function label(s,x,y,align,color,font) {
                            c.font=font||"11px sans-serif";c.textAlign=align||"left";c.fillStyle=color||win.muted;c.fillText(String(s),x,y)
                        }
                        function cut(s,maxWidth) {
                            s=String(s);if(maxWidth<10)return ""
                            var out=s;while(out.length>1&&c.measureText(out).width>maxWidth)out=out.slice(0,-1)
                            return out===s?s:out.slice(0,-1)+"…"
                        }
                        function f(v) {
                            if(v===null||v===undefined||!isFinite(v))return "—"
                            if(Math.abs(v)>99999||(Math.abs(v)>0&&Math.abs(v)<.001))return Number(v).toExponential(2)
                            return Number(v.toPrecision(5)).toString()
                        }
                        function stroke(x1,y1,x2,y2,color,lw){
                            c.strokeStyle=color;c.lineWidth=lw||1;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()
                        }
                        function dash(x1,y1,x2,y2,color){
                            var len=Math.hypot(x2-x1,y2-y1);if(!len)return
                            for(var j=0;j<len;j+=10){var a=j/len,b=Math.min(len,j+5)/len;stroke(x1+(x2-x1)*a,y1+(y2-y1)*a,x1+(x2-x1)*b,y1+(y2-y1)*b,color,1.5)}
                        }
                        function dot(x,y,r,color){c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fill()}
                        function gradient(x,y0,y1,color){var g=c.createLinearGradient(x,y0,x,y1);g.addColorStop(0,color);g.addColorStop(1,plot.plotBg);return g}
                        function hit(x,y,caption){hits.push({x:x,y:y,caption:caption,rect:false})}
                        function rectHit(x,y,ww,hh,caption){hits.push({x:x,y:y,w:ww,h:hh,caption:caption,rect:true})}
                        function legend(text,color,x,y) { dot(x,y,3.5,color);label(text,x+9,y,"left") }
                        if(!p.length){label(t("No valid observations","Geçerli gözlem yok"),w/2,h/2,"center",win.muted,"13px sans-serif");return}
                        if(plot.kind==="heat"||plot.kind==="confusion"){
                            var n=p.length, left=92, bottomSpace=54, cell=Math.min((w-left-18)/n,(h-bottomSpace-28)/n), origin=Math.max(left,(w-n*cell+50)/2), top=28
                            if(cell<12)return
                            function colorFor(v){
                                if(v===null||v===undefined||!isFinite(v))return plot.gridColor
                                var a=Math.abs(v), neutral=win.dark?[39,52,75]:[237,241,248], dest=v<0?(win.dark?[190,132,255]:[112,70,191]):(win.dark?[21,210,195]:[5,113,122])
                                return "rgb("+[0,1,2].map(function(k){return Math.round(neutral[k]*(1-a)+dest[k]*a)}).join(",")+")"
                            }
                            for(var i=0;i<n;i++){
                                label(cut(plot.labels[i],cell-4),origin+(i+.5)*cell,14,"center")
                                label(cut(plot.labels[i],origin-9),origin-7,top+(i+.5)*cell,"right")
                                for(var j=0;j<n;j++){
                                    var v=p[i][j],xx=origin+j*cell,yy=top+i*cell
                                    c.fillStyle=colorFor(v);c.fillRect(xx+1,yy+1,cell-3,cell-3)
                                    var fg=v===null||v===undefined?win.muted:Math.abs(v)>.62?(win.dark?"#071424":"#ffffff"):win.ink
                                    if(cell>=26)label(v===null||v===undefined?"—":Number(v).toFixed(2),xx+cell/2,yy+cell/2,"center",fg,"bold 11px sans-serif")
                                    rectHit(xx,yy,cell,cell,String(plot.labels[i])+" × "+String(plot.labels[j])+(plot.kind==="confusion"?"\nProportion = ":"\nPearson r = ")+f(v))
                                }
                            }
                            var gx=origin,gy=top+n*cell+15,gw=n*cell
                            for(var k=0;k<100;k++){c.fillStyle=colorFor(plot.kind==="confusion"?k/99:-1+2*k/99);c.fillRect(gx+gw*k/100,gy,gw/100+1,8)}
                            label(plot.kind==="confusion"?"0":"−1",gx,gy+19,"left");label(plot.kind==="confusion"?"0.5":"0",gx+gw/2,gy+19,"center");label("1",gx+gw,gy+19,"right")
                            plot.hits=hits;return
                        }
                        if(plot.kind==="category"){
                            var max=1
                            for(var i=0;i<p.length;i++)max=Math.max(max,Number(p[i][1]))
                            var left=Math.min(130,w*.28), right=w-78, top=13, bottom=h-29, band=(bottom-top)/p.length, bh=Math.min(24,band*.64), pw=right-left
                            for(var i=0;i<p.length;i++){
                                var y=top+(i+.5)*band, value=Number(p[i][1]), bw=pw*value/max, color=win.hues[i%4]
                                label(cut(p[i][0],left-12),left-8,y,"right")
                                c.fillStyle=plot.gridColor;c.fillRect(left,y-bh/2,pw,bh)
                                if(value>0){c.globalAlpha=.88;c.fillStyle=color;c.fillRect(left,y-bh/2,bw,bh);c.globalAlpha=1}
                                label(f(value),right+8,y,"left",win.ink,"bold 11px sans-serif")
                                rectHit(left,y-band/2,pw+74,band,String(p[i][0])+"\n"+plot.categoryUnit+": "+f(value))
                            }
                            label(plot.categoryUnit,left+pw/2,h-12,"center");plot.hits=hits;return
                        }
                        var isHist=plot.kind==="bar",isBox=plot.kind==="box",isEcdf=plot.kind==="ecdf",isProbability=plot.kind==="roc"||plot.kind==="pr",isLine=plot.kind==="line"||isEcdf||isProbability,isOut=plot.kind==="outlier"
                        var x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity
                        for(var i=0;i<p.length;i++){x0=Math.min(x0,Number(p[i][0]));x1=Math.max(x1,Number(p[i][0]));y0=Math.min(y0,Number(p[i][1]));y1=Math.max(y1,Number(p[i][1]))}
                        if(isHist){y0=0;x1=plot.histEnd;if(plot.histConstant){x0-=.5;x1+=.5}}
                        if(isBox){x0=0;x1=1}
                        if(isLine){y0=0;y1=Math.max(y1,plot.sharedYMax);if(isEcdf||isProbability)y1=1}
                        if(isProbability){x0=0;x1=1}
                        if(plot.reference.length===2)for(var i=0;i<2;i++){y0=Math.min(y0,plot.reference[i][1]);y1=Math.max(y1,plot.reference[i][1])}
                        if(isOut&&plot.limits.length===2){y0=Math.min(y0,plot.limits[0]);y1=Math.max(y1,plot.limits[1])}
                        function scale(a,b,integer,zero){
                            if(!isFinite(a)||!isFinite(b))return [0,1,.25]
                            if(a===b){var pad=Math.max(Math.abs(a)*.05,.5);a-=pad;b+=pad}
                            if(zero)a=0
                            var rough=(b-a)/4,pow=Math.pow(10,Math.floor(Math.log(rough)/Math.LN10)),k=rough/pow
                            var step=(k<=1?1:k<=2?2:k<=2.5?2.5:k<=5?5:10)*pow
                            if(integer)step=Math.max(1,Math.ceil(step))
                            return [Math.floor(a/step)*step,Math.ceil(b/step)*step,step]
                        }
                        var xs=isProbability?[0,1,.25]:scale(x0,x1,false,false),ys=(isEcdf||isProbability)?[0,1,.25]:scale(y0,y1,isHist,isHist||isLine)
                        if(!isHist&&!isBox&&x0!==x1&&xs[0]===xs[1])xs=[x0,x1,(x1-x0)/4]
                        var left=64,right=w-20,top=24,bottom=h-45,pw=right-left,ph=bottom-top
                        if(pw<40||ph<30||xs[1]===xs[0]||ys[1]===ys[0])return
                        function sx(x){return left+(x-xs[0])/(xs[1]-xs[0])*pw}
                        function sy(y){return bottom-(y-ys[0])/(ys[1]-ys[0])*ph}
                        for(var i=0;i<12;i++){var val=ys[0]+i*ys[2];if(val>ys[1]+ys[2]*.001)break;var y=sy(val);stroke(left,y,right,y,plot.gridColor);label(f(val),left-8,y,"right")}
                        if(!isBox)for(var i=0;i<12;i++){var val=xs[0]+i*xs[2];if(val>xs[1]+xs[2]*.001)break;var x=sx(val);stroke(x,top,x,bottom,plot.gridColor);label(f(val),x,bottom+14,"center")}
                        stroke(left,top,left,bottom,win.muted);stroke(left,bottom,right,bottom,win.muted)
                        if(plot.xLabel)label(cut(plot.xLabel,pw),left+pw/2,h-10,"center",win.ink)
                        if(plot.yLabel){c.save();c.translate(13,top+ph/2);c.rotate(-Math.PI/2);label(cut(plot.yLabel,ph),0,0,"center",win.ink);c.restore()}
                        if(isHist){
                            for(var i=0;i<p.length;i++){
                                var lo=plot.histConstant?x0:p[i][0],hi=plot.histConstant?x1:(i+1<p.length?p[i+1][0]:plot.histEnd),n=p[i][1],x=sx(lo),bw=Math.max(1,sx(hi)-x),y=sy(n)
                                c.fillStyle=gradient(x,y,bottom,plot.teal);c.fillRect(x+1,y,Math.max(1,bw-2),bottom-y)
                                stroke(x+1,y,x+bw-1,y,plot.teal,2)
                                if(n&&bw>25)label(f(n),x+bw/2,Math.max(top+7,y-9),"center",win.ink,"bold 11px sans-serif")
                                var range=plot.histConstant?f(p[i][0]):"["+f(lo)+", "+f(hi)+(i===p.length-1?"]":")")
                                rectHit(x,top,bw,ph,range+"\n"+t("Count: ","Adet: ")+f(n))
                            }
                            legend(t("Frequency","Frekans"),plot.teal,left+5,10)
                        }else if(isBox){
                            var mid=left+pw*.43,bw=Math.min(94,pw*.32)
                            var min=sy(p[0][1]),q1=sy(p[1][1]),med=sy(p[2][1]),q3=sy(p[3][1]),max=sy(p[4][1])
                            stroke(mid,min,mid,max,plot.violet,2);stroke(mid-bw*.32,min,mid+bw*.32,min,plot.violet,2);stroke(mid-bw*.32,max,mid+bw*.32,max,plot.violet,2)
                            c.fillStyle=gradient(mid,q3,q1,plot.violet);c.fillRect(mid-bw/2,q3,bw,Math.max(2,q1-q3));c.strokeStyle=plot.violet;c.lineWidth=2;c.strokeRect(mid-bw/2,q3,bw,Math.max(2,q1-q3))
                            stroke(mid-bw/2,med,mid+bw/2,med,plot.teal,3)
                            var names=["Min","Q1",t("Median","Medyan"),"Q3","Max"],prev=-100
                            for(var i=4;i>=0;i--){var yy=sy(p[i][1]),ty=Math.min(bottom-(i*13),Math.max(yy,prev+13));prev=ty;stroke(mid+bw/2,yy,mid+bw/2+10,ty,plot.gridColor);label(names[i]+"  "+f(p[i][1]),mid+bw/2+13,ty,"left",win.ink);hit(mid,yy,names[i]+": "+f(p[i][1]))}
                            legend(t("Median","Medyan"),plot.teal,left+5,10)
                        }else{
                            if(isOut&&plot.limits.length===2){
                                for(var i=0;i<2;i++)dash(left,sy(plot.limits[i]),right,sy(plot.limits[i]),plot.amber)
                                legend(t("IQR limits","IQR sınırları"),plot.amber,left+5,10)
                            }else if(plot.reference.length===2){
                                dash(sx(plot.reference[0][0]),sy(plot.reference[0][1]),sx(plot.reference[1][0]),sy(plot.reference[1][1]),plot.violet)
                                legend(plot.kind==="identity"?"y = x":plot.kind==="qq"?t("Quartile reference","Çeyrek referansı"):t("OLS fit","OLS uyumu"),plot.violet,left+5,10)
                            }else if(isLine)legend(isProbability?plot.yLabel:isEcdf?t("Cumulative probability","Birikimli olasılık"):(plot.yLabel||t("Value","Değer")),plot.teal,left+5,10)
                            if(isLine){
                                function path(){
                                    c.moveTo(sx(p[0][0]),isEcdf?sy(0):sy(p[0][1]))
                                    if(isEcdf)c.lineTo(sx(p[0][0]),sy(p[0][1]))
                                    for(var i=1;i<p.length;i++){if(isEcdf)c.lineTo(sx(p[i][0]),sy(p[i-1][1]));c.lineTo(sx(p[i][0]),sy(p[i][1]))}
                                }
                                c.beginPath();path();c.lineTo(sx(p[p.length-1][0]),bottom);c.lineTo(sx(p[0][0]),bottom);c.closePath();c.globalAlpha=.28;c.fillStyle=gradient(left,top,bottom,plot.teal);c.fill();c.globalAlpha=1
                                c.beginPath();path();c.strokeStyle=plot.teal;c.lineWidth=2.2;c.stroke()
                            }
                            for(var i=0;i<p.length;i++){
                                var x=sx(p[i][0]),y=sy(p[i][1]),flag=isOut&&p[i][2]===1,color=flag?plot.amber:plot.teal
                                if(!isLine||p.length<20){c.globalAlpha=.19;dot(x,y,flag?7:6,color);c.globalAlpha=.9;dot(x,y,flag?4.5:3.3,color);c.globalAlpha=1}
                                hit(x,y,(plot.xLabel||"x")+" = "+f(p[i][0])+"\n"+(plot.yLabel||"y")+" = "+f(p[i][1])+(flag?"\n"+t("IQR flag","IQR işareti"):""))
                            }
                        }
                        plot.hits=hits
                    }
                }
                MouseArea {
                    anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
                    onPositionChanged: function(mouse){plot.selectAt(mouse.x,mouse.y)}
                    onExited: plot.selected=null
                }
                Rectangle {
                    visible: !!plot.selected && !plot.selected.rect
                    x: plot.selected?plot.selected.x-5:0; y: plot.selected?plot.selected.y-5:0
                    width: 10; height: 10; radius: 5; color: "transparent"; border.color: win.ink; border.width: 1.5
                }
                Rectangle {
                    visible: !!plot.selected; z: 2; color: win.panel; border.color: win.accent; radius: 6
                    width: Math.min(parent.width-16, Math.max(108, tip.implicitWidth+20)); height: tip.implicitHeight+14
                    x: plot.selected?Math.max(8,Math.min(parent.width-width-8,plot.selected.x+12)):0
                    y: plot.selected?Math.max(8,Math.min(parent.height-height-8,plot.selected.y-height-8)):0
                    Txt { id: tip; anchors.fill: parent; anchors.margins: 7; text: plot.selected?plot.selected.caption:""; font.pixelSize: 12; wrapMode: Text.Wrap }
                }
            }
            Txt { Layout.fillWidth: true; elide: Text.ElideRight; color: plot.exportMessage?win.accent:win.muted; font.pixelSize: 11
                text: plot.exportMessage || (plot.selected ? plot.selected.caption.replace(/\n/g,"  ·  ") : t("Hover to inspect values","Değerleri incelemek için grafiğin üzerinde gezinin")) }
        }
    }
    onClosing: function(close) { if (backend.cnnBusy) {close.accepted=false} else if (backend.busy) { close.accepted = false; backend.cancel() } else if (backend.scienceBusy || backend.prepBusy) { close.accepted = false } }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 60; color: panel
            RowLayout {
                anchors.fill: parent; anchors.margins: 14; spacing: 14
                Action { text: "☰"; onClicked: win.compact = !win.compact }
                Action { text: t("Advisor","Danışman"); onClicked: win.advisorOpen=!win.advisorOpen }
                Rectangle { width: 38; height: 38; radius: 11; gradient: Gradient { GradientStop { position: 0; color: "#7765e8" } GradientStop { position: 1; color: "#24b9bd" } }
 Txt { anchors.centerIn: parent; text: "X"; color: "white"; font.bold: true; font.pixelSize: 24 } }
                Txt { text: "X-TRUST"; font.pixelSize: 23; font.bold: true }
                Txt { text: " / RESEARCH STUDIO"; color: muted; visible: win.width > 1100 }
                Item { Layout.fillWidth: true }
                Action { text: win.effects ? t("Aurora: ON", "Aurora: AÇIK") : t("Aurora: OFF", "Aurora: KAPALI"); primary: win.effects; onClicked: win.effects = !win.effects }
                Action { objectName:"toggleStudioLanguage";text: turkish ? "TR / EN" : "EN / TR";enabled:!win.localeSwitching;onClicked:win.toggleLocale() }
                Action { text: dark ? "☀ Light" : "☾ Dark"; onClicked: win.dark = !win.dark }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 16
            Card {
                Layout.fillHeight: true; Layout.preferredWidth: compact ? 58 : (win.width < 1000 ? 170 : 220)
                ScrollView { id: navScroll; anchors.fill: parent; anchors.margins: 8; clip: true; contentWidth: availableWidth
                    ScrollBar.vertical: SlimBar {}
                    ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                ColumnLayout {
                    width: navScroll.availableWidth; spacing: 3
                    Repeater {
                        model: [
                            ["OVERVIEW","GENEL BAKIŞ","",-1],
                            ["Overview","Genel Bakış","overview",1],
                            ["DATA WORKSPACE","VERİ ÇALIŞMA ALANI","",-1],
                            ["Data Hub","Veri Merkezi","data",1],
                            ["Data Analysis","Veri Analizi","analysis",2],
                            ["Preprocessing","Ön İşleme","prep",3],
                            ["MODELLING","MODELLEME","",-1],
                            ["Model Selection","Model Seçimi","models",5],
                            ["Hyperparameter Opt.","Hiperparametre Opt.","hpo",6],
                            ["AutoML Engine","AutoML Motoru","automl",7],
                            ["Training","Eğitim","training",7],
                            ["Model Arena","Model Arenası","arena",8],
                            ["TRUST & RESEARCH","GÜVEN & ARAŞTIRMA","",-1],
                            ["Explainable AI","Açıklanabilir YZ","xai",10],
                            ["Robustness Lab","Dayanıklılık Lab.","robust",11],
                            ["Fairness Lab","Adalet Lab.","fair",12],
                            ["Uncertainty Lab","Belirsizlik Lab.","uncertainty",13],
                            ["EXPERIMENTS & REPORTING","DENEYLER & RAPORLAR","",-1],
                            ["Experiments","Deney Yöneticisi","experiments",15],
                            ["Report Center","Rapor Merkezi","report",16],
                            ["SYSTEM","SİSTEM","",-1],
                            ["Settings & Diagnostics","Ayarlar ve Tanılama","settings",17]
                        ]
                        delegate: Rectangle {
                            required property var modelData; required property int index
                            readonly property string route: modelData[2]
                            readonly property bool available: ["overview","data","analysis","prep","models","hpo","automl","training","arena","experiments","report"].indexOf(route)>=0
                            readonly property bool stageAllowed: route==="analysis" ? (backend.analysisPreviewEnabled || !!backend.approvedProtocolId) : route==="prep" ? (win.workflow.prep==="CURRENT" || win.workflow.prep==="STALE" || win.workflow.prep==="FAILED" || win.workflow.prep==="CANCELLED" || win.workflow[sciencePane.activeChannel]==="CURRENT") : (route==="hpo"||route==="automl") ? backend.workflowAuditApproved : true
                            readonly property bool activeRoute:
                                route==="overview"&&overviewPage ||
                                route==="data"&&!overviewPage&&!cnnPage&&!sciencePage&&!prepPage&&!modelPage ||
                                route==="analysis"&&sciencePage&&scienceTab!==6&&scienceTab!==7 ||
                                route==="roles"&&rolesPage || route==="prep"&&prepPage&&!rolesPage ||
                                route==="models"&&modelPage&&modelPane.tab===0&&!arenaPage ||
                                route==="hpo"&&modelPage&&modelPane.tab===9 || route==="automl"&&modelPage&&modelPane.tab===10 ||
                                route==="training"&&(cnnPage&&!arenaPage||modelPage&&modelPane.tab>=1&&modelPane.tab<=4) ||
                                route==="arena"&&(cnnPage&&arenaPage||modelPage&&(modelPane.tab===8||arenaPage&&modelPane.tab===0)) ||
                                route==="advisor"&&(sciencePage&&scienceTab===6||modelPage&&modelPane.tab===5) ||
                                route==="experiments"&&modelPage&&modelPane.tab===6 ||
                                route==="report"&&(sciencePage&&scienceTab===7||modelPage&&modelPane.tab===7)
                            objectName: "nav_"+route
                            Layout.fillWidth: true; Layout.preferredHeight: route ? 36 : 25
                            color: activeRoute ? (dark ? "#203b50" : "#dceff2") : "transparent"; radius: 8
                            RowLayout { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 5; spacing: 8
                                Image { smooth: true; mipmap: true; sourceSize.width: Math.ceil(width * 2); sourceSize.height: Math.ceil(height * 2); visible: !!route; Layout.preferredWidth: 19; Layout.preferredHeight: 19; source: visible ? "icons/nav"+modelData[3]+(dark?"d":"l")+".svg" : "" }
                                Txt { visible: !compact; Layout.fillWidth: true; wrapMode: route==="roles"?Text.WordWrap:Text.NoWrap; elide: route==="roles"?Text.ElideNone:Text.ElideRight; text: t(modelData[0],modelData[1]); color: activeRoute ? accent : muted; opacity: route&&!available?0.55:1; font.pixelSize: route ? 13 : 10; font.bold: activeRoute }
                            }
                            MouseArea { anchors.fill: parent; enabled: available&&stageAllowed&&!backend.cnnBusy&&!backend.modelBusy&&!backend.comparisonBusy&&!backend.searchBusy; cursorShape: enabled?Qt.PointingHandCursor:Qt.ArrowCursor; onClicked: {
                                win.overviewPage=false;win.cnnPage=false;win.sciencePage=false;win.rolesPage=false;win.prepPage=false;win.modelPage=false;win.arenaPage=false
                                if(route==="overview"){win.overviewPage=true}
                                else if(route==="data")win.openHub(0)
                                else if(route==="prep"){win.prepPage=true}
                                else if(route==="models")win.openModels()
                                else if(route==="hpo"||route==="automl")modelPane.openSearch(route==="automl")
                                else if(route==="training")win.openTraining(false)
                                else if(route==="arena"){win.arenaPage=true;win.modelPage=true;compareMode.checked=true;modelPane.tab=backend.labSummary.kind==="comparison"?8:0}
                                else if(route==="experiments"||route==="report"){win.modelPage=true;modelPane.tab=route==="experiments"?6:7}
                                else if(route!=="data")win.openScience(route==="advisor"?6:0)
                            } }
                            ToolTip.visible: route!=="" && navHover.hovered && (compact || !available || !stageAllowed)
                            ToolTip.text: t(modelData[0],modelData[1]) + (!available?t(" · Planned"," · Planlandı"):!stageAllowed?t(" · Complete the preceding stage first"," · Önce önceki aşamayı tamamlayın"):"")
                            HoverHandler{id:navHover}
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Txt { text: compact ? "●" : "●  LOCAL WORKSPACE"; color: accent; font.pixelSize: 10 }
                }
                }
            }
            ScrollView {
                visible:win.overviewPage; Layout.fillWidth:true; Layout.fillHeight:true; clip:true; contentWidth:availableWidth
                id: overviewScroll
                ColumnLayout { width:overviewScroll.availableWidth; spacing:12
                    Txt { text:t("Overview","Genel Bakış"); font.pixelSize:30; font.bold:true }
                    Txt { Layout.fillWidth:true; wrapMode:Text.Wrap; text:backend.filename||t("No dataset loaded","Veri seti yüklenmedi"); color:accent }
                    Txt { text:t("Rows / Columns / Missing","Satır / Sütun / Eksik")+": "+(p.rows||0)+" / "+cols.length+" / "+missingCount }
                    Action { text:t("Open Data Hub","Veri Merkezini Aç"); onClicked:win.openHub(0) }
                    Txt { text:t("Workflow status","İş akışı durumu"); font.bold:true }
                    Repeater { model:["science","prep","validation","model","comparison","cnn","multi","search"]
                        delegate: Card { required property string modelData; Layout.fillWidth:true; Layout.preferredHeight:42
                            Txt { anchors.centerIn:parent; text:modelData+" · "+win.workflowLabel(modelData) }
                        }
                    }
                    Txt { text:t("Recent experiments","Son deneyler"); font.bold:true }
                    Repeater { model:backend.modelHistory
                        delegate: Txt { required property var modelData; Layout.fillWidth:true; wrapMode:Text.Wrap; text:modelData.model+" · "+modelData.created_utc }
                    }
                }
            }
            ScrollView {
                id: cnnPane; onVisibleChanged: if (visible && contentItem) contentItem.contentY=0; visible: win.cnnPage; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                objectName: "cnnTrainingPane"
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar {policy:ScrollBar.AlwaysOff}
                property var params: ({})
                property var cnnAudit: ({})
                property string auditSignature: ""
                property string task: modelPane.taskKey
                property int layerCount: params.layers || 1
                readonly property int target: targetBox.currentIndex-1
                readonly property int timestamp: timestampBox.currentIndex-1
                readonly property int group: groupBox.currentIndex-1
                readonly property var validFeatures: win.cols.map(function(c,i){return i}).filter(function(i){return i!==cnnPane.target&&i!==cnnPane.timestamp&&i!==cnnPane.group&&i!==prepPane.identifierColumn&&prepPane.excludedFeatures.indexOf(i)<0&&!prepPane.steps.some(function(s){return s.column===i&&s.method==="drop"})})
                readonly property bool rolesReady: prepPane.rolesValid()&&timestamp>=0&&validFeatures.length>0&&validFeatures.every(function(i){return (win.p.types||[])[i]==="numeric"})
                readonly property string signature: JSON.stringify([win.p.sha256||"",task,target,timestamp,group,validFeatures,params,cnnSeed.value,cnnTrain.value,cnnVal.value,cnnArena.checked])
                readonly property bool stale: win.workflow.cnn==="STALE"
                onSignatureChanged: {
                    if(cnnConfirm&&!win.localeSwitching)cnnConfirm.checked=false
                    cnnAudit=({}); auditSignature=""
                    win.syncWorkflow("cnn",signature)
                }
                onTaskChanged: params=({})
                function setParam(k,v) { var p=Object.assign({},params); p[k]=v; params=p }
                function paramValue(f) { return params[f.key]===undefined?f.default:params[f.key] }
                function validParams() { return backend.cnnSpecs(task).every(function(f){var v=paramValue(f);return f.kind==="choice"?f.choices.indexOf(v)>=0:typeof v==="number"&&isFinite(v)&&v>=f.minimum&&v<=f.maximum&&(f.kind!=="integer"||Math.floor(v)===v)}) }
                Connections { target: win; function onPChanged() { if(cnnConfirm)cnnConfirm.checked=false } }
                ColumnLayout {
                    width: cnnPane.availableWidth; spacing: 10
                    Action { text: t("Edit CNN network", "CNN ağını düzenle"); enabled: !backend.cnnBusy; onClicked: win.openCNNConfiguration() }
                    Txt { text: win.arenaPage?t("Sequence Model Arena","Zamansal Model Arenası"):t("CNN Training Studio","CNN Eğitim Stüdyosu"); font.pixelSize: 30; font.bold: true }
                    Txt { text: t("Ordered raw CSV • chronological split • CPU", "Sıralı ham CSV • kronolojik bölümleme • CPU"); color: muted }
                    ColumnLayout {
                        enabled: !backend.cnnBusy
                        Layout.fillWidth: true
                        Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;text:cnnPane.task==="regression"?t("PyTorch CNN Regressor","PyTorch CNN Regresyon"):t("PyTorch CNN Classifier","PyTorch CNN Sınıflandırma");font.bold:true }
                        Txt {Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Target: ","Hedef: ")+targetBox.currentText+" · "+t("Timestamp: ","Zaman: ")+timestampBox.currentText+" · "+t("Group: ","Grup: ")+groupBox.currentText}
                        Txt {Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Raw predictors: ","Ham girdiler: ")+cnnPane.validFeatures.map(function(i){return win.cols[i]}).join(", ")}
                        Action {objectName:"cnnEditRoles";text:t("Edit data roles","Veri rollerini düzenle");onClicked:{win.cnnPage=false;win.arenaPage=false;win.hubTab=3;win.rolesPage=true}}
                        Txt {visible:!cnnPane.rolesReady;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Select distinct target, timestamp and numeric predictors in Target & Feature Selection.","Hedef ve Özellik Seçiminde farklı hedef, zaman damgası ve sayısal girdiler belirleyin.")}
                        Txt {visible:!cnnPane.validParams();Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Correct the network parameters in Model Selection.","Model Seçiminde ağ parametrelerini düzeltin.")}
                        GridLayout{Layout.fillWidth:true;columns:cnnPane.availableWidth>=650?3:1
                            ColumnLayout{Layout.fillWidth:true;Txt{text:"Seed";color:muted}
                                SpinBox{id:cnnSeed;objectName:"cnnSeed";from:0;to:2147483647;value:42;editable:true;Layout.fillWidth:true}}
                            ColumnLayout{Layout.fillWidth:true;Txt{text:t("Train %","Eğitim %");color:muted}
                                SpinBox{id:cnnTrain;objectName:"cnnTrain";from:5;to:90;value:60;editable:true;Layout.fillWidth:true}}
                            ColumnLayout{Layout.fillWidth:true;Txt{text:t("Validation %","Doğrulama %");color:muted}
                                SpinBox{id:cnnVal;objectName:"cnnVal";from:5;to:90;value:20;editable:true;Layout.fillWidth:true}}
                        }
                        Txt{Layout.fillWidth:true;text:"Test %: "+(100-cnnTrain.value-cnnVal.value);color:cnnTrain.value+cnnVal.value>95?hues[2]:ink}
                        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: t("CNN uses raw numeric CSV with its own chronological split, not fitted tabular transformations.", "CNN ham sayısal CSV ve kendi kronolojik bölmesini kullanır; fit edilmiş tablo dönüşümlerini kullanmaz."); color: muted }
                        ThemeCheck { id: cnnArena; visible:false; text: t("Compare CNN, DNN, Linear, Random Forest", "CNN, DNN, Linear, Random Forest karşılaştır") }
                        Action { objectName:"assessCNN"; Layout.fillWidth:true; text:t("Assess CNN scientific audit","CNN bilimsel denetimini değerlendir"); enabled:!backend.cnnBusy&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&cnnPane.rolesReady&&cnnPane.validParams()&&cnnTrain.value+cnnVal.value<=95; onClicked:{
                            prepPane.publishRoles(); cnnConfirm.checked=false
                            cnnPane.cnnAudit=backend.assessCNN(cnnPane.task,cnnPane.target,cnnPane.validFeatures,cnnPane.timestamp,cnnPane.group,cnnPane.params,cnnSeed.value,cnnArena.checked,cnnTrain.value,cnnVal.value)
                            cnnPane.auditSignature=cnnPane.signature
                        } }
                        Txt {Layout.fillWidth:true;wrapMode:Text.Wrap;text:cnnPane.cnnAudit.error||((cnnPane.cnnAudit.issues||[]).map(function(i){return i.level+": "+i.code+" "+(i.detail||"")}).join("\n"))}
                        TextField {id:cnnAuditReason;objectName:"cnnAuditReason";Layout.fillWidth:true;maximumLength:4000;placeholderText:t("Warning acknowledgement reason","Uyarı onay gerekçesi")}
                        ThemeCheck { id: cnnConfirm; objectName:"cnnConfirm"; enabled:!!cnnPane.cnnAudit.assessment_id&&cnnPane.auditSignature===cnnPane.signature&&!(cnnPane.cnnAudit.issues||[]).some(function(i){return i.level==="BLOCKER"}); text: t("Approve chronological evaluation (not final independent test)", "Kronolojik değerlendirmeyi onayla (nihai bağımsız test değil)") }
                        Action { objectName:"runCNN"; primary: true; text: cnnArena.checked ? t("Run Sequence Arena", "Sıralı Model Arena") : t("Train CNN", "CNN Eğit"); enabled:win.developmentOpen&& !backend.cnnBusy&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&cnnConfirm.checked&&cnnConfirm.enabled&&(!(cnnPane.cnnAudit.issues||[]).length||cnnAuditReason.text.trim().length>0)&&cnnTrain.value+cnnVal.value<=95&&cnnPane.rolesReady&&cnnPane.validParams(); onClicked: {
                            prepPane.publishRoles()
                            win.syncWorkflow("cnn",cnnPane.signature)
                            backend.runCNN(cnnPane.task,cnnPane.target,cnnPane.validFeatures,cnnPane.timestamp,cnnPane.group,cnnPane.params,cnnSeed.value,cnnArena.checked,cnnTrain.value,cnnVal.value,cnnPane.cnnAudit.assessment_id,cnnAuditReason.text)
                            cnnConfirm.checked=false
                        } }
                    }
                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.workflow.cnn==="CURRENT"?accent:muted;text:t("Run status: ","Çalıştırma durumu: ")+win.workflowLabel("cnn")}
                    Txt {visible:cnnPane.stale&&backend.cnnFolds.length>0;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Previous run — configuration or roles changed. Train again for current results.","Önceki deney — yapılandırma veya roller değişti. Güncel sonuç için yeniden eğitin.")}
                    Txt { visible: backend.cnnBusy; text: t("Training…", "Eğitiliyor…"); color: accent }
                    Repeater {
                        model: backend.cnnFolds
                        delegate: ColumnLayout {
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            id: cnnFoldCard
                            readonly property bool arenaFold: !modelData.tensor_shapes
                            Txt { text: "Fold " + (index+1) + (cnnFoldCard.arenaFold ? " | Arena" : " | Best epoch: " + modelData.best_epoch); font.bold: true }
                            Repeater { model: cnnFoldCard.arenaFold ? Object.keys(modelData.metrics||{}).map(function(k){return {name:k, scores:modelData.metrics[k]}}) : []; delegate: Txt { required property var modelData; text: modelData.name + "  |  " + Object.keys(modelData.scores).map(function(k){return k + ": " + Number(modelData.scores[k]).toPrecision(5)}).join("  |  ") } }
                            Txt {visible:!cnnFoldCard.arenaFold;Layout.fillWidth:true;wrapMode:Text.Wrap;text:Object.keys(modelData.metrics||{}).filter(function(k){return cnnPane.stale||modelPane.metricDisplayed(k==="accuracy"?"Accuracy":k.toUpperCase(),cnnPane.task)}).map(function(k){return k.toUpperCase()+": "+fmt(modelData.metrics[k])}).join("  ·  ")}
                            Txt { visible: !cnnFoldCard.arenaFold; text: t("Tensor Inspector (excluding batch)", "Tensör boyutları (batch hariç)") }
                            Repeater { model: modelData.tensor_shapes || []; delegate: Txt {
                                required property var modelData
                                text: modelData.layer + "  →  " + modelData.shape.join(" × ")
                            } }
                            Repeater {
                                model: cnnFoldCard.arenaFold ? [] : [{label:"Training / Validation Loss", series:[modelData.loss,modelData.validation_loss]}, {label:"Learning Rate",series:[modelData.learning_rate]}]
                                delegate: ColumnLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    Txt { text: modelData.label }
                                    Canvas {
                                        Layout.fillWidth: true; Layout.preferredHeight: 160
                                        property var series: parent.modelData.series
                                        onSeriesChanged: requestPaint()
                                        onWidthChanged: requestPaint()
                                        onHeightChanged: requestPaint()
                                        onPaint: {
                                            var c=getContext("2d"); c.clearRect(0,0,width,height)
                                            var hi=0, n=1
                                            for(var a=0;a<series.length;a++){n=Math.max(n,series[a].length);for(var b=0;b<series[a].length;b++)hi=Math.max(hi,series[a][b])}
                                            hi=Math.max(hi,1e-12)
                                            c.strokeStyle=win.edge; c.strokeRect(40,10,width-50,height-35)
                                            c.fillStyle=win.ink; c.font="11px sans-serif"; c.fillText(hi.toPrecision(3),2,12); c.fillText("0",20,height-25); c.fillText("1",40,height-8); c.fillText(String(n),width-30,height-8)
                                            for(var j=0;j<series.length;j++){
                                                c.strokeStyle=j===0?"#16a34a":"#f59e0b"; c.fillStyle=c.strokeStyle; c.lineWidth=2; c.beginPath()
                                                for(var k=0;k<series[j].length;k++){var x=40+k*(width-50)/Math.max(1,n-1),y=10+(height-35)*(1-series[j][k]/hi);if(k===0)c.moveTo(x,y);else c.lineTo(x,y);c.fillRect(x-1,y-1,3,3)} c.stroke()
                                            }
                                        }
                                    }
                                }
                            }
                            Txt { visible: !cnnFoldCard.arenaFold; text: t("Green: training / learning rate; amber: validation", "Yeşil: eğitim / öğrenme oranı; turuncu: validasyon") }
                        }
                    }
                    Txt { visible: backend.cnnRanking.length>0; text: t("Arena ranking — unweighted mean across folds", "Arena sıralaması — fold ortalaması"); font.bold: true }
                    Repeater {
                        model: backend.cnnRanking
                        delegate: RowLayout {
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            Txt { text: (index+1) + ". " + modelData.model; Layout.preferredWidth: 130 }
                            Rectangle {
                                Layout.fillWidth: true; height: 14; radius: 4; color: win.edge
                                Rectangle { height: parent.height; radius: 4; color: accent; width: parent.width * Math.min(1, modelData.metric === "accuracy" ? modelData.score : modelData.score / Math.max(1e-12, backend.cnnRanking[backend.cnnRanking.length-1].score)) }
                            }
                            Txt { text: modelData.metric + " " + Number(modelData.score).toPrecision(5) }
                        }
                    }
                    Repeater {
                        model: backend.cnnPredictions
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Txt { text: "Fold " + modelData.fold + " | " + modelData.model + " | " + t("Truth / Prediction", "Gerçek / Tahmin") }
                            Canvas {
                                Layout.fillWidth: true; Layout.preferredHeight: 180
                                property var data: parent.modelData
                                onDataChanged: requestPaint()
                                onWidthChanged: requestPaint()
                                onHeightChanged: requestPaint()
                                onPaint: {
                                    var c=getContext("2d"); c.clearRect(0,0,width,height)
                                    var a=data.truth, b=data.prediction, n=a.length
                                    if(!n || width<90) return
                                    var labels=[], lo=Infinity, hi=-Infinity
                                    for(var i=0;i<n;i++) {
                                        if(data.classification) { if(labels.indexOf(a[i])<0) labels.push(a[i]); if(labels.indexOf(b[i])<0) labels.push(b[i]) }
                                        else {lo=Math.min(lo,a[i],b[i]);hi=Math.max(hi,a[i],b[i])}
                                    }
                                    if(data.classification){lo=0;hi=labels.length-1}
                                    var span=Math.max(1e-12,hi-lo), first=data.indices[0], last=data.indices[n-1]
                                    c.strokeStyle=win.edge;c.strokeRect(48,10,width-60,height-35)
                                    c.fillStyle=win.ink;c.font="10px sans-serif"
                                    c.fillText(data.classification?String(labels[labels.length-1]):hi.toPrecision(4),2,12)
                                    c.fillText(data.classification?String(labels[0]):lo.toPrecision(4),2,height-25)
                                    c.fillText(String(first),48,height-8);c.fillText(String(last),width-40,height-8)
                                    for(var j=0;j<2;j++) {
                                        var v=j===0?a:b;c.strokeStyle=j===0?"#16a34a":"#f59e0b";c.fillStyle=c.strokeStyle;c.beginPath()
                                        for(var k=0;k<n;k++) {var x=48+(data.indices[k]-first)*(width-60)/Math.max(1,last-first), y=10+(height-35)*(1-((data.classification?labels.indexOf(v[k]):v[k])-lo)/span); if(k===0)c.moveTo(x,y);else c.lineTo(x,y);c.fillRect(x-1,y-1,3,3)}
                                        if(!data.classification)c.stroke()
                                    }
                                }
                            }
                            Txt { text: t("Green: truth; amber: prediction; x: source row index", "Yeşil: gerçek; turuncu: tahmin; x: kaynak satır indeksi") }
                        }
                    }
                    Action { text: t("Export Arena predictions CSV", "Arena tahminlerini CSV aktar"); enabled: backend.cnnRanking.length>0 && win.workflow.cnn==="CURRENT" && !backend.prepBusy && !backend.scienceBusy && !backend.busy; onClicked: cnnExportStatus.text=backend.exportArenaCSV() }
                    Action { text: t("Export CNN JSON", "CNN JSON dışa aktar"); enabled: backend.cnnFolds.length>0 && win.workflow.cnn==="CURRENT" && !backend.prepBusy && !backend.scienceBusy && !backend.busy; onClicked: cnnExportStatus.text=backend.exportCNN() }
                    Txt { id: cnnExportStatus; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    TextArea { Layout.fillWidth: true; readOnly: true; wrapMode: TextEdit.Wrap; text: backend.cnnReport; color: win.ink; background: Rectangle { color: win.panel; radius: 8 } }
                }
            }
            ScrollView {
                id: scroll; visible: !win.overviewPage && !win.cnnPage && !win.sciencePage && !win.prepPage && !win.rolesPage && !win.modelPage; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                ColumnLayout {
                    width: scroll.availableWidth; spacing: 10
                    Item { Layout.preferredHeight: 4 }
                    RowLayout { Layout.fillWidth:true
                        Repeater { model:[t("Upload","Yükle"),t("Preview","Önizleme"),t("Schema","Şema"),t("Data Roles","Veri Rolleri")]
                            delegate: Action { required property int index; required property string modelData; objectName:"hubTab"+index; Layout.fillWidth:true; text:modelData; primary:win.hubTab===index; onClicked:win.openHub(index) }
                        }
                    }
                    Txt { text: t("WORKSPACE  /  DATA HUB","ÇALIŞMA ALANI  /  VERİ MERKEZİ"); color: muted; font.pixelSize: 12 }
                    RowLayout {
                        Layout.fillWidth: true
                        Txt { text: t("Data Hub","Veri Merkezi"); font.pixelSize: 30; font.bold: true; Layout.fillWidth: true }
                        Action { primary: true; text: t("＋ Import CSV","＋ CSV Yükle"); enabled: !backend.busy && !backend.scienceBusy && !backend.prepBusy; onClicked: backend.choose() }
                        Action { visible: backend.busy; text: t("Cancel","İptal"); onClicked: backend.cancel() }
                    }
                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 82; radius: 12; clip: true
                        color: win.dark ? "#10182e" : "#f5f7ff"
                        border.color: win.effects ? win.neon : win.edge
                        Canvas { antialiasing: true; smooth: true;
                            id: aurora
                            objectName: "auroraWave"
                            width: parent.width * 2; height: parent.height * 2; scale: 0.5; transformOrigin: Item.TopLeft; visible: win.effects
                            onWidthChanged: requestPaint()
                            onHeightChanged: requestPaint()
                            onVisibleChanged: if (visible) requestPaint()
                            Connections { target: win; function onDarkChanged() { aurora.requestPaint() } }
                            onPaint: {
                                var c = getContext("2d"); c.resetTransform(); c.clearRect(0,0,width,height); c.scale(2,2); var w=width/2; var h=height/2
                                for (var i=0; i<18; i++) {
                                    var g=c.createLinearGradient(0,0,w,0)
                                    g.addColorStop(0,"transparent"); g.addColorStop(0.35,win.dark?"#845dff":"#9671e8"); g.addColorStop(0.7,win.dark?"#19f9e5":"#20b9c5"); g.addColorStop(1,win.dark?"#ea70ff":"#c37de5")
                                    c.strokeStyle=g; c.globalAlpha=win.dark?0.30:0.19; c.lineWidth=2+i*0.5
                                    c.beginPath(); c.moveTo(w*0.20,h*0.9+i*2); c.bezierCurveTo(w*0.48,-h*0.7+i*3,w*0.67,h*1.5-i*3,w,h*0.15+i*2); c.stroke()
                                }
                            }
                        }
                        Column { anchors.left: parent.left; anchors.leftMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 5
                            Txt { text: "AURORA / RESEARCH STUDIO"; font.bold: true; color: win.neon }
                            Txt { text: win.effects ? t("Light waves enabled", "Işık dalgaları açık") : t("Light waves disabled", "Işık dalgaları kapalı"); color: win.muted; font.pixelSize: 12 }
                        }
                    }
                    Txt { text: t("Inspect dataset integrity before scientific modelling.","Bilimsel modelleme öncesi veri bütünlüğünü inceleyin."); color: muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Card {
                        Layout.fillWidth: true; Layout.preferredHeight: 36
                        DropArea { anchors.fill: parent; onDropped: function(drop) { if (drop.hasUrls && drop.urls.length === 1) backend.load(drop.urls[0]) } }
                        Txt { anchors.centerIn: parent; text: backend.busy ? t("Reading dataset…","Veri okunuyor…") : (cols.length ? t("Dataset loaded  ·  Drop another CSV here","Veri yüklendi  ·  Yeni CSV bırakın") : t("⇩  Drop a CSV or TSV file here","⇩  CSV veya TSV dosyasını buraya bırakın")); color: muted }
                    }
                    ProgressBar { Layout.fillWidth: true; visible: backend.busy; value: backend.progress/100 }
                    Txt { visible: backend.status.length > 0; text: backend.status; color: "#df9b72"; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    GridLayout {
                        Layout.fillWidth: true; visible:win.hubTab===0; columns: scroll.availableWidth < 760 ? 2 : 4; columnSpacing: 10; rowSpacing: 10
                        Repeater {
                            model: [[t("Records","Satır"),p.rows],[t("Columns","Sütun"),cols.length],[t("Missing cells","Eksik hücre"),(p.missing||[]).reduce(function(a,b){return a+b},0)],[t("Duplicates","Tekrar"),p.duplicates]]
                            delegate: Card {
                                required property var modelData; required property int index
                                Layout.fillWidth: true; Layout.preferredHeight: 112
                                border.color: hues[index]
                                RowLayout { anchors.fill: parent; anchors.margins: 10; spacing: 10
                                    Rectangle { Layout.preferredWidth: 48; Layout.preferredHeight: 48; radius: 24; color: win.dark ? "#23304b" : "#eef0fa"; border.color: hues[index]
                                        Image { smooth: true; mipmap: true; sourceSize.width: Math.ceil(width * 2); sourceSize.height: Math.ceil(height * 2); anchors.centerIn: parent; width: 30; height: 30; source: "icons/metric"+index+ (dark ? "d" : "l") +".svg" }
                                    }
                                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                                        Txt { text: modelData[0]; color: muted; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
                                        Txt { text: cols.length ? String(modelData[1]) : "—"; font.pixelSize: 30; font.bold: true; color: hues[index] }
                                        Txt { text: !cols.length ? "—" : index===0 ? t("Full dataset","Tüm veri") : index===1 ? t("Features","Özellik") : (100*modelData[1]/Math.max(1,index===2?p.rows*cols.length:p.rows)).toFixed(1)+"%"; color: hues[index]; font.pixelSize: 12 }
                                        Rectangle { Layout.fillWidth: true; height: 5; radius: 3; color: edge
                                            Rectangle { height: parent.height; radius: 3; color: hues[index]; width: parent.width*(cols.length ? [1-p.duplicates/Math.max(1,p.rows),numericCount/Math.max(1,cols.length),missingCount/Math.max(1,p.rows*cols.length),p.duplicates/Math.max(1,p.rows)][index] : 0) }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    GridLayout {
                        Layout.fillWidth: true; visible:win.hubTab===0; columns: scroll.availableWidth >= 760 ? 3 : 1; columnSpacing: 10; rowSpacing: 10
                        Repeater {
                            model: 2
                            delegate: Card {
                                required property int index
                                Layout.fillWidth: true; Layout.preferredHeight: 184; border.color: hues[index]
                                ColumnLayout { anchors.fill: parent; anchors.margins: 10; spacing: 4
                                    Txt { text: index===0 ? t("Cell completeness","Hücre doluluğu") : t("Column types","Sütun tipleri"); font.bold: true; font.pixelSize: 15 }
                                    RowLayout { Layout.fillWidth: true; Layout.fillHeight: true; spacing: 8
                                        Item { Layout.preferredWidth: 100; Layout.preferredHeight: 100
                                            Canvas { antialiasing: true; smooth: true; width: parent.width * 2; height: parent.height * 2; scale: 0.5; transformOrigin: Item.TopLeft
                                                property real ratio: index===0 ? completeness : numericCount/Math.max(1,cols.length)
                                                property color fill: hues[0]
                                                property color rest: index===0 ? hues[2] : hues[1]
                                                onWidthChanged: requestPaint()
                                                onHeightChanged: requestPaint()
                                                onRatioChanged: requestPaint()
                                                onFillChanged: requestPaint()
                                                onRestChanged: requestPaint()
                                                onPaint: { var c=getContext("2d"); c.resetTransform(); c.clearRect(0,0,width,height); c.scale(2,2); c.lineWidth=13; c.strokeStyle=cols.length?rest:edge; c.beginPath(); c.arc(50,50,41,0,Math.PI*2); c.stroke(); c.strokeStyle=fill; c.beginPath(); c.arc(50,50,41,-Math.PI/2,-Math.PI/2+ratio*Math.PI*2); c.stroke() }
                                            }
                                            Txt { anchors.centerIn: parent; text: !cols.length ? "—" : index===0 ? (100*completeness).toFixed(1)+"%" : String(cols.length); font.bold: true; font.pixelSize: 19 }
                                        }
                                        ColumnLayout { Layout.fillWidth: true
                                            Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12; color: hues[0]; text: index===0 ? t("Present: ","Dolu: ")+(cols.length?p.rows*cols.length-missingCount:"—") : t("Numeric: ","Sayısal: ")+numericCount }
                                            Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12; color: index===0?hues[2]:hues[1]; text: index===0?t("Missing: ","Eksik: ")+missingCount:t("Other: ","Diğer: ")+(cols.length-numericCount) }
                                            Txt { visible: index===0; Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12; color: muted; text: t("Record integrity: ","Kayıt bütünlüğü: ")+(cols.length?(100*(1-p.duplicates/Math.max(1,p.rows))).toFixed(1)+"%":"—") }
                                        }
                                    }
                                }
                            }
                        }
                        Card {
                            Layout.fillWidth: true; Layout.preferredHeight: 184; border.color: hues[0]
                            ColumnLayout { anchors.fill: parent; anchors.margins: 10; spacing: 5
                                Txt { text: t("Feature completeness","Sütun doluluk oranı"); font.bold: true; font.pixelSize: 15 }
                                ListView { Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: cols; spacing: 4
                                    ScrollBar.vertical: SlimBar {}
                                    delegate: RowLayout { required property string modelData; required property int index; width: ListView.view.width-8; height: 22
                                        Txt { text: modelData; Layout.preferredWidth: 75; elide: Text.ElideRight; font.pixelSize: 12 }
                                        Rectangle { Layout.fillWidth: true; height: 8; radius: 4; color: edge
                                            Rectangle { height: parent.height; radius: 4; width: parent.width*(1-(p.missing[index]||0)/Math.max(1,p.rows)); color: (p.missing[index]||0)>0?hues[2]:hues[0] }
                                        }
                                        Txt { text: (100*(1-(p.missing[index]||0)/Math.max(1,p.rows))).toFixed(1)+"%"; font.pixelSize: 12 }
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout { visible:win.hubTab===2; Layout.fillWidth:true
                        Txt { text:t("Schema","Şema"); font.bold:true }
                        Repeater { model:cols
                            delegate: Txt { required property int index; required property string modelData; Layout.fillWidth:true; wrapMode:Text.Wrap; text:modelData+" · "+(p.types||[])[index]+" · "+t("Missing: ","Eksik: ")+(p.missing||[])[index] }
                        }
                    }
                    Card {
                        visible:win.hubTab===1; Layout.fillWidth: true; Layout.preferredHeight: Math.max(340, Math.min(520, 340 + shown.length * 31))
                        ColumnLayout { anchors.fill: parent; anchors.margins: 14
                            Txt { text: t("Dataset Explorer · full data","Veri Gezgini · tüm veri")+"  ·  "+selection.total+" / "+(p.rows || 0); font.pixelSize: 17; font.bold: true }
                            RowLayout { Layout.fillWidth: true
                                TextField { id: searchBox; Layout.fillWidth: true; placeholderText: t("Search all records…","Tüm kayıtlarda ara…"); placeholderTextColor: muted; color: ink; onTextChanged: searchDelay.restart(); Timer { id: searchDelay; interval: 250; onTriggered: win.query = searchBox.text } background: Rectangle { color: bg; radius: 7; border.color: edge } }
                                Action { text: "‹"; enabled: page > 0; onClicked: page-- }
                                Txt { text: (page+1)+" / "+Math.max(1,Math.ceil(selection.total/pageSize)); font.pixelSize: 12 }
                                Action { text: "›"; enabled: (page+1)*pageSize < selection.total; onClicked: page++ }
                            }
                            RowLayout { Layout.fillWidth: true
                                ScienceCombo { id: qualityBox; Layout.fillWidth: true; model: [t("All rows","Tüm satırlar"),t("Missing cells","Eksik hücre"),t("Duplicate groups","Tekrar grupları")]; onCurrentIndexChanged: win.qualityFilter=currentIndex }
                                ScienceCombo { model: [25,50,100,250]; onActivated: { win.pageSize=Number(currentText); win.page=0 } }
                                Action { text: t("Copy page","Sayfayı kopyala"); enabled: cols.length>0; onClicked: { var lines=[cols].concat(shown); backend.copyText(lines.map(function(r){return r.map(function(v){return '"'+String(v).replace(/"/g,'""')+'"'}).join(',')}).join('\n')) } }
                            }
                            RowLayout { Layout.fillWidth: true
                                ScienceCombo { id: filterBox; Layout.preferredWidth: 145; model: [t("All columns","Tüm sütunlar")].concat(cols); onActivated: win.filterColumn = currentIndex - 1 }
                                TextField { id: filterText; Layout.fillWidth: true; enabled: filterColumn >= 0; placeholderText: t("Column contains…","Sütun içerir…"); color: ink; onTextChanged: win.filterTerm = text; background: Rectangle { color: bg; radius: 7; border.color: edge } }
                                Action { text: t("Statistics","İstatistik"); enabled: cols.length>0; onClicked: win.openScience(0) }
                                Action { text: t("Export CSV","CSV aktar"); enabled: cols.length>0; onClicked: backend.exportCsv(query, qualityFilter, sortColumn, ascending, filterColumn, filterTerm, secondary, secondaryAscending) }
                            }
                            Txt { visible: !cols.length; text: t("Your records will appear here.","Kayıtlarınız burada görünecek."); color: muted }
                            RowLayout { Layout.fillWidth: true
                                ScienceCombo { id: manage; Layout.fillWidth: true; model: cols }
                                Action { text: t("Hide/show","Gizle/göster"); enabled: manage.currentIndex>=0; onClicked: { var i=manage.currentIndex; if(i===pinnedColumn) pinnedColumn=-1; hiddenColumns=hiddenColumns.indexOf(i)<0?hiddenColumns.concat([i]):hiddenColumns.filter(function(v){return v!==i}) } }
                                Action { text: t("Pin","Sabitle"); enabled: manage.currentIndex>=0; onClicked: { var i=manage.currentIndex; hiddenColumns=hiddenColumns.filter(function(v){return v!==i}); pinnedColumn=pinnedColumn===i?-1:i } }
                                Action { text: "−"; onClicked: columnWidth=Math.max(80,columnWidth-20) }
                                Action { text: "+"; onClicked: columnWidth=Math.min(360,columnWidth+20) }
                            }
                            RowLayout { Layout.fillWidth: true
                                ScienceCombo { id: secondaryBox; Layout.fillWidth: true; model: [t("Secondary sort","İkincil sıralama")].concat(cols); onActivated: secondary=currentIndex-1 }
                                Action { text: secondaryAscending?"↑":"↓"; onClicked: secondaryAscending=!secondaryAscending }
                                Action { text: t("Reset","Sıfırla"); onClicked: { searchBox.clear(); query=""; filterText.clear(); filterBox.currentIndex=0; filterColumn=-1; qualityBox.currentIndex=0; qualityFilter=0; secondaryBox.currentIndex=0; secondary=-1; sortColumn=-1; page=0 } }
                                Action { text: t("Copy selection","Seçimi kopyala"); enabled: selectedRow>=0; onClicked: { var r=shown[selectedRow]; backend.copyText(selectedColumn<0?r.map(function(v){return '"'+String(v).replace(/"/g,'""')+'"'}).join(','):String(r[selectedColumn])) } }
                            }
                            RowLayout { Layout.fillWidth: true; spacing: 0
                                Rectangle { width: 48; height: 32; color: edge; Txt { anchors.centerIn: parent; text: "#" } }
                                Rectangle { visible: pinnedColumn>=0; width: columnWidth; height: 32; color: edge; Txt { anchors.fill: parent; text: "◆ "+(cols[pinnedColumn]||""); elide: Text.ElideRight } }
                                Item { Layout.fillWidth: true; height: 32; clip: true
                                    Row { x: -horizontal.contentX
                                        Repeater { model: visibleColumns; delegate: Rectangle { required property int modelData; width: columnWidth; height: 32; color: edge
                                            Txt { anchors.fill: parent; anchors.margins: 5; text: ((p.types||[])[modelData]==="numeric"?"# ":"Aa ")+cols[modelData]+(sortColumn===modelData?(ascending?" ↑":" ↓"):" ↕"); elide: Text.ElideRight; font.pixelSize: 12 }
                                            MouseArea { anchors.fill: parent; onClicked: { if(sortColumn===modelData) ascending=!ascending; else {sortColumn=modelData; ascending=true} } }
                                        } }
                                    }
                                }
                            }
                            ListView { id: tableRows; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: shown; reuseItems: true
                                ScrollBar.vertical: SlimBar {}
                                delegate: Row { id: record; required property var modelData; required property int index; width: tableRows.width; height: 31
                                    Rectangle { width: 48; height: 31; color: selectedRow===record.index?accent:edge; Txt { anchors.centerIn: parent; text: page*pageSize+record.index+1; font.pixelSize: 12 } MouseArea { anchors.fill: parent; onClicked: {selectedRow=record.index; selectedColumn=-1} } }
                                    Rectangle { visible: pinnedColumn>=0; width: columnWidth; height: 31; color: panel; Txt { anchors.fill: parent; anchors.margins: 5; text: String(record.modelData[pinnedColumn]||""); elide: Text.ElideRight; font.pixelSize: 12 } MouseArea { anchors.fill: parent; onClicked: {selectedRow=record.index; selectedColumn=pinnedColumn} } }
                                    Item { width: Math.max(0,record.width-48-(pinnedColumn>=0?columnWidth:0)); height: 31; clip: true
                                        Row { x: -horizontal.contentX
                                            Repeater { model: visibleColumns; delegate: Rectangle { required property int modelData; width: columnWidth; height: 31; color: selectedRow===record.index&&(selectedColumn===modelData||selectedColumn<0)?(dark?"#244e60":"#c3e9eb"):String(record.modelData[modelData]).trim()===""?(dark?"#493522":"#fff0d9"):(selection.duplicates||[])[record.index]?(dark?"#3c294e":"#f0defa"):(record.index%2?bg:panel)
                                                Txt { anchors.fill: parent; anchors.margins: 5; text: String(record.modelData[modelData]).trim()===""?"—":String(record.modelData[modelData]); elide: Text.ElideRight; font.pixelSize: 12 }
                                                MouseArea { anchors.fill: parent; onClicked: {selectedRow=record.index; selectedColumn=modelData} }
                                            } }
                                        }
                                    }
                                }
                            }
                            Flickable { id: horizontal; Layout.fillWidth: true; Layout.preferredHeight: 14; contentWidth: Math.max(width,visibleColumns.length*columnWidth+48+(pinnedColumn>=0?columnWidth:0)); contentHeight: height; clip: true; ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOn } }

                        }
                    }
                }
            }
            ScrollView {
                id: sciencePane
                onVisibleChanged: if (visible && contentItem) contentItem.contentY=0
                objectName: "sciencePane"
                visible: win.sciencePage
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                readonly property string configSignature: JSON.stringify([win.p.sha256||"",statA.currentIndex,statB.currentIndex])
                onConfigSignatureChanged: {
                    win.syncWorkflow("science",configSignature)
                    win.syncWorkflow("analysis_preview",configSignature)
                }
                readonly property string activeChannel: backend.approvedProtocolId ? "science" : "analysis_preview"
                readonly property bool canCalculate: cols.length>0 && !backend.busy && !backend.scienceBusy && !backend.prepBusy && (activeChannel==="science" || backend.analysisPreviewEnabled)
                property var d: activeChannel==="science" ? backend.science : backend.analysisPreview
                onActiveChannelChanged: Qt.callLater(function(){sciencePane.autoCalculate()})
                onCanCalculateChanged: if(canCalculate) Qt.callLater(function(){sciencePane.autoCalculate()})
                function autoCalculate() {
                    if (win.sciencePage && canCalculate && win.workflow[activeChannel] !== "FAILED" && (!d.column || win.workflow[activeChannel] === "STALE")) calculate()
                }
                property var s: d.statistics || ({})
                property var charts: d.charts || ({})
                property string feedback: ""
                function calculate() {
                    feedback = ""
                    if (!canCalculate) return
                    win.syncWorkflow(activeChannel,configSignature)
                    if(activeChannel==="science") backend.analyze(Math.max(0,statA.currentIndex),Math.max(0,statB.currentIndex))
                    else backend.analyzePreview(Math.max(0,statA.currentIndex),Math.max(0,statB.currentIndex))
                }
                function copyReport() {
                    feedback=(activeChannel==="science"?backend.copyScientificReport(win.turkish):backend.copyPreviewAnalysisReport(win.turkish))?t("✓ Report copied to clipboard","✓ Rapor panoya kopyalandı"):t("Copy failed — calculate first","Kopyalanamadı — önce hesaplayın")
                    feedbackTimer.restart()
                }
                Timer { id: feedbackTimer; interval: 5000; onTriggered: sciencePane.feedback="" }
                ColumnLayout {
                    width: sciencePane.availableWidth; spacing: 10
                    Item { height: 4 }
                    Txt { text: t("WORKSPACE  /  DATA ANALYSIS","ÇALIŞMA ALANI  /  VERİ ANALİZİ"); color: muted; font.pixelSize: 12 }
                    RowLayout {
                        Layout.fillWidth: true
                        Txt { text: t("Scientific statistics","Bilimsel istatistik"); font.pixelSize: 28; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                        Action { text: t("‹ Data Hub","‹ Veri Merkezi"); onClicked: win.sciencePage=false }
                    }
                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 64; radius: 12; clip: true
                        color: win.dark ? "#10182e" : "#f5f7ff"
                        border.color: win.effects ? win.neon : win.edge
                        Canvas { antialiasing: true; smooth: true;
                            id: scienceAurora
                            objectName: "scienceAuroraWave"
                            width: parent.width * 2; height: parent.height * 2; scale: 0.5; transformOrigin: Item.TopLeft; visible: win.effects
                            onWidthChanged: requestPaint()
                            onHeightChanged: requestPaint()
                            onVisibleChanged: if (visible) requestPaint()
                            Connections { target: win; function onDarkChanged() { scienceAurora.requestPaint() } }
                            onPaint: {
                                var c = getContext("2d"); c.resetTransform(); c.clearRect(0,0,width,height); c.scale(2,2); var w=width/2; var h=height/2
                                for (var i=0; i<18; i++) {
                                    var g=c.createLinearGradient(0,0,w,0)
                                    g.addColorStop(0,"transparent"); g.addColorStop(0.35,win.dark?"#845dff":"#9671e8"); g.addColorStop(0.7,win.dark?"#19f9e5":"#20b9c5"); g.addColorStop(1,win.dark?"#ea70ff":"#c37de5")
                                    c.strokeStyle=g; c.globalAlpha=win.dark?0.30:0.19; c.lineWidth=2+i*0.5
                                    c.beginPath(); c.moveTo(w*0.20,h*0.9+i*2); c.bezierCurveTo(w*0.48,-h*0.7+i*3,w*0.67,h*1.5-i*3,w,h*0.15+i*2); c.stroke()
                                }
                            }
                        }
                        Column { anchors.left: parent.left; anchors.leftMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 5
                            Txt { text: "AURORA / SCIENTIFIC WORKSPACE"; font.bold: true; color: win.neon }
                            Txt { text: win.effects ? t("Light waves enabled", "Işık dalgaları açık") : t("Light waves disabled", "Işık dalgaları kapalı"); color: win.muted; font.pixelSize: 12 }
                        }
                    }
                    Txt { Layout.fillWidth: true; text: backend.filename || t("Import a CSV in Data Hub first","Önce Veri Merkezi'nden CSV yükleyin"); color: accent; elide: Text.ElideMiddle }
                    Card {
                        Layout.fillWidth: true; implicitHeight: selectors.implicitHeight+24; border.color: accent
                        ColumnLayout { id: selectors; anchors.fill: parent; anchors.margins: 12
                            Txt { text: sciencePane.activeChannel==="science" ? t("Training-only analysis · approved protocol","Yalnızca eğitim analizi · onaylı protokol") : (win.workflow.prep==="CURRENT" ? t("Training-only preview · validation approval pending","Yalnız eğitim önizlemesi · doğrulama onayı bekleniyor") : (backend.analysisPreviewEnabled ? t("Exploratory analysis · full dataset · not independent evaluation","Keşifsel analiz · tüm veri · bağımsız değerlendirme değildir") : t("Publish roles or refresh the current split first","Önce veri rollerini onaylayın veya güncel veri ayrımını yenileyin"))); color: accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            RowLayout { Layout.fillWidth: true
                                ColumnLayout { Layout.fillWidth: true; Txt { text: t("Variable A","Değişken A"); color: muted } ScienceCombo { id: statA; objectName: "scienceVariableA"; model: cols; Layout.fillWidth: true; Layout.preferredWidth: 150; enabled: !backend.scienceBusy; currentIndex: { var types=p.types||[]; var first=types.indexOf("numeric"); return first>=0?first:0 } } }
                                ColumnLayout { Layout.fillWidth: true; Txt { text: t("Variable B","Değişken B"); color: muted } ScienceCombo { id: statB; objectName: "scienceVariableB"; model: cols; Layout.fillWidth: true; Layout.preferredWidth: 150; enabled: !backend.scienceBusy; currentIndex: { var types=p.types||[]; var first=types.indexOf("numeric"); var second=types.indexOf("numeric",first+1); return second>=0?second:cols.length>1?1:0 } } }
                                Action { objectName: "continuePreprocessing"; text: t("Continue to Preprocessing","Ön İşlemeye Geç"); primary: true; enabled: prepPane.rolesValid() && prepPane.selectionValid() && !!sciencePane.d.column && win.workflow[sciencePane.activeChannel]==="CURRENT" && sciencePane.canCalculate; onClicked: { win.sciencePage=false; win.prepPage=true; prepPane.tab=0; if(prepPane.contentItem)prepPane.contentItem.contentY=0 } }
                                Action { objectName: "runScience"; text: backend.scienceBusy?t("Working…","Hesaplanıyor…"):t("Calculate","Hesapla"); primary: true; enabled: sciencePane.canCalculate; onClicked: sciencePane.calculate() }
                            }
                            RowLayout { Layout.fillWidth: true
                                Action { objectName: "copyScienceReport"; text: t("Copy scientific report","Bilimsel raporu kopyala"); enabled: !!sciencePane.d.column&&win.workflow[sciencePane.activeChannel]==="CURRENT"&&!backend.scienceBusy&&!backend.busy&&!backend.prepBusy; onClicked: sciencePane.copyReport() }
                                Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: sciencePane.feedback; color: accent }
                            }
                            Txt { visible: !!sciencePane.d.column; Layout.fillWidth: true; wrapMode: Text.Wrap; text: t("Results for: ","Hesaplanan: ")+(sciencePane.d.column||"")+" / "+(sciencePane.d.comparison||""); color: muted }
                            Txt{visible:win.workflow[sciencePane.activeChannel]==="STALE";Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Previous analysis — recalculate for selected variables before export.","Önceki analiz — aktarmadan önce seçili değişkenleri yeniden hesaplayın.")}
                            Txt { visible: backend.scienceError!==""; text: backend.scienceError; color: hues[2]; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            ProgressBar { visible: backend.scienceBusy; indeterminate: true; Layout.fillWidth: true }
                        }
                    }
                    GridLayout {
                        Layout.fillWidth: true; columns: sciencePane.availableWidth>=1120?8:sciencePane.availableWidth>=750?4:2; columnSpacing: 6; rowSpacing: 6
                        Repeater {
                            model: [t("Overview","Genel bakış"),t("Descriptive","Betimsel"),t("Distributions","Dağılımlar"),t("Correlation","Korelasyon"),t("Outliers","Aykırı değer"),t("Quality","Veri kalitesi"),t("Smart Advisor","Akıllı Danışman"),t("Report","Rapor"),t("Advanced analysis","Gelişmiş analiz")]
                            delegate: Action { required property string modelData; required property int index; Layout.fillWidth: true; text: modelData; primary: win.scienceTab===index; onClicked: win.scienceTab=index }
                        }
                    }
                    ColumnLayout {
                        visible: win.scienceTab===8; Layout.fillWidth: true
                        property string resultText: ""
                        property var reportData: { try { return JSON.parse(resultText) } catch(e) { return {} } }
                        property var chartData: { try { return JSON.parse(resultText).charts || [] } catch(e) { return [] } }
                        id: advancedPane
                        Connections { target: backend; function onAdvancedResult(result) { advancedPane.resultText=result } }
                        Connections { target: backend; function onWorkflowChanged() { advancedPane.resultText="" } }
                        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: t("Training partition only. Approve a validation protocol first. Select variables A and B above.","Yalnız eğitim bölümü. Önce doğrulama protokolünü onaylayın. Yukarıdan A ve B değişkenlerini seçin.") }
                        ScienceCombo { id: advancedMethod; Layout.fillWidth: true; model: ["quality","normality","outliers","vif","numeric","categorical","inference","target_regression","target_classification","time","cross_correlation","pca","tsne","umap","leakage"]; onCurrentIndexChanged: advancedPane.resultText="" }
                        Action { text: t("Run advanced analysis","Gelişmiş analizi çalıştır"); enabled: !backend.scienceBusy && !!backend.approvedProtocolId; onClicked: { advancedPane.resultText=""; backend.analyzeAdvanced(advancedMethod.currentText,statA.currentIndex,statB.currentIndex) } }
                        Action { text: t("Copy JSON result","JSON sonucu kopyala"); enabled: advancedPane.resultText!=="" && !backend.scienceBusy; onClicked: backend.copyText(advancedPane.resultText) }
                        Action { text: t("Copy scientific report","Bilimsel raporu kopyala"); enabled: !!advancedPane.reportData.reports && !backend.scienceBusy; onClicked: backend.copyText(t(advancedPane.reportData.reports.en,advancedPane.reportData.reports.tr)) }
                        Repeater {
                            model: advancedPane.reportData.advisor || []
                            delegate: Txt { required property var modelData; Layout.fillWidth: true; wrapMode: Text.Wrap; text: "["+modelData.severity+"] "+t(modelData.en,modelData.tr) }
                        }
                        Repeater {
                            model: advancedPane.chartData
                            delegate: Plot {
                                required property var modelData
                                heading: t(modelData.title,modelData.tr)
                                subtitle: t("Training only • displayed / total: ","Yalnız eğitim • gösterilen / toplam: ")+modelData.points.length+" / "+modelData.total
                                kind: modelData.kind; points: modelData.points
                                xLabel: modelData.x; yLabel: modelData.y
                                categoryUnit: modelData.y || t("Count","Adet")
                            }
                        }
                        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: advancedPane.resultText.length>12000 ? advancedPane.resultText.slice(0,12000)+"…" : advancedPane.resultText; font.pixelSize: 12 }
                    }
                    Txt { visible: !sciencePane.d.column; Layout.fillWidth: true; wrapMode: Text.Wrap; text: backend.scienceBusy?t("Analyzing current scope…","Güncel kapsam analiz ediliyor…"):t("Choose variables and calculate to view results.","Sonuçları görmek için değişken seçip hesaplayın."); color: muted }
                    ColumnLayout {
                        Layout.fillWidth: true; visible: !!sciencePane.d.column
                        GridLayout {
                            Layout.fillWidth: true; visible: win.scienceTab===0 || win.scienceTab===1 || win.scienceTab===4 || win.scienceTab===5 || win.scienceTab===3
                            columns: sciencePane.availableWidth>=660?4:2
                            Repeater {
                                model: win.scienceTab===0?[[t("Rows","Satır"),sciencePane.d.rows],[t("Numeric","Sayısal"),sciencePane.d.numericColumns],[t("Missing cells","Eksik hücre"),sciencePane.d.missing],[t("Duplicate rows","Tekrar satır"),sciencePane.d.duplicates]]:
                                    win.scienceTab===1?[[t("Mean","Ortalama"),sciencePane.s.mean],[t("Median","Medyan"),sciencePane.s.median],[t("Std. dev.","Std. sapma"),sciencePane.s.std],[t("Finite n","Sonlu n"),sciencePane.s.finite]]:
                                    win.scienceTab===4?[[t("IQR flags","IQR işareti"),sciencePane.s.iqr_outliers],[t("|Z| > 3","|Z| > 3"),sciencePane.s.z_outliers],[t("IQR","IQR"),sciencePane.s.iqr],[t("Finite n","Sonlu n"),sciencePane.s.finite]]:
                                    win.scienceTab===3?[[ "Pearson r",(sciencePane.d.correlation||{}).pearson],["Spearman ρ",(sciencePane.d.correlation||{}).spearman],[t("Pairwise n","İkili n"),(sciencePane.d.correlation||{}).n],[t("Matrix variables","Matris değişkeni"),(sciencePane.d.matrixLabels||[]).length]]:
                                    [[t("Missing","Eksik"),sciencePane.d.missing],[t("Duplicates","Tekrar"),sciencePane.d.duplicates],[t("Invalid A","Geçersiz A"),sciencePane.s.invalid],[t("Distinct A","Benzersiz A"),sciencePane.s.distinct]]
                                delegate: Card {
                                    required property var modelData; required property int index
                                    Layout.fillWidth: true; Layout.preferredHeight: 88; border.color: hues[index]
                                    ColumnLayout { anchors.fill: parent; anchors.margins: 10
                                        Txt { text: modelData[0]; color: muted; Layout.fillWidth: true; elide: Text.ElideRight }
                                        Txt { text: fmt(modelData[1]); color: hues[index]; font.bold: true; font.pixelSize: 23; Layout.fillWidth: true; elide: Text.ElideRight }
                                    }
                                }
                            }
                        }
                        GridLayout {
                            Layout.fillWidth: true; columns: sciencePane.availableWidth>=700?2:1; visible: [0,1,2].indexOf(win.scienceTab)>=0
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Histogram","Histogram"); subtitle: t("Bin counts in current scope","Güncel kapsamdaki aralık frekansları"); points: sciencePane.charts.hist || []; histEnd: (sciencePane.d.chartMeta||{}).hist_end || 0; histConstant: !!(sciencePane.d.chartMeta||{}).hist_constant; xLabel: sciencePane.d.column||""; yLabel: t("Count","Adet") }
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Five-number summary","Beş sayı özeti"); subtitle: t("Min / Q1 / median / Q3 / max","Min / Q1 / medyan / Q3 / maks"); kind: "box"; points: sciencePane.charts.box || [] }
                            Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===2; heading: t("Kernel density estimate","Çekirdek yoğunluk tahmini"); subtitle: t("Gaussian kernel · Silverman normal-reference bandwidth","Gauss çekirdeği · Silverman normal referans bant genişliği"); kind: "line"; points: sciencePane.charts.kde || []; xLabel: sciencePane.d.column||""; yLabel: t("Density","Yoğunluk") }
                            Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===2; heading: "ECDF"; subtitle: t("Empirical cumulative probability • max 500 points","Ampirik birikimli olasılık • en çok 500 nokta"); kind: "ecdf"; yLabel: t("Probability","Olasılık"); points: sciencePane.charts.ecdf || []; xLabel: sciencePane.d.column||"" }
                            Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===2; heading: "Normal Q–Q"; subtitle: t("Theoretical vs observed quantiles • max 500 points","Teorik ve gözlenen çeyrekler • en çok 500 nokta"); kind: "qq"; reference: (sciencePane.d.chartMeta||{}).qq_reference||[]; yLabel: sciencePane.d.column||""; points: sciencePane.charts.qq || []; xLabel: t("Normal quantile","Normal kantil") }
                            Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===2 || !sciencePane.s.finite; heading: t("Top 12 observed values","En sık 12 gözlenen değer"); kind: "category"; points: sciencePane.charts.categories||[]; yLabel: t("Count","Adet") }
                        }
                        Card {
                            Layout.fillWidth: true; visible: win.scienceTab===1
                            implicitHeight: statGrid.implicitHeight+24
                            GridLayout { id: statGrid; anchors.fill: parent; anchors.margins: 12; columns: sciencePane.availableWidth>650?4:2
                                Repeater { model: [["n",sciencePane.s.finite],[t("Missing","Eksik"),sciencePane.s.missing],[t("Invalid","Geçersiz"),sciencePane.s.invalid],["Min",sciencePane.s.minimum],["Max",sciencePane.s.maximum],["Q1",sciencePane.s.q1],["Q3",sciencePane.s.q3],["IQR",sciencePane.s.iqr],[t("Variance (n−1)","Varyans (n−1)"),sciencePane.s.variance],[t("Skewness","Çarpıklık"),sciencePane.s.skewness],[t("Excess kurtosis","Fazlalık basıklığı"),sciencePane.s.excess_kurtosis],[t("Modes (max 20)","Mod (en çok 20)"),sciencePane.s.modes]]
                                    delegate: ColumnLayout { required property var modelData; Layout.fillWidth: true; Layout.preferredWidth: 120
                                        Txt { text: modelData[0]; color: muted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        Txt { text: fmt(modelData[1]); font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                    }
                                }
                            }
                        }
                        GridLayout {
                            Layout.fillWidth: true; columns: sciencePane.availableWidth>=700?2:1; visible: win.scienceTab===3
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Scatter plot","Saçılım grafiği"); kind: "scatter"; reference: (sciencePane.d.chartMeta||{}).ols_reference||[]; subtitle: t("Paired finite observations • max 500 points","İkili sonlu gözlemler • en çok 500 nokta"); points: sciencePane.charts.scatter||[]; xLabel: sciencePane.d.column||""; yLabel: sciencePane.d.comparison||"" }
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Pearson heatmap","Pearson ısı haritası"); kind: "heat"; subtitle: t("Up to 6 numeric variables: ","En çok 6 sayısal değişken: ")+(sciencePane.d.matrixLabels||[]).join(" · "); points: sciencePane.d.matrix||[]; labels: sciencePane.d.matrixLabels||[] }
                        }
                        Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===4; heading: t("IQR outlier screening","IQR aykırı değer taraması"); subtitle: t("Sorted observations • amber = IQR flag • max 500 points","Sıralı gözlemler • turuncu = IQR işareti • en çok 500 nokta"); kind: "outlier"; limits: (sciencePane.d.chartMeta||{}).iqr_limits||[]; yLabel: sciencePane.d.column||""; points: sciencePane.charts.outliers||[]; xLabel: t("Sorted observation index","Sıralı gözlem indeksi") }
                        Plot {sourceChannel:sciencePane.activeChannel; visible: win.scienceTab===4; heading: t("Five-number summary","Beş sayı özeti"); subtitle: "Min / Q1 / Med / Q3 / Max"; kind: "box"; points: sciencePane.charts.box||[] }
                        ColumnLayout {
                            Layout.fillWidth: true; visible: win.scienceTab===5 || win.scienceTab===6

                            Card {
                                visible: win.scienceTab===5; Layout.fillWidth: true; implicitHeight: Math.min(360,60+(sciencePane.d.quality||[]).length*38)
                                ColumnLayout { anchors.fill: parent; anchors.margins: 12
                                    Txt { text: t("Missing / non-finite per column","Sütun bazında eksik / sonlu olmayan"); font.bold: true }
                                    ListView { Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: sciencePane.d.quality||[]; ScrollBar.vertical: SlimBar {}
                                        delegate: RowLayout { required property var modelData; width: ListView.view.width-10; height: 34
                                            Txt { Layout.preferredWidth: 110; elide: Text.ElideRight; text: modelData[0] }
                                            Rectangle { Layout.fillWidth: true; height: 8; radius: 4; color: edge
                                                Rectangle { width: parent.width*(modelData[1]+modelData[2])/Math.max(1,sciencePane.d.rows); height: 8; radius: 4; color: hues[2] }
                                            }
                                            Txt { text: modelData[1]+" / "+modelData[2]; color: muted }
                                        }
                                    }
                                }
                            }
                            Repeater {
                                model: win.scienceTab===6?sciencePane.d.advice||[]:[]
                                delegate: Card { required property var modelData; Layout.fillWidth: true; implicitHeight: adviceContent.implicitHeight+28; border.color: hues[2]
                                    ColumnLayout { id: adviceContent; anchors.fill: parent; anchors.margins: 14
                                        Txt { text: modelData[win.turkish?1:0]; color: hues[2]; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        Txt { text: modelData[win.turkish?3:2]; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                    }
                                }
                            }
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Quality indicators","Kalite göstergeleri"); subtitle: t("Counts (different units: cells / rows / selected column flags)","Adet (farklı birimler: hücre / satır / seçili sütun işareti)"); kind: "category"; points: [[t("Missing","Eksik"),sciencePane.d.missing||0],[t("Duplicates","Tekrar"),sciencePane.d.duplicates||0],[t("Invalid A","Geçersiz A"),sciencePane.s.invalid||0],[t("IQR","IQR"),sciencePane.s.iqr_outliers||0]] }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; visible: win.scienceTab===7
                            Plot {sourceChannel:sciencePane.activeChannel; heading: t("Report summary","Rapor özeti"); subtitle: t("Counts in current scope","Güncel kapsam sayımları"); kind: "category"; points: [[t("Finite A","Sonlu A"),sciencePane.s.finite||0],[t("Missing A","Eksik A"),sciencePane.s.missing||0],[t("Invalid A","Geçersiz A"),sciencePane.s.invalid||0]] }
                            Card { Layout.fillWidth: true; implicitHeight: reportBody.implicitHeight+24
                                ColumnLayout { id: reportBody; anchors.fill: parent; anchors.margins: 12
                                    Action { text: t("Copy full report","Tam raporu kopyala"); primary: true;enabled:win.workflow[sciencePane.activeChannel]==="CURRENT"&&!backend.scienceBusy&&!backend.busy&&!backend.prepBusy; onClicked: sciencePane.copyReport() }
                                    Txt { text: sciencePane.feedback; color: accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                    TextEdit { objectName: "scienceReportText"; Layout.fillWidth: true; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; color: win.ink; font.pixelSize: 13
                                        text: { var revision=sciencePane.d; return sciencePane.activeChannel==="science"?backend.reportText(win.turkish):backend.previewAnalysisReport(win.turkish) }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            ScrollView {
                id: prepPane
                onVisibleChanged: if (visible && contentItem) contentItem.contentY=0
                objectName: "preprocessingPane"
                visible: win.prepPage || win.rolesPage
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                property int tab: 0
                property int page: 0
                property string partition: "train"
                property bool before: false
                readonly property bool dirty: win.workflow.prep!=="CURRENT"
                property var scientificReceipt: ({})
                property var auditAssessment: ({})
                property string auditFeedback: ""
                property string auditBasis: JSON.stringify([backend.approvedProtocolId,backend.pipelineStatus,configSignature,validationSignature,win.workflow.prep,win.workflow.validation])
                onAuditBasisChanged: { auditAssessment=({});auditFeedback="";if(auditReason)auditReason.text="" }

                onDirtyChanged: if(dirty) scientificReceipt=({})
                Connections { target: backend; function onWorkflowChanged(){prepPane.scientificReceipt=({})} }

                readonly property string configSignature: JSON.stringify([win.p.sha256||"",draft()])
                readonly property string validationSignature: JSON.stringify([cvMode.currentIndex,cvK.currentIndex,cvGap.currentIndex,cvTime.currentIndex,seedBox.text])
                onConfigSignatureChanged: {win.syncWorkflow("prep",configSignature);if(testConfirm&&!win.localeSwitching)testConfirm.checked=false}
                onValidationSignatureChanged: win.syncWorkflow("validation",validationSignature)
                // Raw roles are independent of fitted pipeline drop operations.
                readonly property var rawFeatureIndices: { var target=targetBox.currentIndex-1, group=groupBox.currentIndex-1, stamp=timestampBox.currentIndex-1, ident=identifierColumn, excluded=excludedFeatures; return cols.map(function(c,i){return i}).filter(function(i){return i!==target&&i!==group&&i!==stamp&&i!==ident&&excluded.indexOf(i)<0}) }
                readonly property string roleSignature: JSON.stringify([win.p.sha256||"",targetBox.currentIndex-1,rawFeatureIndices,timestampBox.currentIndex-1,groupBox.currentIndex-1,identifierColumn])
                function publishRoles() {
                    if(win.workflowReady&&!win.localeSwitching)backend.publishDataRoles(win.p.sha256||"",targetBox.currentIndex-1,rawFeatureIndices,timestampBox.currentIndex-1,groupBox.currentIndex-1,identifierColumn)
                }
                onRoleSignatureChanged: publishRoles()
                property int multiRoleRevision: 0
                property string feedback: ""
                property string fingerprint: ""
                property var steps: []
                property var excludedFeatures: []
                property int identifierColumn: -1
                property int studioPage: 0
                readonly property var studioSources: (summary.source_output_lineage||[]).filter(function(l){return ["predictor","excluded","timestamp"].indexOf(l.role)>=0})
                readonly property var studioSelected: studioSources[studioSource.currentIndex]||{}
                readonly property var studioOutputs: (studioSelected.primary_outputs||[]).concat(studioSelected.derived_outputs||[])
                readonly property var studioResult: {
                    var rev=summary, busy=backend.busy||backend.prepBusy||backend.scienceBusy||backend.modelBusy||backend.comparisonBusy||backend.cnnBusy
                    if(tab!==2||dirty||busy||studioSelected.source_index===undefined)return {}
                    var output=studioOutputs[studioOutput.currentIndex]||""
                    if(studioOutputs.length&&!output)return {}
                    return backend.studioComparison(studioSelected.source_index,output,["all","changed","missing","unchanged"][studioFilter.currentIndex]||"all",studioPage)
                }
                function methodFamily(key) {
                    if(key.indexOf("ts_")===0||["ffill","bfill","interpolate"].indexOf(key)>=0)return 5
                    if(["mean","median","mode","knn","constant","missing_indicator","iterative"].indexOf(key)>=0)return 1
                    if(["winsorize","clip_mad","clip_zscore","clip_iqr","clip_z"].indexOf(key)>=0)return 2
                    if(["ordinal","onehot","frequency","count","target_encoding"].indexOf(key)>=0)return 4
                    if(key==="drop")return 6
                    return 3
                }
                readonly property var visibleMethods: methods.filter(function(m){
                    var q=methodSearch.text.trim().toLowerCase()
                    return (methodFamilyBox.currentIndex===0||methodFamily(m[0])===methodFamilyBox.currentIndex)&&(!q||m[0].toLowerCase().indexOf(q)>=0||m[1].toLowerCase().indexOf(q)>=0)
                })
                onVisibleMethodsChanged: if(methodBox)methodBox.currentIndex=visibleMethods.length?0:-1
                function parameterText(step) {
                    var a=[];Object.keys(step).forEach(function(k){if(k!=="column"&&k!=="method")a.push(k+"="+JSON.stringify(step[k]))});return a.join(" · ")
                }
                readonly property string workflowMode: ["automatic","smart_guided","expert"][imputationMode.currentIndex]||"smart_guided"
                readonly property var modeReport: summary.mode_report||{}
                function modeReason(code) {
                    var reasons={
                        numeric_missing:[t("Median: occasional missing numeric values","Medyan: seyrek eksik sayısal değerler")],
                        categorical_missing_unknown:[t("One-hot with missing and unseen indicators","Eksik ve bilinmeyen göstergeli one-hot")],
                        scale_model_dependent:[t("Scaling depends on the chosen estimator","Ölçekleme seçilen modele bağlıdır")],
                        outlier_domain_review:[t("IQR flags: confirm domain meaning before clipping","IQR işaretleri: kırpmadan önce alan bilgisini doğrulayın")],
                        target_copy:[t("Exact target copy — exclude or review","Hedefin birebir kopyası — çıkarın veya inceleyin")],
                        unsafe_or_sparse:[t("Sparse, mixed or invalid values — manual review","Seyrek, karışık veya geçersiz değerler — manuel inceleme")],
                        temporal_missing:[t("Choose causal treatment; no automatic imputation in time series","Nedensel yöntem seçin; zaman serisinde otomatik doldurma yok")],
                        constant_feature:[t("Constant feature — review, no automatic deletion","Sabit özellik — inceleyin, otomatik silme yok")],
                        category_budget_or_identifier:[t("Category count / budget / identifier risk","Kategori sayısı / bütçe / kimlik riski")]
                    }
                    return reasons[code]?reasons[code][0]:code
                }
                function applyModeAdvice(ids) {
                    var result=backend.stagePreprocessingAdvice(workflowMode,ids)
                    if(result.error){feedback=result.error;return}
                    steps=result.steps;markDirty();tab=1
                    feedback=t("Draft staged; review and run before approval.","Taslak oluşturuldu; onaydan önce inceleyip çalıştırın.")
                }
                function eligibleFeature(i) { return i!==identifierColumn && i!==targetBox.currentIndex-1 && i!==groupBox.currentIndex-1 && i!==timestampBox.currentIndex-1 }
                function featureRole(i) { if(i===targetBox.currentIndex-1)return t("Target (y)","Hedef (y)"); if(i===groupBox.currentIndex-1)return t("Group","Grup"); if(i===timestampBox.currentIndex-1)return t("Timestamp","Zaman"); if(i===identifierColumn)return t("Identifier (excluded)","Kimlik (hariç)"); return eligibleFeature(i)&&excludedFeatures.indexOf(i)<0&&!steps.some(function(s){return s.column===i&&s.method==="drop"})?t("Predictor (X)","Girdi (X)"):t("Excluded","Hariç") }
                function selectedFeatures() { return cols.filter(function(c,i){return eligibleFeature(i)&&excludedFeatures.indexOf(i)<0&&!steps.some(function(s){return s.column===i&&s.method==="drop"})}) }
                function effectiveExcluded() {
                    var a=excludedFeatures.filter(function(i){return eligibleFeature(i)&&!steps.some(function(s){return s.column===i&&s.method==="drop"})})
                    if(identifierColumn>=0)a.push(identifierColumn)
                    if(timestampBox.currentIndex>0&&modeBox.currentIndex!==3&&!steps.some(function(s){return s.column===timestampBox.currentIndex-1&&s.method==="drop"}))a.push(timestampBox.currentIndex-1)
                    return a
                }
                function rolesValid() {
                    var roles=[targetBox.currentIndex-1,groupBox.currentIndex-1,timestampBox.currentIndex-1,identifierColumn].filter(function(i){return i>=0})
                    return targetBox.currentIndex>0&&roles.every(function(i,j){return i<cols.length&&roles.indexOf(i)===j})
                }
                function effectiveSteps() { return steps }
                function selectionValid() {
                    if(!rolesValid()||!selectedFeatures().length||steps.length>40)return false
                    return !steps.some(function(s){
                        if(s.column===identifierColumn||s.column===targetBox.currentIndex-1)return true
                        if(s.method.indexOf("ts_")===0 && (modeBox.currentIndex!==3 || timestampBox.currentIndex<=0))return true
                        if((s.column===groupBox.currentIndex-1||s.column===timestampBox.currentIndex-1||excludedFeatures.indexOf(s.column)>=0)&&s.method!=="drop"&&!(s.method==="ts_cyclic"&&s.column===timestampBox.currentIndex-1))return true
                        return (s.method==="knn"||s.method==="iterative")&&(s.predictors||[s.predictor]).some(function(i){return !eligibleFeature(i)||excludedFeatures.indexOf(i)>=0})
                    })
                }
                function canAddStep(i,methodIndex) {
                    if(i<0||methodIndex<0||methodIndex>=visibleMethods.length||i===identifierColumn||i===targetBox.currentIndex-1||excludedFeatures.indexOf(i)>=0)return false
                    var method=visibleMethods[methodIndex][0]
                    if(steps.some(function(s){return s.column===i&&["drop","onehot","ordinal","frequency","count","target_encoding"].indexOf(s.method)>=0}))return false
                    if(method.indexOf("ts_")===0)return modeBox.currentIndex===3&&timestampBox.currentIndex>0&&(method==="ts_cyclic"?i===timestampBox.currentIndex-1:eligibleFeature(i)&&excludedFeatures.indexOf(i)<0)
                    return eligibleFeature(i)||((i===groupBox.currentIndex-1||i===timestampBox.currentIndex-1)&&method==="drop")
                }
                readonly property string chosenMethod: (visibleMethods[methodBox.currentIndex]||[])[0]||""
                function validPredictors() {
                    var a=predictorBox.currentIndex,b=predictor2.currentIndex-1
                    return a>=0&&a!==featureBox.currentIndex&&eligibleFeature(a)&&excludedFeatures.indexOf(a)<0&&(b<0||(b!==a&&b!==featureBox.currentIndex&&eligibleFeature(b)&&excludedFeatures.indexOf(b)<0))
                }
                property var summary: backend.prepSummary
                property var view: {
                    var revision=summary
                    return before?backend.prepBefore(partition,page):backend.prepPreview(partition,page)
                }
                property var beforePage: { var revision=summary; return backend.prepBefore(partition,page) }
                property var afterPage: { var revision=summary; return backend.prepPreview(partition,page) }
                function numericPoints(snapshot,name) {
                    var index=(snapshot.columns||[]).indexOf(name)
                    if(index<0)return []
                    return (snapshot.rows||[]).filter(function(r){return String(r[index+1]).trim()!==""&&isFinite(Number(r[index+1]))}).map(function(r){return [Number(r[0]),Number(r[index+1])]})
                }
                property var methods: [[ "mean", t("Mean imputation","Ortalama ile doldur")],["median",t("Median imputation","Medyan ile doldur")],["mode",t("Mode (blank cells)","Mod (boş hücreler)")],["standard",t("Standard scaling","Standart ölçekleme")],["minmax","Min–Max"],["robust",t("Robust scaling","Robust ölçekleme")],["winsorize",t("Winsorization (1–99%)","Winsorization (%1–99)")],["clip_mad",t("MAD clipping","MAD kırpma")],["clip_zscore",t("Strict Z-score clipping","Katı Z-score kırpma")],["robust_mad",t("MAD scaling","MAD ölçekleme")],["robust_iqr",t("Strict IQR scaling","Katı IQR ölçekleme")],["clip_iqr",t("IQR clipping","IQR kırpma")],["clip_z",t("Z-score clipping","Z-score kırpma")],["log1p","Log1p"],["ordinal",t("Ordinal encoding","Ordinal kodlama")],["onehot",t("One-hot encoding","One-hot kodlama")],["frequency",t("Frequency encoding","Frekans kodlama")],["count",t("Count encoding","Sayım kodlama")],["target_encoding",t("Target encoding (IID only)","Hedef kodlama (yalnız IID)")],["advanced_standard",t("Advanced standard scaling","Gelişmiş standart ölçekleme")],["advanced_minmax",t("Advanced Min–Max","Gelişmiş Min–Max")],["maxabs",t("MaxAbs scaling","MaxAbs ölçekleme")],["advanced_boxcox",t("Advanced Box-Cox","Gelişmiş Box-Cox")],["advanced_yeojohnson",t("Advanced Yeo-Johnson","Gelişmiş Yeo-Johnson")],["quantile_uniform",t("Uniform quantile","Uniform kuantil")],["quantile_gaussian",t("Gaussian quantile","Gauss kuantil")],["drop",t("Drop feature","Özelliği çıkar")],["knn",t("KNN (numeric predictors)","KNN (sayısal yardımcılar)")],["boxcox","Box-Cox"],["yeojohnson","Yeo-Johnson"],["ffill",t("Forward fill (ordered)","İleri doldurma (sıralı)")],["bfill",t("Backward fill (retrospective)","Geri doldurma (retrospektif)")],["interpolate",t("Linear interpolation (retrospective)","Doğrusal interpolasyon (retrospektif)")],["constant",t("Constant imputation","Sabit değerle doldur")],["missing_indicator",t("Missing indicator","Eksiklik göstergesi")],["iterative",t("Iterative imputation","İteratif doldurma")],["ts_lag",t("Lag (strictly past)","Gecikme (yalnız geçmiş)")],["ts_rolling_mean",t("Rolling mean (past)","Hareketli ortalama (geçmiş)")],["ts_rolling_std",t("Rolling sample SD (past)","Hareketli standart sapma (geçmiş)")],["ts_expanding_mean",t("Expanding mean","Genişleyen ortalama")],["ts_causal_fill",t("Causal forward fill","Nedensel ileri doldurma")],["ts_cyclic",t("Cyclical timestamp encoding","Döngüsel zaman kodlama")]]
                function markDirty(){feedback="";win.syncWorkflow("prep",configSignature)}
                function resetDataset(){
                    var fp=p.sha256||""
                    if(fp===fingerprint)return
                    fingerprint=fp;imputationMode.currentIndex=1;methodFamilyBox.currentIndex=0;methodSearch.text="";studioPage=0;steps=[];excludedFeatures=[];identifierColumn=-1;idBox.currentIndex=0;page=0;partition="train";before=false;tab=0;feedback=""
                    targetBox.currentIndex=0;groupBox.currentIndex=0;partitionBox.currentIndex=0;timestampBox.currentIndex=0
                }
                function titleFor(method){for(var i=0;i<methods.length;i++)if(methods[i][0]===method)return methods[i][1];return method}
                function addStep() {
                    if(!canAddStep(featureBox.currentIndex,methodBox.currentIndex))return
                    var step={column:featureBox.currentIndex,method:visibleMethods[methodBox.currentIndex][0]}
                    if(["ts_lag","ts_rolling_mean","ts_rolling_std"].indexOf(step.method)>=0){if(!temporalWindow.acceptableInput||(step.method==="ts_rolling_std"&&Number(temporalWindow.text)<2))return;step.window=Number(temporalWindow.text)}
                    if(step.method==="ts_cyclic")step.cycle=["hour","weekday","month"][temporalCycle.currentIndex]
                    if(step.method==="knn"){step.predictor=predictorBox.currentIndex;step.k=Number(kBox.currentText);if(predictor2.currentIndex>0)step.predictors=[step.predictor,predictor2.currentIndex-1]}
                    if(step.method==="constant"){if(!constantBox.text.trim())return;step.value=constantBox.text}
                    if(step.method==="iterative"){if(!validPredictors())return;step.predictors=[predictorBox.currentIndex];if(predictor2.currentIndex>0)step.predictors.push(predictor2.currentIndex-1)}
                    if(step.method==="advanced_minmax") {
                        var lo=Number(scaleLow.text), hi=Number(scaleHigh.text)
                        if(!scaleLow.text.trim()||!scaleHigh.text.trim()||!isFinite(lo)||!isFinite(hi)||lo>=hi){feedback=t("Invalid scaling range","Geçersiz ölçek aralığı");return}
                        step.feature_range=[lo,hi]
                    }
                    if(["advanced_boxcox","advanced_yeojohnson"].indexOf(step.method)>=0 && lambdaBox.text.trim()) {
                        var lam=Number(lambdaBox.text);if(!isFinite(lam)){feedback=t("Invalid lambda","Geçersiz lambda");return};step.lambda_value=lam
                    }
                    if(step.method==="ordinal" && ordinalBox.text.trim()) {
                        try {var order=JSON.parse(ordinalBox.text);if(!Array.isArray(order)||!order.length||order.some(function(v){return typeof v!=="string"||!v.trim()})||order.some(function(v,i){return order.indexOf(v)!==i}))throw Error("order");step.order=order} catch(e){feedback=t("Invalid ordinal JSON array","Geçersiz ordinal JSON dizisi");return}
                    }
                    if(["onehot","ordinal","frequency","count","target_encoding"].indexOf(step.method)>=0)step.unknown_policy=unknownBox.currentIndex===1?"reject":"fallback"
                    if(step.method==="target_encoding") {
                        var smooth=Number(smoothingBox.text);if(!smoothingBox.text.trim()||!isFinite(smooth)||smooth<0){feedback=t("Invalid smoothing","Geçersiz yumuşatma");return};step.smoothing=smooth;step.task=taskBox.currentIndex===1?"binary":"regression"
                    }
                    steps=steps.concat([step]);markDirty()
                }
                function moveStep(i,delta){
                    var j=i+delta;if(j<0||j>=steps.length)return
                    var copy=steps.slice(),value=copy[i];copy[i]=copy[j];copy[j]=value;steps=copy;markDirty()
                }
                function removeStep(i){steps=steps.filter(function(v,j){return i!==j});markDirty()}
                function draft(){
                    return {schema:"xtrust-pipeline-draft-v1",columns:cols,target:targetBox.currentIndex-1,group:groupBox.currentIndex-1,mode:["random","ordered","stratified","chronological"][modeBox.currentIndex],train:Number(trainBox.currentText),validation:Number(valBox.currentText),seed:Number(seedBox.text),dedup:dedupBox.checked,steps:effectiveSteps(),excluded_features:effectiveExcluded(),identifier_column:identifierColumn,timestamp:timestampBox.currentIndex-1,workflow_mode:workflowMode}
                }
                function restore(){
                    var d=backend.loadPrepPlan(turkish)
                    if(d.error){feedback=d.error;return}
                    if(!d.schema)return
                    var a=[50,60,70,75,80,85,90].indexOf(d.train),b=[5,10,15,20,25].indexOf(d.validation)
                    if(a<0||b<0){feedback=t("Unsupported draft ratio in this UI","Taslak oranı bu arayüzde desteklenmiyor");return}
                    targetBox.currentIndex=d.target+1;groupBox.currentIndex=d.group+1;modeBox.currentIndex=["random","ordered","stratified","chronological"].indexOf(d.mode)
                    timestampBox.currentIndex=d.timestamp===undefined?0:d.timestamp+1;trainBox.currentIndex=a;valBox.currentIndex=b;seedBox.text=String(d.seed);dedupBox.checked=d.dedup;identifierColumn=d.identifier_column===undefined?-1:d.identifier_column;idBox.currentIndex=identifierColumn+1;excludedFeatures=(d.excluded_features||[]).filter(function(i){return i!==identifierColumn&&i!==timestampBox.currentIndex-1});steps=d.steps;imputationMode.currentIndex=Math.max(0,["automatic","smart_guided","expert"].indexOf(d.workflow_mode||"expert"));markDirty()
                    feedback=t("Draft loaded; rerun to fit on current training data","Taslak yüklendi; mevcut eğitim verisinde yeniden çalıştırın")
                }
                function run(){
                    if(targetBox.currentIndex<=0||!selectionValid()||(modeBox.currentIndex===3&&timestampBox.currentIndex===0))return
                    feedback="";page=0;if(testConfirm)testConfirm.checked=false;publishRoles();win.syncWorkflow("prep",configSignature)
                    backend.runPrepMode(targetBox.currentIndex-1,groupBox.currentIndex-1,["random","ordered","stratified","chronological"][modeBox.currentIndex],Number(trainBox.currentText),Number(valBox.currentText),Number(seedBox.text),dedupBox.checked,effectiveSteps(),timestampBox.currentIndex-1,effectiveExcluded(),identifierColumn,workflowMode)
                }
                Connections { target: win; function onPChanged(){prepPane.resetDataset()} }
                ColumnLayout {
                    width: prepPane.availableWidth; spacing: 10
                    Item {height:4}
                    RowLayout { visible:win.rolesPage; Layout.fillWidth:true
                        Repeater { model:[t("Upload","Yükle"),t("Preview","Önizleme"),t("Schema","Şema"),t("Data Roles","Veri Rolleri")]
                            delegate: Action { required property int index; required property string modelData; objectName:"hubTab"+index; Layout.fillWidth:true; text:modelData; primary:win.hubTab===index; onClicked:win.openHub(index) }
                        }
                    }
                    Txt { text: win.rolesPage?t("DATA HUB / DATA ROLES","VERİ ÇALIŞMA ALANI / VERİ ROLLERİ"):t("WORKSPACE  /  PREPROCESSING","ÇALIŞMA ALANI  /  ÖN İŞLEME"); color:muted; font.pixelSize:12 }
                    RowLayout {
                        Layout.fillWidth:true
                        Txt { text:win.rolesPage?t("Data Hub · Data Roles","Veri Merkezi · Veri Rolleri"):t("Preprocessing Studio","Ön İşleme Stüdyosu");font.pixelSize:28;font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap }
                        Action { text:t("‹ Data Hub","‹ Veri Merkezi");onClicked:{win.openHub(0)} }
                    }
                    Rectangle {
                        Layout.fillWidth:true; Layout.preferredHeight:64; radius:12; clip:true; color:win.dark?"#10182e":"#f5f7ff";border.color:win.effects?win.neon:win.edge
                        Canvas { id: prepAurora; objectName:"prepAuroraWave"; width:parent.width*2;height:parent.height*2;scale:.5;transformOrigin:Item.TopLeft;visible:win.effects
                            antialiasing:true; onWidthChanged:requestPaint();onHeightChanged:requestPaint();onVisibleChanged:if(visible)requestPaint()
                            Connections {target:win;function onDarkChanged(){prepAurora.requestPaint()}}
                            onPaint:{
                                var c=getContext("2d");c.resetTransform();c.clearRect(0,0,width,height);c.scale(2,2);var w=width/2,h=height/2
                                for(var i=0;i<18;i++){var g=c.createLinearGradient(0,0,w,0);g.addColorStop(0,"transparent");g.addColorStop(.35,win.dark?"#845dff":"#9671e8");g.addColorStop(.7,win.dark?"#19f9e5":"#20b9c5");g.addColorStop(1,win.dark?"#ea70ff":"#c37de5");c.strokeStyle=g;c.globalAlpha=win.dark?.30:.19;c.lineWidth=2+i*.5;c.beginPath();c.moveTo(w*.2,h*.9+i*2);c.bezierCurveTo(w*.48,-h*.7+i*3,w*.67,h*1.5-i*3,w,h*.15+i*2);c.stroke()}
                            }
                        }
                        Column{anchors.left:parent.left;anchors.leftMargin:14;anchors.verticalCenter:parent.verticalCenter;spacing:5
                            Txt{text:t("AURORA / LEAKAGE-AWARE WORKSPACE","AURORA / SIZINTIYA DUYARLI ÇALIŞMA ALANI");color:neon;font.bold:true}
                            Txt{text:t("Split first · fit on training data only","Önce böl · yalnızca eğitim verisine uydur");color:muted;font.pixelSize:12}
                        }
                    }
                    Card{visible:win.rolesPage;Layout.fillWidth:true;implicitHeight:roleConfig.implicitHeight+28
                        ColumnLayout{id:roleConfig;anchors.fill:parent;anchors.margins:14;spacing:10
                            Txt{text:t("Column roles","Sütun rolleri");font.pixelSize:17;font.bold:true}
                            GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Protected target","Korunan hedef");color:muted}
                                        ScienceCombo{id:targetBox;objectName:"prepTarget";Layout.fillWidth:true;model:[t("Select target…","Hedef seçin…")].concat(cols);enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy;onActivated:prepPane.markDirty()}
                                    }
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Optional group column","İsteğe bağlı grup sütunu");color:muted}
                                        ScienceCombo{id:groupBox;objectName:"prepGroup";Layout.fillWidth:true;model:[t("None","Yok")].concat(cols);enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy;onActivated:prepPane.markDirty()}
                                    }
                            }
                                RowLayout{Layout.fillWidth:true
                                    Txt{text:t("Timestamp · ISO-8601 · strictly increasing","Zaman damgası · ISO-8601 · kesin artan");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                    ScienceCombo{id:timestampBox;objectName:"prepTimestamp";model:[t("Select…","Seçin…")].concat(cols);Layout.fillWidth:true;onActivated:prepPane.markDirty();enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy}
                                }
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Timestamp is optional for tabular models and required for chronological CNN or walk-forward analysis. Roles are retained when navigating.","Zaman damgası tablo modellerinde isteğe bağlı, kronolojik CNN veya ileri yürüyen analizde zorunludur. Gezinirken roller korunur.")}
                            Txt{visible:!prepPane.rolesValid();Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Select one target and distinct optional roles.","Bir hedef ve birbirinden farklı isteğe bağlı roller seçin.")}
                        }
                    }
                        Card{visible:win.rolesPage;Layout.fillWidth:true;implicitHeight:featureSelection.implicitHeight+28
                            ColumnLayout{id:featureSelection;anchors.fill:parent;anchors.margins:14;spacing:8
                                Txt{text:t("Target & Feature Selection","Hedef ve Özellik Seçimi");font.pixelSize:17;font.bold:true}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Target: ","Hedef: ")+targetBox.currentText+"  •  "+prepPane.selectedFeatures().length+t(" predictors"," girdi");color:accent}
                                RowLayout{Layout.fillWidth:true
                                    Txt{text:t("Identifier column (optional)","Kimlik sütunu (isteğe bağlı)");color:muted;Layout.fillWidth:true}
                                    ScienceCombo{id:idBox;objectName:"prepIdentifier";Layout.fillWidth:true;model:[t("None","Yok")].concat(cols);enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy;onActivated:{prepPane.identifierColumn=currentIndex-1;prepPane.excludedFeatures=prepPane.excludedFeatures.filter(function(i){return i!==prepPane.identifierColumn});prepPane.markDirty()}}
                                }
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"featureSelectAll";text:t("Select all","Tümünü seç");enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy;onClicked:{prepPane.excludedFeatures=[];prepPane.markDirty()}}
                                    Action{objectName:"featureClearAll";text:t("Clear all","Temizle");enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy;onClicked:{prepPane.excludedFeatures=cols.map(function(c,i){return i}).filter(function(i){return prepPane.eligibleFeature(i)});prepPane.markDirty()}}
                                    TextField{id:featureSearch;objectName:"featureSearch";Layout.fillWidth:true;placeholderText:t("Search columns","Sütun ara");color:ink;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Exclude identifiers and columns unavailable at prediction time. Role protection does not detect all target leakage.","Kimlik sütunlarını ve tahmin anında bilinmeyen sütunları hariç tutun. Rol koruması tüm hedef sızıntılarını tespit etmez.")}
                                Repeater{model:cols
                                    ThemeCheck{required property string modelData;required property int index;objectName:"featureChoice"+index;Layout.fillWidth:true;visible:modelData.toLowerCase().indexOf(featureSearch.text.toLowerCase())>=0;text:modelData+" · "+((p.types||[])[index]==="numeric"?t("Numeric","Sayısal"):((p.types||[])[index]||t("Unknown","Bilinmiyor")))+" · "+prepPane.featureRole(index);enabled:!backend.prepBusy&&!backend.modelBusy&&!backend.cnnBusy&&!backend.busy&&prepPane.eligibleFeature(index)&&!prepPane.steps.some(function(s){return s.column===index&&s.method==="drop"});checked:prepPane.eligibleFeature(index)&&prepPane.excludedFeatures.indexOf(index)<0&&!prepPane.steps.some(function(s){return s.column===index&&s.method==="drop"});onClicked:{prepPane.excludedFeatures=checked?prepPane.excludedFeatures.filter(function(i){return i!==index}):prepPane.excludedFeatures.concat([index]);prepPane.markDirty()}}
                                }
                                Txt{visible:!prepPane.selectionValid();Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Select at least one feature; remove conflicting transformations. Transformation limit: 40; feature selection is independent.","En az bir özellik seçin; çakışan dönüşümleri kaldırın. Dönüşüm sınırı: 40; özellik seçimi bağımsızdır.")}
                            }
                        }
                    Card{objectName:"exploratoryRolePanel";visible:win.rolesPage&&showMultiTarget.checked;Layout.fillWidth:true;implicitHeight:exploreRolesLayout.implicitHeight+24
                        ColumnLayout{id:exploreRolesLayout;anchors.fill:parent;anchors.margins:12;spacing:6
                            Txt{text:t("Multi-target exploratory roles","Çoklu hedef keşif rolleri");font.bold:true; font.pixelSize:17}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Choose independent roles for this exploratory run. Protected columns cannot be selected.","Bu keşif çalışması için bağımsız roller seçin. Korunan sütunlar seçilemez.")}
                            Repeater{id:multiRoles;model:cols
                                RowLayout{required property string modelData;required property int index;Layout.fillWidth:true
                                    Txt{text:modelData;Layout.fillWidth:true}
                                    ScienceCombo{objectName:"multiRole"+index;Layout.preferredWidth:150;enabled:index!==prepPane.identifierColumn&&index!==groupBox.currentIndex-1&&index!==timestampBox.currentIndex-1;onCurrentIndexChanged: if(win.workflowReady)prepPane.multiRoleRevision++;onEnabledChanged:if(!enabled)currentIndex=0;model:[t("Exclude","Hariç"),t("Predictor","Girdi"),t("Target","Hedef")]}
                                }
                            }
                            Action{text:t("Continue to Training","Eğitime geç");enabled:!backend.prepBusy;onClicked:win.openTraining(false)}
                        }
                    }
                    Action{objectName:"continueDataAnalysis";visible:win.rolesPage;Layout.fillWidth:true;primary:true;text:t("Continue to Data Analysis","Veri Analizine Geç");enabled:prepPane.rolesValid()&&prepPane.selectionValid()&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy;onClicked:{prepPane.publishRoles();win.openScience(0)}}
                    Card{visible:!win.rolesPage;Layout.fillWidth:true;implicitHeight:roleSummary.implicitHeight+24
                        ColumnLayout{id:roleSummary;anchors.fill:parent;anchors.margins:12;spacing:6
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Target: ","Hedef: ")+targetBox.currentText+" · "+prepPane.selectedFeatures().length+t(" predictors"," girdi")+" · "+t("Timestamp: ","Zaman: ")+timestampBox.currentText+" · "+t("Group: ","Grup: ")+groupBox.currentText}
                            Action{objectName:"editDataRoles";text:t("Edit data roles","Veri rollerini düzenle");enabled:!backend.prepBusy;onClicked:{win.prepPage=false;win.hubTab=3;win.rolesPage=true}}
                        }
                    }
                    Card{
                        visible:!win.rolesPage;Layout.fillWidth:true;implicitHeight:prepTop.implicitHeight+24;border.color:accent
                        ColumnLayout{id:prepTop;anchors.fill:parent;anchors.margins:12
                            RowLayout{Layout.fillWidth:true
                                Txt{text:backend.filename||t("Load a CSV in Data Hub","Veri Merkezi'nde CSV yükleyin");color:accent;Layout.fillWidth:true;elide:Text.ElideMiddle;font.bold:true}
                                Action{objectName:"runPreprocessing";text:backend.prepBusy?t("Processing…","İşleniyor…"):t("Run pipeline","Akışı çalıştır");primary:true;enabled:prepPane.selectionValid()&&(modeBox.currentIndex!==3||timestampBox.currentIndex>0)&&cols.length>1&&targetBox.currentIndex>0&&!backend.busy&&!backend.prepBusy&&!backend.scienceBusy&&seedBox.acceptableInput&&Number(trainBox.currentText)+Number(valBox.currentText)<100;onClicked:prepPane.run()}
                                Action{objectName:"exportPreprocessing";text:t("Export ZIP","ZIP aktar");enabled:!!prepPane.summary.target&&!prepPane.dirty&&!backend.prepBusy;onClicked:prepPane.feedback=backend.exportPrep(turkish)}
                            }
                            Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;color:prepPane.dirty?hues[2]:accent;text:backend.prepBusy?t("Computing on the original snapshot…","Orijinal veri kopyası üzerinde hesaplanıyor…"):prepPane.dirty?t("Draft changed or not executed. Run before exporting.","Taslak değişti veya çalıştırılmadı. Aktarmadan önce çalıştırın."):prepPane.summary.target?t("Last result: ","Son sonuç: ")+prepPane.summary.target+"  ·  "+prepPane.summary.eligible_rows+t(" rows"," satır"):t("No result yet","Henüz sonuç yok") }
                            Txt { visible:backend.prepError!=="";text:backend.prepError;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2] }
                            Txt { visible:prepPane.feedback!=="";text:prepPane.feedback;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent }
                            ProgressBar{visible:backend.prepBusy;indeterminate:true;Layout.fillWidth:true}
                        }
                    }
                    GridLayout{visible:!win.rolesPage;Layout.fillWidth:true;columns:prepPane.availableWidth>=850?4:2
                        Repeater{model:[[t("Data roles","Veri rolleri"),prepPane.rolesValid()?t("Ready","Hazır"):t("Required","Gerekli"),prepPane.rolesValid()],
                                        [t("Draft steps","Taslak adımları"),String(prepPane.steps.length),prepPane.selectionValid()],
                                        [t("Fitted pipeline","Fit edilmiş akış"),win.workflowLabel("prep"),!prepPane.dirty],
                                        [t("Pipeline approval","Akış onayı"),backend.pipelineStatus,backend.pipelineStatus==="APPROVED"]]
                            delegate:Card{required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:75;border.color:modelData[2]?accent:edge
                                ColumnLayout{anchors.fill:parent;anchors.margins:10
                                    Txt{text:modelData[0];color:muted;Layout.fillWidth:true;elide:Text.ElideRight}
                                    Txt{text:modelData[1];font.pixelSize:19;font.bold:true;color:modelData[2]?accent:ink;Layout.fillWidth:true;elide:Text.ElideRight}
                                }
                            }
                        }
                    }
                    Card{visible:!win.rolesPage;Layout.fillWidth:true;implicitHeight:modeLayout.implicitHeight+24
                        ColumnLayout{id:modeLayout;anchors.fill:parent;anchors.margins:12;spacing:7
                            RowLayout{Layout.fillWidth:true
                                Txt{text:t("Preprocessing mode","Ön işleme modu");font.bold:true;color:accent;Layout.fillWidth:true}
                                ScienceCombo{id:imputationMode;objectName:"preprocessingWorkflowMode";model:[t("Automatic","Otomatik"),t("Smart Guided","Akıllı Rehber"),t("Expert","Uzman")];currentIndex:1;Layout.preferredWidth:200;enabled:!backend.prepBusy}
                            }
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:prepPane.workflowMode==="automatic"?t("Run the baseline draft, then stage the complete conservative bundle. Nothing is silently fitted or approved.","Temel taslağı çalıştırın, ardından korumacı öneri paketini ekleyin. Gizli fit veya onay yapılmaz."):prepPane.workflowMode==="smart_guided"?t("Review training-only evidence and select individual recommendations.","Yalnızca eğitim kanıtlarını inceleyip tek tek öneri seçin."):t("Inspect diagnostics and build your own pipeline. All scientific guards remain active.","Tanıları inceleyip akışınızı kendiniz kurun. Bilimsel korumalar aktiftir.")}
                            Txt{visible:prepPane.dirty&&(prepPane.tab===0||prepPane.tab===1);Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Run the current pipeline to refresh mode diagnostics.","Mod tanılarını yenilemek için mevcut akışı çalıştırın.");color:muted}
                            Action{objectName:"stageAutomaticDraft";visible:!prepPane.dirty&&prepPane.workflowMode==="automatic";Layout.fillWidth:true;primary:true;text:t("Stage safe draft","Güvenli taslak oluştur")+" ("+(prepPane.modeReport.automatic_ids||[]).length+")";enabled:!backend.prepBusy&&(prepPane.modeReport.automatic_ids||[]).length>0;onClicked:prepPane.applyModeAdvice([])}
                            Repeater{model:prepPane.dirty||prepPane.tab>1||prepPane.workflowMode==="expert"?[]:(prepPane.modeReport.suggestions||[]).filter(function(p){return prepPane.workflowMode!=="automatic"||(prepPane.modeReport.automatic_ids||[]).indexOf(p.id)>=0})
                                delegate:RowLayout{required property var modelData;Layout.fillWidth:true
                                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.column+" · "+prepPane.titleFor(modelData.step.method)+" — "+prepPane.modeReason(modelData.reason)}
                                    Action{objectName:"modeAdvice_"+modelData.id;visible:prepPane.workflowMode==="smart_guided";enabled:!backend.prepBusy;text:t("Stage","Taslağa ekle");onClicked:prepPane.applyModeAdvice([modelData.id])}
                                }
                            }
                            Repeater{model:prepPane.dirty||prepPane.tab>1?[]:(prepPane.modeReport.reviews||[])
                                delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:modelData.column+" — "+prepPane.modeReason(modelData.reason)}
                            }
                            Repeater{model:prepPane.dirty||prepPane.tab>1||prepPane.workflowMode!=="expert"?[]:(prepPane.modeReport.diagnostics||[])
                                delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.column+" · "+modelData.kind+" · "+t("Missing: ","Eksik: ")+modelData.missing+" · "+t("Unique: ","Tekil: ")+modelData.cardinality}
                            }
                            Txt{visible:!prepPane.dirty;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Outlier treatment, resampling, class weights and time windows require task/protocol review. CV of a training-selected draft is conditional; use independent evaluation.","Aykırı değer işlemi, yeniden örnekleme, sınıf ağırlıkları ve zaman pencereleri görev/protokol incelemesi gerektirir. Eğitimden seçilen taslağın CV'si koşulludur; bağımsız değerlendirme kullanın.")}
                            Txt{visible:!prepPane.dirty&&!!(prepPane.summary.preprocessing_mode||{}).decision;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Recommendation provenance recorded; pipeline approval remains separate.","Öneri izlenebilirliği kaydedildi; akış onayı ayrıdır.")}
                        }
                    }
                    GridLayout{visible:!win.rolesPage;Layout.fillWidth:true;columns:prepPane.availableWidth>=850?5:2
                        Repeater{model:[t("1 · Split","1 · Veri ayrımı"),t("2 · Pipeline","2 · İşlem akışı"),t("3 · Preview","3 · Önizleme"),t("4 · Audit","4 · Denetim"),t("5 · Validation lab","5 · Doğrulama lab.")]
                            delegate:Action{required property int index;required property string modelData;objectName:"prepTab"+index;Layout.fillWidth:true;text:modelData;primary:prepPane.tab===index;onClicked:prepPane.tab=index}
                        }
                    }
                    Action {
                        objectName:"openTrainingOnlyAnalysis"
                        visible:!win.rolesPage && (prepPane.tab===2 || prepPane.tab===3)
                        enabled:win.workflow.prep==="CURRENT" && !prepPane.dirty && !backend.prepBusy && !backend.scienceBusy && !backend.busy
                        Layout.fillWidth:true
                        text:t("View training-only statistics","Yalnız eğitim istatistiklerini görüntüle")
                        onClicked:win.openScience(0)
                    }
                    ColumnLayout{
                        Layout.fillWidth:true;visible:!win.rolesPage&&(prepPane.tab===0)
                        Card{Layout.fillWidth:true;implicitHeight:splitConfig.implicitHeight+28
                            ColumnLayout{id:splitConfig;anchors.fill:parent;anchors.margins:14;spacing:10
                                Txt{text:t("Split configuration","Veri ayrımı ayarları");font.pixelSize:17;font.bold:true}
                                Txt{visible:modeBox.currentIndex===3&&timestampBox.currentIndex===0;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Set the timestamp in Target & Feature Selection before chronological splitting.","Kronolojik bölümlemeden önce Hedef ve Özellik Seçimi bölümünde zaman damgasını belirleyin.")}
                                Action{visible:timestampBox.currentIndex>0;Layout.fillWidth:true;text:t("Export sorted CSV copy","Sıralı CSV kopyası dışa aktar");onClicked:prepPane.feedback=backend.exportTemporalSorted(timestampBox.currentIndex-1,groupBox.currentIndex-1)}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Partition method","Bölme yöntemi");color:muted}
                                        ScienceCombo{id:modeBox;objectName:"prepMode";Layout.fillWidth:true;model:[t("Grouped random (seeded)","Gruplu rastgele (seed)"),t("Ordered by current row order","Mevcut satır sırasına göre"),t("Grouped stratified (classification)","Gruplu tabakalı (sınıflandırma)"),t("Verified chronological (ISO timestamp)","Doğrulanmış kronolojik (ISO zaman)")];enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}
                                    }
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Random seed","Rastgelelik tohumu");color:muted}
                                        TextField{id:seedBox;objectName:"prepSeed";Layout.fillWidth:true;implicitHeight:40;text:"42";color:ink;enabled:!backend.prepBusy;validator:IntValidator{bottom:0;top:2147483647} onTextEdited:prepPane.markDirty();background:Rectangle{color:bg;border.color:edge;radius:7}}
                                    }
                                }
                                RowLayout{Layout.fillWidth:true
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Train %","Eğitim %");color:muted}ScienceCombo{id:trainBox;objectName:"prepTrain";model:[50,60,70,75,80,85,90];currentIndex:2;Layout.fillWidth:true;enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Validation %","Doğrulama %");color:muted}ScienceCombo{id:valBox;objectName:"prepVal";model:[5,10,15,20,25];currentIndex:2;Layout.fillWidth:true;enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Test %","Test %");color:muted}Txt{text:Math.max(0,100-Number(trainBox.currentText)-Number(valBox.currentText))+"%";font.pixelSize:24;color:accent;font.bold:true}}
                                }
                                RowLayout{Layout.fillWidth:true
                                    ThemeCheck{id:dedupBox;objectName:"prepDedup";enabled:!backend.prepBusy;onToggled:prepPane.markDirty()}
                                    Txt{text:t("Remove exact duplicate rows before splitting (optional)","Bölmeden önce birebir tekrarları kaldır (isteğe bağlı)");Layout.fillWidth:true;wrapMode:Text.Wrap}
                                }
                                Txt{text:t("Raw retained-feature duplicates stay together. Ordered mode assumes the input is already chronological; conflicting group boundaries are rejected.","Ham, korunan özellik tekrarları aynı kümede tutulur. Sıralı mod verinin kronolojik sıralandığını varsayar; çakışan grup sınırları reddedilir.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                            }
                        }
                        Plot{sourceChannel:"prep";heading:t("Requested split","İstenen veri ayrımı");categoryUnit:t("Percent (%)","Yüzde (%)");subtitle:t("Actual counts may differ because related groups stay together","İlişkili gruplar birlikte kaldığı için gerçekleşen oranlar farklı olabilir");kind:"category";points:[[t("Train","Eğitim"),Number(trainBox.currentText)||0],[t("Validation","Doğrulama"),Number(valBox.currentText)||0],[t("Test","Test"),Math.max(0,100-Number(trainBox.currentText)-Number(valBox.currentText))]];visible:cols.length>0}
                    }
                    ColumnLayout{
                        Layout.fillWidth:true;visible:!win.rolesPage&&(prepPane.tab===1)
                        Card{Layout.fillWidth:true;implicitHeight:addConfig.implicitHeight+28
                            ColumnLayout{id:addConfig;anchors.fill:parent;anchors.margins:14;spacing:8
                                Txt{text:t("Add transformation","Dönüşüm ekle");font.pixelSize:17;font.bold:true}
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{id:methodFamilyBox;objectName:"prepMethodFamily";Layout.preferredWidth:220;model:[t("All methods","Tüm yöntemler"),t("Missing data","Eksik veri"),t("Outliers","Aykırı değer"),t("Scaling / power","Ölçekleme / güç"),t("Encoding","Kodlama"),t("Temporal","Zaman serisi"),t("Feature removal","Özellik çıkarma")]}
                                    TextField{id:methodSearch;objectName:"prepMethodSearch";Layout.fillWidth:true;placeholderText:t("Search transformations","Dönüşüm ara");color:ink;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                    Action{text:t("Reset","Sıfırla");onClicked:{methodFamilyBox.currentIndex=0;methodSearch.text=""}}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:prepPane.visibleMethods.length+" / "+prepPane.methods.length+" · "+prepPane.featureRole(featureBox.currentIndex)}
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{id:featureBox;objectName:"prepFeature";model:cols;Layout.fillWidth:true;enabled:!backend.prepBusy}
                                    ScienceCombo{id:methodBox;objectName:"prepMethod";model:prepPane.visibleMethods.map(function(m){return m[1]});Layout.fillWidth:true;enabled:!backend.prepBusy}
                                    Action{objectName:"prepAdd";text:t("＋ Add","＋ Ekle");primary:true;enabled:!backend.prepBusy&&prepPane.canAddStep(featureBox.currentIndex,methodBox.currentIndex)&&prepPane.steps.length<40&&((prepPane.chosenMethod!=="knn"&&prepPane.chosenMethod!=="iterative")||prepPane.validPredictors())&&(prepPane.chosenMethod!=="constant"||constantBox.text.trim().length>0);onClicked:prepPane.addStep()}
                                }
                                RowLayout{Layout.fillWidth:true;visible:["ts_lag","ts_rolling_mean","ts_rolling_std"].indexOf(prepPane.chosenMethod)>=0
                                    Txt{text:t("Past observations","Geçmiş gözlemler");color:muted}
                                    TextField{id:temporalWindow;objectName:"temporalWindow";text:"3";validator:IntValidator{bottom:1;top:256} Layout.fillWidth:true}
                                }
                                ScienceCombo{id:temporalCycle;objectName:"temporalCycle";visible:prepPane.chosenMethod==="ts_cyclic";model:[t("Hour (UTC if timezone-aware)","Saat (saat dilimli ise UTC)"),t("Weekday","Haftanın günü"),t("Month","Ay")];Layout.fillWidth:true}
                                Txt{visible:prepPane.chosenMethod.indexOf("ts_")===0;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Chronological only. History resets at each partition and group; unavailable values carry a mask.","Yalnız kronolojik. Geçmiş her bölüm ve grupta sıfırlanır; bulunamayan değerler maske ile işaretlenir.")}
                                RowLayout{Layout.fillWidth:true;visible:prepPane.chosenMethod==="knn"||prepPane.chosenMethod==="iterative"
                                    Txt{text:t("Numeric predictor","Sayısal yardımcı");color:muted}
                                    ScienceCombo{id:predictorBox;objectName:"prepPredictor";model:cols;Layout.fillWidth:true}
                                    ScienceCombo{id:predictor2;objectName:"prepPredictor2";model:[t("Optional second predictor","İsteğe bağlı ikinci yardımcı")].concat(cols);Layout.fillWidth:true}
                                    Txt{text:"k";color:muted;visible:prepPane.chosenMethod==="knn"}
                                    ScienceCombo{id:kBox;objectName:"prepK";visible:prepPane.chosenMethod==="knn";model:[1,3,5,7,9,11,15];currentIndex:2;Layout.preferredWidth:90}
                                }
                                TextField{id:constantBox;objectName:"prepConstant";visible:prepPane.chosenMethod==="constant";Layout.fillWidth:true;maximumLength:256;placeholderText:t("Nonempty fill value","Boş olmayan doldurma değeri");color:ink;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                RowLayout { Layout.fillWidth:true; visible:prepPane.chosenMethod==="advanced_minmax"
                                    Txt{text:t("Output range","Çıkış aralığı")}
                                    TextField{id:scaleLow;text:"0";Layout.fillWidth:true}
                                    TextField{id:scaleHigh;text:"1";Layout.fillWidth:true}
                                }
                                TextField{id:lambdaBox;visible:["advanced_boxcox","advanced_yeojohnson"].indexOf(prepPane.chosenMethod)>=0;Layout.fillWidth:true;placeholderText:t("Lambda (blank = automatic)","Lambda (boş = otomatik)")}
                                TextField{id:ordinalBox;visible:prepPane.chosenMethod==="ordinal";Layout.fillWidth:true;placeholderText:t("Optional JSON category order","İsteğe bağlı JSON kategori sırası")}
                                RowLayout{Layout.fillWidth:true;visible:["onehot","ordinal","frequency","count","target_encoding"].indexOf(prepPane.chosenMethod)>=0
                                    Txt{text:t("Unknown category","Bilinmeyen kategori")}
                                    ScienceCombo{id:unknownBox;model:[t("Fallback","Varsayılan"),t("Reject","Reddet")];Layout.fillWidth:true}
                                }
                                RowLayout{Layout.fillWidth:true;visible:prepPane.chosenMethod==="target_encoding"
                                    Txt{text:t("Smoothing","Yumuşatma")}
                                    TextField{id:smoothingBox;text:"10";Layout.fillWidth:true}
                                    ScienceCombo{id:taskBox;model:[t("Regression","Regresyon"),t("Binary (0/1)","İkili (0/1)")];Layout.fillWidth:true}
                                }
                                Txt{visible:prepPane.chosenMethod==="missing_indicator";Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Add before imputation to preserve original missingness.","Orijinal eksikliği korumak için doldurmadan önce ekleyin.")}
                                Txt{visible:["ffill","bfill","interpolate"].indexOf(prepPane.chosenMethod)>=0;text:t("Ordered fills stay within each partition and group. Backward fill/interpolation use future values: retrospective only, NOT forecasting.","Sıralı doldurma bölüm ve grup içinde kalır. Geri doldurma/interpolasyon gelecek değer kullanır: yalnızca retrospektif analiz, TAHMİN için değil.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap}
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"savePrepDraft";text:t("Save draft JSON","Taslağı JSON kaydet");enabled:!backend.prepBusy&&targetBox.currentIndex>0&&seedBox.acceptableInput;onClicked:prepPane.feedback=backend.savePrepPlan(JSON.stringify(prepPane.draft()),turkish)}
                                    Action{objectName:"loadPrepDraft";text:t("Load draft JSON","JSON taslak aç");enabled:!backend.prepBusy&&cols.length>1;onClicked:prepPane.restore()}
                                    Txt{text:t("Refit on current train data","Mevcut eğitimde yeniden fit");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                }
                                Txt{text:t("Steps execute top to bottom; target is protected. Encoding and removal are terminal for that feature.","İşlemler yukarıdan aşağıya uygulanır; hedef korunur. Kodlama ve çıkarma o özellik için son işlemdir.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                            }
                        }
                        Card{Layout.fillWidth:true;implicitHeight:stepList.implicitHeight+24
                            ColumnLayout{id:stepList;anchors.fill:parent;anchors.margins:12;spacing:6
                                RowLayout{Layout.fillWidth:true;Txt{text:t("Ordered pipeline","Sıralı işlem akışı")+"  ("+prepPane.steps.length+")";font.bold:true;Layout.fillWidth:true}
                                    Action{text:t("Undo last","Son adımı geri al");enabled:!backend.prepBusy&&prepPane.steps.length>0;onClicked:prepPane.removeStep(prepPane.steps.length-1)}
                                    Action{text:t("Clear","Temizle");enabled:!backend.prepBusy&&prepPane.steps.length>0;onClicked:{prepPane.steps=[];prepPane.markDirty()}}
                                }
                                Txt{visible:prepPane.steps.length===0;text:t("No transforms: only split and optional deduplication.","Dönüşüm yok: yalnızca ayrım ve isteğe bağlı tekrar kaldırma.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Repeater{model:prepPane.steps
                                    delegate:Rectangle{required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:stepRow.implicitHeight+12;color:bg;radius:7;border.color:edge
                                        RowLayout{id:stepRow;anchors.fill:parent;anchors.margins:5
                                            ColumnLayout{Layout.fillWidth:true
                                            Txt{text:(index+1)+". "+(cols[modelData.column]||"—")+"  ·  "+prepPane.titleFor(modelData.method)+(modelData.method==="knn"?" · "+(modelData.predictors||[modelData.predictor]).map(function(j){return cols[j]}).join(", ")+" · k="+modelData.k:"");Layout.fillWidth:true;elide:Text.ElideRight}
                                            Txt{visible:!!prepPane.parameterText(modelData);text:prepPane.parameterText(modelData);color:muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                            }
                                            Action{objectName:"prepStepUp"+index;text:"↑";implicitHeight:32;enabled:!backend.prepBusy&&index>0;onClicked:prepPane.moveStep(index,-1)}
                                            Action{objectName:"prepStepDown"+index;text:"↓";implicitHeight:32;enabled:!backend.prepBusy&&index<prepPane.steps.length-1;onClicked:prepPane.moveStep(index,1)}
                                            Action{objectName:"prepStepRemove"+index;text:"×";implicitHeight:32;enabled:!backend.prepBusy;onClicked:prepPane.removeStep(index)}
                                        }
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout{Layout.fillWidth:true;visible:!win.rolesPage&&(prepPane.tab===4)
                        Card{Layout.fillWidth:true;implicitHeight:fittedLab.implicitHeight+28
                            ColumnLayout{id:fittedLab;anchors.fill:parent;anchors.margins:14;spacing:10
                                Txt{text:t("Fitted pipeline · transform only","Eğitilmiş pipeline · yalnızca dönüşüm");font.bold:true;font.pixelSize:18;color:accent}
                                Txt{text:t("Save learned training parameters as checksummed JSON. KNN files contain training donor feature values: keep private. Ordered fills cannot be exported.","Eğitim parametrelerini sağlama toplamlı JSON olarak kaydedin. KNN dosyaları eğitim donör özellik değerlerini içerir: gizli tutun. Sıralı doldurma aktarılamaz.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"saveFitted";text:t("Save fitted JSON","Eğitilmiş JSON kaydet");primary:true;enabled:!!prepPane.summary.fitted_exportable&&!prepPane.dirty&&!backend.prepBusy&&!backend.scienceBusy;onClicked:backend.saveFitted(turkish)}
                                    Action{objectName:"applyFitted";text:t("Apply JSON → new CSV","JSON uygula → yeni CSV");enabled:cols.length>0&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy;onClicked:backend.applyFitted(turkish)}
                                }
                                Txt{text:t("Load a new CSV in Data Hub, then apply the saved artifact. Exact ordered schema; target may be omitted. No refit or original-file overwrite.","Veri Merkezi'nde yeni CSV yükleyin, kaydedilmiş modeli uygulayın. Sıralı sütun şeması aynı olmalı; hedef çıkarılabilir. Yeniden fit veya özgün dosyaya yazma yok.");wrapMode:Text.Wrap;Layout.fillWidth:true;color:muted}
                            }
                        }
                        Card{Layout.fillWidth:true;implicitHeight:cvLab.implicitHeight+28
                            ColumnLayout{id:cvLab;anchors.fill:parent;anchors.margins:14;spacing:10
                                Txt{text:t("Cross-validation planner","Çapraz doğrulama planlayıcısı");font.bold:true;font.pixelSize:18;color:accent}
                                Txt{text:t("Raw outer-training records only. This exports indices, not fitted fold models. Each fold must refit preprocessing separately.","Yalnız dış eğitim bölümünün ham kayıtları. Çıktı fold indeksleridir; eğitilmiş fold modeli değildir. Her fold'da ön işleme yeniden fit edilmelidir.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?4:2
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Method","Yöntem");color:muted}ScienceCombo{id:cvMode;objectName:"cvMode";model:["K-Fold","Stratified K-Fold","Group K-Fold","Walk-forward","Stratified Group K-Fold","Sliding Window","Monte Carlo CV","Leave-One-Out","Repeated K-Fold","Nested CV"];Layout.fillWidth:true}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:"K";color:muted}ScienceCombo{id:cvK;objectName:"cvK";model:[2,3,4,5,6,7,8,9,10];currentIndex:3;Layout.fillWidth:true}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Gap (rows)","Boşluk (satır)");color:muted}ScienceCombo{id:cvGap;objectName:"cvGap";model:[0,1,2,5,10,20];Layout.fillWidth:true;enabled:(cvMode.currentIndex===3||cvMode.currentIndex===5)}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Timestamp","Zaman damgası");color:muted}ScienceCombo{id:cvTime;objectName:"cvTime";model:[t("Select…","Seçin…")].concat(cols);Layout.fillWidth:true;enabled:(cvMode.currentIndex===3||cvMode.currentIndex===5)}}
                                }
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"createValidation";primary:true;text:t("Generate folds","Fold üret");enabled:!!prepPane.summary.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.scienceBusy&&seedBox.acceptableInput;onClicked:{win.syncWorkflow("validation",prepPane.validationSignature);backend.createValidation(["kfold","stratified","group","walk","stratified_group","sliding","monte_carlo","loo","repeated","nested"][cvMode.currentIndex],Number(cvK.currentText),Number(seedBox.text),cvTime.currentIndex-1,cvGap.enabled?Number(cvGap.currentText):0)}}
                                    Action{objectName:"exportValidation";text:t("Export last fold plan","Son fold planını aktar");enabled:backend.validationReady&&win.workflow.validation==="CURRENT"&&!backend.prepBusy&&!prepPane.dirty;onClicked:prepPane.feedback=backend.exportValidation(turkish)}
                                }
                                Action{objectName:"approvePipeline";text:t("Approve fitted pipeline","Eğitilmiş pipeline onayla");enabled:win.workflow.prep==="CURRENT"&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&backend.pipelineStatus!=="APPROVED";onClicked:prepPane.feedback=backend.approvePipeline()}
                                Txt{text:t("Pipeline status: ","Pipeline durumu: ")+backend.pipelineStatus;color:muted;Layout.fillWidth:true}
                                Action{objectName:"approveValidation";text:t("Approve and lock protocol","Protokolü onayla ve kilitle");enabled:backend.validationReady&&!backend.prepBusy&&!prepPane.dirty&&!!backend.labSummary.validation_id&&backend.approvedProtocolId!==backend.labSummary.validation_id;onClicked:prepPane.feedback=backend.approveValidation(backend.labSummary.validation_id)}
                                Txt{text:backend.approvedProtocolId?t("Locked: ","Kilitli: ")+backend.approvedProtocolId:t("Protocol not approved","Protokol onaylanmadı");Layout.fillWidth:true;wrapMode:Text.WrapAnywhere;color:muted}
                                Txt{visible:!!prepPane.summary.validation_advice;text:t("Advisor suggestion (review study design): ","Danışman önerisi (araştırma tasarımını kontrol edin): ")+({walk:"Walk-forward",group:"Group K-Fold",stratified:"Stratified K-Fold",kfold:"K-Fold"}[prepPane.summary.validation_advice]||"");color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Txt{text:t("K-Fold also keeps related raw groups together. Walk-forward requires a verified chronological outer split.","K-Fold ilişkili ham kayıtları da birlikte tutar. Walk-forward için doğrulanmış kronolojik dış ayrım gerekir.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                            }
                        }
                        Card { id: workflowAuditCard; objectName:"workflowAuditApprovalPanel"; Layout.fillWidth:true; implicitHeight:auditLayout.implicitHeight+28
                            ColumnLayout { id:auditLayout; anchors.fill:parent; anchors.margins:14; spacing:8
                                Txt { text:t("Scientific approval · tabular models","Bilimsel onay · tabular modeller");font.bold:true;font.pixelSize:18;color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap }
                                Txt { text:t("After approving the fitted pipeline and locking validation, review the actual isolation checks. Blockers cannot be overridden; warnings require a reason.","Eğitilmiş pipeline onayı ve doğrulama kilidinden sonra gerçek izolasyon kontrollerini inceleyin. Engeller geçilemez; uyarılar için gerekçe zorunludur.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted }
                                Action { objectName:"assessWorkflowAudit";Layout.fillWidth:true;text:t("Check scientific readiness","Bilimsel hazırlığı denetle");enabled:backend.pipelineStatus==="APPROVED"&&!!backend.approvedProtocolId&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&!backend.trainingBusy;onClicked:{prepPane.auditAssessment=backend.assessWorkflowAudit();prepPane.auditFeedback="";auditReason.text=""} }
                                Txt { visible:!!prepPane.auditAssessment.error;text:prepPane.auditAssessment.error||"";color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap }
                                Txt { visible:!!prepPane.auditAssessment.assessment_id;text:t("Blockers: ","Engeller: ")+(prepPane.auditAssessment.blockers||0)+t(" · Warnings: "," · Uyarılar: ")+(prepPane.auditAssessment.warnings||0);color:prepPane.auditAssessment.blockers?hues[2]:accent;Layout.fillWidth:true }
                                Repeater { model:prepPane.auditAssessment.issues||[]
                                    delegate:Txt { required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelData.severity==="INFO"?muted:hues[2];text:({BLOCKER:t("BLOCKER","ENGEL"),WARNING:t("WARNING","UYARI"),INFO:t("INFO","BİLGİ")}[modelData.severity]||modelData.severity)+" · "+(turkish?(modelData.tr||modelData.code):(modelData.en||modelData.code))+(modelData.evidence&&Object.keys(modelData.evidence).length?" · "+JSON.stringify(modelData.evidence):"") }
                                }
                                Txt { visible:!!prepPane.auditAssessment.assessment_id&&prepPane.auditAssessment.warnings>0;text:t("Explain why the warnings are acceptable for this study.","Uyarıların bu çalışma için neden kabul edilebilir olduğunu açıklayın.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted }
                                TextArea { id:auditReason;objectName:"workflowAuditReason";visible:!!prepPane.auditAssessment.assessment_id&&prepPane.auditAssessment.warnings>0;Layout.fillWidth:true;Layout.preferredHeight:85;wrapMode:TextEdit.Wrap;color:ink;placeholderText:t("Review rationale","İnceleme gerekçesi");background:Rectangle{color:bg;border.color:edge;radius:7} }
                                Action { objectName:"approveWorkflowAudit";Layout.fillWidth:true;primary:true;text:t("Approve scientific protocol","Bilimsel protokolü onayla");enabled:!!prepPane.auditAssessment.assessment_id&&prepPane.auditAssessment.blockers===0&&(prepPane.auditAssessment.warnings===0||auditReason.text.trim().length>0)&&!backend.workflowAuditApproved&&!backend.prepBusy&&!backend.busy&&!backend.trainingBusy;onClicked:{var r=backend.approveWorkflowAudit(prepPane.auditAssessment.assessment_id,auditReason.text);prepPane.auditFeedback=r.error||t("Approval recorded","Onay kaydedildi")} }
                                Txt { text:backend.workflowAuditApproved?t("APPROVED · current session","ONAYLANDI · güncel oturum"):t("Not approved / stale","Onaylanmadı / güncel değil");color:backend.workflowAuditApproved?accent:hues[2];font.bold:true;Layout.fillWidth:true }
                                Txt { visible:!!prepPane.auditFeedback;text:prepPane.auditFeedback;Layout.fillWidth:true;wrapMode:Text.Wrap }
                                Action { objectName:"exportWorkflowAuditApproval";Layout.fillWidth:true;text:t("Export assessment and approval (JSON)","Denetim ve onayı aktar (JSON)");enabled:backend.workflowAuditApproved&&!backend.prepBusy&&!backend.busy&&!backend.trainingBusy;onClicked:prepPane.auditFeedback=backend.exportWorkflowAuditApproval() }
                                Action { objectName:"continueApprovedModelSelection";Layout.fillWidth:true;primary:true;text:t("Continue to Model Selection","Model Seçimine Geç");enabled:backend.workflowAuditApproved&&!backend.prepBusy&&!backend.busy&&!backend.trainingBusy;onClicked:win.openModels() }
                            }
                        }
                        Card{Layout.fillWidth:true;visible:Object.keys(backend.labSummary).length>0;implicitHeight:labResult.implicitHeight+24
                            ColumnLayout{id:labResult;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:backend.labSummary.error|| (backend.labSummary.kind==="saved"?t("✓ Fitted JSON saved","✓ Eğitilmiş JSON kaydedildi"):backend.labSummary.kind==="transform"?t("✓ CSV transformed without refit","✓ CSV yeniden fit olmadan dönüştürüldü"):t("Validation plan · indices only","Doğrulama planı · yalnızca indeksler"));Layout.fillWidth:true;wrapMode:Text.Wrap;color:backend.labSummary.error?hues[2]:accent;font.bold:true}
                                Txt{visible:backend.labSummary.kind==="transform";text:t("Output rows: ","Çıktı satırı: ")+backend.labSummary.rows+" · "+(backend.labSummary.columns||[]).join(", ")+"\nSHA-256: "+backend.labSummary.output_sha256;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Repeater{model:backend.labSummary.folds||[]
                                    delegate:Card{required property var modelData;Layout.fillWidth:true;implicitHeight:foldText.implicitHeight+20
                                        ColumnLayout{id:foldText;anchors.fill:parent;anchors.margins:10;spacing:5
                                            Txt{text:"Fold "+modelData.fold+"  ·  "+t("Train ","Eğitim ")+modelData.train_count+"  /  "+t("Validation ","Doğrulama ")+modelData.validation_count;color:accent;font.bold:true}
                                            Rectangle{id:foldTrack;Layout.fillWidth:true;implicitHeight:12;radius:3;color:edge
                                                property real total:Math.max(1,backend.labSummary.outer_training_rows||modelData.train_count+modelData.validation_count)
                                                Rectangle{height:parent.height;width:parent.width*modelData.train_count/foldTrack.total;radius:3;color:accent}
                                                Rectangle{height:parent.height;x:parent.width*(modelData.train_count+(modelData.gap_count||0))/foldTrack.total;width:parent.width*modelData.validation_count/foldTrack.total;radius:3;color:hues[1]}
                                            }
                                            Txt{visible:!!modelData.train_end;text:t("Gap: ","Boşluk: ")+(modelData.gap_count||0)+t(" · later rows: "," · sonraki satırlar: ")+(modelData.unused_after||0);color:muted}
                                            Txt{visible:!!modelData.train_end;text:(modelData.train_end||"")+" → "+(modelData.validation_start||"")+" … "+(modelData.validation_end||"");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                            Txt{visible:!!modelData.validation_class_counts;text:JSON.stringify(modelData.validation_class_counts||{});Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                        }
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout{
                        Layout.fillWidth:true;visible:!win.rolesPage&&(prepPane.tab===2||prepPane.tab===3)
                        Txt{visible:!prepPane.summary.target;text:t("Run the pipeline to see partition results.","Bölüm sonuçlarını görmek için akışı çalıştırın.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                        Txt{visible:!!prepPane.summary.target&&prepPane.dirty;text:t("Previous result shown; current draft is not applied.","Önceki sonuç gösteriliyor; mevcut taslak uygulanmadı.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap}
                        GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=680?4:2;visible:!!prepPane.summary.target
                            Repeater{model:[[t("Train","Eğitim"),(prepPane.summary.counts||{}).train],[t("Validation","Doğrulama"),(prepPane.summary.counts||{}).validation],[t("Test","Test"),(prepPane.summary.counts||{}).test],[t("Duplicates removed","Kaldırılan tekrar"),prepPane.summary.removed_exact_duplicates]]
                                delegate:Card{required property var modelData;required property int index;Layout.fillWidth:true;Layout.preferredHeight:84;border.color:hues[index]
                                    ColumnLayout{anchors.fill:parent;anchors.margins:10;Txt{text:modelData[0];color:muted;Layout.fillWidth:true;elide:Text.ElideRight}Txt{text:fmt(modelData[1]);color:hues[index];font.pixelSize:25;font.bold:true}}
                                }
                            }
                        }
                        Card{objectName:"studioPairedPanel";visible:prepPane.tab===2&&!prepPane.dirty&&prepPane.studioSources.length>0;Layout.fillWidth:true;implicitHeight:studioLayout.implicitHeight+24;border.color:accent
                            ColumnLayout{id:studioLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:t("Paired transformation audit","Eşleştirilmiş dönüşüm denetimi");font.pixelSize:19;font.bold:true;color:accent}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Training only · exact source record IDs · explicit output lineage","Yalnızca eğitim · gerçek kaynak kayıt numaraları · açık çıktı izlenebilirliği")}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>700?3:1
                                    ColumnLayout{Layout.fillWidth:true
                                        Txt{text:t("Source feature","Kaynak özellik");color:muted}
                                        ScienceCombo{id:studioSource;objectName:"studioSource";Layout.fillWidth:true;model:prepPane.studioSources.map(function(l){return l.source});onCurrentIndexChanged:{prepPane.studioPage=0;if(studioOutput)studioOutput.currentIndex=0}}
                                    }
                                    ColumnLayout{Layout.fillWidth:true
                                        Txt{text:t("Output channel","Çıktı kanalı");color:muted}
                                        ScienceCombo{id:studioOutput;objectName:"studioOutput";Layout.fillWidth:true;model:prepPane.studioOutputs.length?prepPane.studioOutputs:[t("Removed","Çıkarıldı")];onCurrentIndexChanged:prepPane.studioPage=0}
                                    }
                                    ColumnLayout{Layout.fillWidth:true
                                        Txt{text:t("Row filter","Satır filtresi");color:muted}
                                        ScienceCombo{id:studioFilter;objectName:"studioFilter";Layout.fillWidth:true;model:[t("All","Tümü"),t("Changed / derived","Değişen / türetilen"),t("Missing","Eksik"),t("Unchanged","Değişmeyen")];onCurrentIndexChanged:prepPane.studioPage=0}
                                    }
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Applied methods: ","Uygulanan yöntemler: ")+(prepPane.studioSelected.methods||[]).map(function(m){return prepPane.titleFor(m)}).join(" → ")}
                                Txt{visible:!!prepPane.studioResult.error;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:prepPane.studioResult.error||""}
                                GridLayout{visible:prepPane.studioResult.total!==undefined;Layout.fillWidth:true;columns:prepPane.availableWidth>700?4:2
                                    Repeater{model:[[t("Training records","Eğitim kaydı"),prepPane.studioResult.total],
                                                     [prepPane.studioResult.scalar_pair?t("Changed text","Değişen metin"):t("Derived / removed","Türetilen / çıkarılan"),prepPane.studioResult.scalar_pair?(prepPane.studioResult.counts||{}).changed:((prepPane.studioResult.counts||{}).derived||0)+((prepPane.studioResult.counts||{}).removed||0)],
                                                     [t("Blank / invalid before","Önce boş / geçersiz"),prepPane.studioResult.before_missing],
                                                     [t("Blank / invalid after","Sonra boş / geçersiz"),prepPane.studioResult.after_missing]]
                                        delegate:Card{required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:65
                                            ColumnLayout{anchors.fill:parent;anchors.margins:8
                                                Txt{text:modelData[0];color:muted;Layout.fillWidth:true;elide:Text.ElideRight}
                                                Txt{text:modelData[1]===null||modelData[1]===undefined?"—":fmt(modelData[1]);font.pixelSize:20;font.bold:true;color:accent}
                                            }
                                        }
                                    }
                                }
                                Txt{visible:!prepPane.studioResult.scalar_pair;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Encoded, derived and removed channels are shown as lineage, not numeric-equivalent pairs.","Kodlanmış, türetilmiş ve çıkarılmış kanallar sayısal eşdeğer çiftler olarak değil, izlenebilirlik olarak gösterilir.")}
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"studioPrev";text:"‹";enabled:prepPane.studioPage>0;onClicked:prepPane.studioPage--}
                                    Txt{text:(prepPane.studioPage+1)+" / "+Math.max(1,Math.ceil((prepPane.studioResult.filtered||0)/25))+" · "+(prepPane.studioResult.filtered||0);Layout.fillWidth:true}
                                    Action{objectName:"studioNext";text:"›";enabled:(prepPane.studioPage+1)*25<(prepPane.studioResult.filtered||0);onClicked:prepPane.studioPage++}
                                    Action{objectName:"studioExportPairs";text:t("Export training pairs","Eğitim çiftlerini aktar");enabled:!!prepPane.studioResult.total&&!prepPane.dirty&&!backend.prepBusy;onClicked:prepPane.feedback=backend.exportStudioComparison(prepPane.studioSelected.source_index,prepPane.studioOutputs[studioOutput.currentIndex]||"")}
                                }
                                RowLayout{Layout.fillWidth:true
                                    Txt{text:"ID";Layout.preferredWidth:70;color:muted}
                                    Txt{text:t("Before","Önce");Layout.fillWidth:true;Layout.preferredWidth:1;Layout.minimumWidth:0;color:muted}
                                    Txt{text:t("After","Sonra");Layout.fillWidth:true;Layout.preferredWidth:1;Layout.minimumWidth:0;color:muted}
                                    Txt{text:t("Status","Durum");Layout.preferredWidth:110;color:muted}
                                }
                                ScrollView{Layout.fillWidth:true;Layout.preferredHeight:Math.min(310,Math.max(35,(prepPane.studioResult.rows||[]).length*34));clip:true;contentWidth:availableWidth
                                    ScrollBar.vertical:SlimBar{}
                                    ColumnLayout{width:parent.width;spacing:4
                                Repeater{model:prepPane.studioResult.rows||[]
                                    delegate:Rectangle{required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:30;color:index%2===0?bg:panel;radius:4
                                        RowLayout{anchors.fill:parent;anchors.margins:4
                                            Txt{text:String(modelData[0]);Layout.preferredWidth:66;color:muted}
                                            Txt{text:modelData[1]===""?"∅":modelData[1];Layout.fillWidth:true;Layout.preferredWidth:1;Layout.minimumWidth:0;elide:Text.ElideRight;ToolTip.visible:beforeHover.hovered;ToolTip.text:modelData[1];HoverHandler{id:beforeHover}}
                                            Txt{text:modelData[2]===null?"—":modelData[2]===""?"∅":modelData[2];Layout.fillWidth:true;Layout.preferredWidth:1;Layout.minimumWidth:0;elide:Text.ElideRight;ToolTip.visible:afterHover.hovered;ToolTip.text:modelData[2]===null?"—":modelData[2];HoverHandler{id:afterHover}}
                                            Txt{text:({"changed":t("Changed","Değişti"),"unchanged":t("Unchanged","Aynı"),"derived":t("Derived","Türetildi"),"removed":t("Removed","Çıkarıldı")})[modelData[3]]||modelData[3];Layout.preferredWidth:106;color:modelData[3]==="unchanged"?muted:accent;elide:Text.ElideRight}
                                        }
                                    }
                                }
                                    }
                                }
                                Txt{visible:!!prepPane.studioResult.histogram;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Finite matched numeric pairs: ","Sonlu eşleşen sayısal çiftler: ")+(prepPane.studioResult.numeric_pairs||0)+t(" · shared bin boundaries; original and transformed units may differ."," · ortak histogram sınırları; ham ve dönüşmüş birimler farklı olabilir.")}
                                GridLayout{visible:!!prepPane.studioResult.histogram;Layout.fillWidth:true;columns:prepPane.availableWidth>700?2:1
                                    property var hist:prepPane.studioResult.histogram||{}
                                    property real ymax:Math.max.apply(null,[1].concat(hist.before||[],hist.after||[]))
                                    id:studioHist
                                    Plot{objectName:"studioHistogramBefore";sourceChannel:"prep";heading:t("Training pairs · before","Eğitim çiftleri · önce");kind:"category";sharedYMax:studioHist.ymax;points:(studioHist.hist.before||[]).map(function(n,i){return [Number(studioHist.hist.edges[i]).toPrecision(4),n]})}
                                    Plot{objectName:"studioHistogramAfter";sourceChannel:"prep";heading:t("Training pairs · after","Eğitim çiftleri · sonra");kind:"category";sharedYMax:studioHist.ymax;points:(studioHist.hist.after||[]).map(function(n,i){return [Number(studioHist.hist.edges[i]).toPrecision(4),n]})}
                                }
                                Plot{objectName:"studioPairScatter";visible:(prepPane.studioResult.scatter||[]).length>0;sourceChannel:"prep";heading:t("Paired values","Eşleştirilmiş değerler");subtitle:t("Deterministic sample, up to 500 finite training pairs","Deterministik örnek, en çok 500 sonlu eğitim çifti");kind:"scatter";points:prepPane.studioResult.scatter||[];xLabel:t("Before","Önce");yLabel:t("After","Sonra")}
                            }
                        }
                        Card{visible:prepPane.tab===2&&!!prepPane.summary.temporal_audit;Layout.fillWidth:true;implicitHeight:temporalPanel.implicitHeight+24
                            ColumnLayout{id:temporalPanel;anchors.fill:parent;anchors.margins:12
                                Txt{text:t("Time-series frequency · training only","Zaman serisi frekansı · yalnız eğitim");font.bold:true}
                                Repeater{model:(prepPane.summary.temporal_audit||{}).series||[]
                                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.group+" · "+(modelData.regular?t("Regular","Düzenli"):t("Irregular","Düzensiz"))+" · "+t("Candidate interval (s): ","Aday aralık (sn): ")+fmt(modelData.candidate_interval_seconds)+" · "+t("Missing grid points: ","Eksik ızgara noktası: ")+fmt(modelData.missing_grid_points)}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Raw training predictors only; right-closed bins, no target aggregation or synthetic rows. Preview does not change the pipeline.","Yalnız ham eğitim girdileri; sağ kapalı aralık, hedef birleştirme ve sentetik satır yok. Önizleme akışı değiştirmez.")}
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{id:temporalFeature;model:cols;Layout.fillWidth:true}
                                    TextField{id:temporalInterval;text:"3600";validator:IntValidator{bottom:1;top:31536000} Layout.fillWidth:true}
                                    ScienceCombo{id:temporalReducer;model:["mean","last","sum"];Layout.fillWidth:true}
                                    Action{objectName:"temporalPreview";text:t("Preview bins (s)","Aralık önizle (sn)");enabled:temporalInterval.acceptableInput&&!prepPane.dirty&&!backend.prepBusy;onClicked:temporalOutput.text=JSON.stringify(backend.temporalResamplePreview(temporalFeature.currentIndex,Number(temporalInterval.text),temporalReducer.currentText),null,1)}
                                }
                                TextArea{id:temporalOutput;readOnly:true;Layout.fillWidth:true;Layout.preferredHeight:160;wrapMode:TextEdit.Wrap;color:ink}
                            }
                        }
                        Card{visible:prepPane.tab===2&&!!prepPane.summary.target;Layout.fillWidth:true;implicitHeight:previewLayout.implicitHeight+24
                            ColumnLayout{id:previewLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{id:partitionBox;objectName:"prepPartition";model:[t("Train","Eğitim"),t("Validation","Doğrulama"),t("Test","Test")];Layout.fillWidth:true;onActivated:{prepPane.partition=["train","validation","test"][currentIndex];prepPane.page=0}}
                                    Action{text:t("Before","Önce");primary:prepPane.before;onClicked:prepPane.before=true}
                                    Action{text:t("After","Sonra");primary:!prepPane.before;onClicked:prepPane.before=false}
                                    Action{text:"‹";enabled:prepPane.page>0;onClicked:prepPane.page--}
                                    Txt{text:(prepPane.page+1)+" / "+Math.max(1,Math.ceil(prepPane.view.total/25));color:muted}
                                    Action{text:"›";enabled:(prepPane.page+1)*25<prepPane.view.total;onClicked:prepPane.page++}
                                }
                                Txt{text:t("Source record ID shown for traceability; not an exported feature.","Kaynak kayıt numarası izlenebilirlik içindir; dışa aktarılan özellik değildir.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Flickable{id:prepTable;Layout.fillWidth:true;Layout.preferredHeight:Math.min(360,38+(prepPane.view.rows||[]).length*31);contentWidth:Math.max(width,88+150*(prepPane.view.columns||[]).length);contentHeight:prepRows.height;clip:true
                                    ScrollBar.vertical:SlimBar{} ScrollBar.horizontal:SlimBar{}
                                    Column{id:prepRows;width:prepTable.contentWidth
                                        Row{height:36
                                            Repeater{model:[t("Source #","Kaynak #")].concat(prepPane.view.columns||[])
                                                delegate:Rectangle{required property int index;required property string modelData;width:index===0?88:150;height:36;color:edge;Txt{anchors.fill:parent;anchors.margins:5;text:modelData;elide:Text.ElideRight;verticalAlignment:Text.AlignVCenter;font.bold:true;font.pixelSize:12}}
                                            }
                                        }
                                        Repeater{model:prepPane.view.rows||[]
                                            delegate:Row{id:pr;required property int index;required property var modelData;height:31
                                                Repeater{model:pr.modelData
                                                    delegate:Rectangle{required property int index;required property var modelData;width:index===0?88:150;height:31;color:index===0?edge:!String(modelData).trim()?(dark?"#493522":"#fff0d9"):pr.index%2?bg:panel
                                                        Txt{anchors.fill:parent;anchors.margins:5;text:String(modelData).trim()?String(modelData):"—";elide:Text.ElideRight;verticalAlignment:Text.AlignVCenter;font.pixelSize:12}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        RowLayout{Layout.fillWidth:true;visible:prepPane.tab===2&&!!prepPane.summary.target
                            Txt{text:t("Compare numeric feature (current page)","Sayısal özelliği karşılaştır (mevcut sayfa)");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                            ScienceCombo{id:compareFeature;model:prepPane.beforePage.columns||[];Layout.preferredWidth:180;currentIndex:Math.min(1,count-1)}
                        }
                        GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1;visible:prepPane.tab===2&&!!prepPane.summary.target
                            Plot{sourceChannel:"prep";heading:t("Before · ","Önce · ")+compareFeature.currentText;subtitle:t("Original numeric values · current page only","Orijinal sayısal değerler · yalnızca mevcut sayfa");kind:"scatter";points:prepPane.numericPoints(prepPane.beforePage,compareFeature.currentText);xLabel:t("Source record","Kaynak kayıt");yLabel:compareFeature.currentText}
                            Plot{sourceChannel:"prep";heading:t("After · ","Sonra · ")+compareFeature.currentText;subtitle:t("Transformed values · current page; removed/encoded features may have no series","Dönüşen değerler · mevcut sayfa; çıkarılan/kodlanan özelliklerde seri olmayabilir");kind:"scatter";points:prepPane.numericPoints(prepPane.afterPage,compareFeature.currentText);xLabel:t("Source record","Kaynak kayıt");yLabel:compareFeature.currentText}
                        }
                        Card{visible:prepPane.tab===2&&(prepPane.summary.train_distributions||[]).length>0;Layout.fillWidth:true;implicitHeight:distributionLayout.implicitHeight+24
                            ColumnLayout{id:distributionLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                RowLayout{Layout.fillWidth:true
                                    Txt{text:t("Training distributions · before / after","Eğitim dağılımları · önce / sonra");font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                    ScienceCombo{id:distFeature;objectName:"prepDistribution";model:(prepPane.summary.train_distributions||[]).map(function(d){return d.column});Layout.preferredWidth:190}
                                }
                                property var d:(prepPane.summary.train_distributions||[])[distFeature.currentIndex]||{}
                                Txt{text:t("Whole training partition · up to 12 numeric retained features · independent scales","Tüm eğitim bölümü · 12'ye kadar korunan sayısal özellik · bağımsız ölçekler");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    Plot{sourceChannel:"prep";heading:t("Before histogram","Önce histogram");points:(distributionLayout.d.before||{}).hist||[];histEnd:(distributionLayout.d.before||{}).end||0;histConstant:!!(distributionLayout.d.before||{}).constant;xLabel:distFeature.currentText;yLabel:t("Count","Adet")}
                                    Plot{sourceChannel:"prep";heading:t("After histogram","Sonra histogram");points:(distributionLayout.d.after||{}).hist||[];histEnd:(distributionLayout.d.after||{}).end||0;histConstant:!!(distributionLayout.d.after||{}).constant;xLabel:distFeature.currentText;yLabel:t("Count","Adet")}
                                    Plot{sourceChannel:"prep";heading:t("Before box plot","Önce kutu grafiği");kind:"box";points:(distributionLayout.d.before||{}).box||[];yLabel:distFeature.currentText}
                                    Plot{sourceChannel:"prep";heading:t("After box plot","Sonra kutu grafiği");kind:"box";points:(distributionLayout.d.after||{}).box||[];yLabel:distFeature.currentText}
                                }
                            }
                        }
                        Card{visible:prepPane.tab===2&&!prepPane.dirty&&!!prepPane.summary.missingness_graphics;Layout.fillWidth:true;implicitHeight:missingCharts.implicitHeight+24
                            ColumnLayout{id:missingCharts;anchors.fill:parent;anchors.margins:12;spacing:8
                                property var data:prepPane.summary.missingness_graphics||{}
                                property var selected:(data.columns||[])[missingFeature.currentIndex]||{}
                                property real kdeMax: selected.kde ? Math.max.apply(null,selected.kde.before.concat(selected.kde.after)) : 0
                                Txt{text:t("Paired missingness · training only","Eşleştirilmiş eksiklik · yalnızca eğitim");font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                ScienceCombo{id:missingFeature;objectName:"prepMissingFeature";Layout.fillWidth:true;model:(missingCharts.data.columns||[]).map(function(d){return d.column})}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Paired rows: ","Eşleşen satırlar: ")+(missingCharts.data.paired_rows||0)+" · "+t("Removed rows: ","Çıkarılan satırlar: ")+(missingCharts.data.removed_rows||0)}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Missing before / after: ","Eksik önce / sonra: ")+(missingCharts.selected.before_missing||0)+" / "+(missingCharts.selected.after_missing||0)}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    Plot{sourceChannel:"prep";heading:t("Before KDE","Önce KDE");sharedYMax:missingCharts.kdeMax;kind:"line";points:((missingCharts.selected.kde||{}).grid||[]).map(function(x,i){return [x,missingCharts.selected.kde.before[i]]})}
                                    Plot{sourceChannel:"prep";heading:t("After KDE","Sonra KDE");sharedYMax:missingCharts.kdeMax;kind:"line";points:((missingCharts.selected.kde||{}).grid||[]).map(function(x,i){return [x,missingCharts.selected.kde.after[i]]})}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Variance ratio: ","Varyans oranı: ")+(missingCharts.selected.variance_ratio==null?t("Undefined","Tanımsız"):Number(missingCharts.selected.variance_ratio).toPrecision(5))+" · "+t("KDE panels use a shared vertical scale.","KDE panelleri ortak dikey ölçek kullanır.")}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Missingness matrix · first 200 paired rows (amber = missing)","Eksiklik matrisi · ilk 200 eşleşen satır (turuncu = eksik)")}
                                Repeater{model:["before","after"]
                                    delegate:ColumnLayout{required property string modelData;Layout.fillWidth:true
                                        Txt{text:modelData==="before"?t("Before","Önce"):t("After","Sonra")}
                                        Canvas{id:missingMatrix;Layout.fillWidth:true;Layout.preferredHeight:180
                                            property var cells:(missingCharts.data.matrix||{})[parent.modelData]||[]
                                            property bool darkTheme:win.dark
                                            onCellsChanged:requestPaint()
                                            onDarkThemeChanged:requestPaint()
                                            onWidthChanged:requestPaint()
                                            onHeightChanged:requestPaint()
                                            onPaint:{var c=getContext("2d");c.clearRect(0,0,width,height);if(!cells.length||!cells[0].length)return;var w=width/cells[0].length,h=height/cells.length;for(var r=0;r<cells.length;r++)for(var j=0;j<cells[r].length;j++){c.fillStyle=cells[r][j]?"#d97706":(darkTheme?"#176b68":"#b4ded8");c.fillRect(j*w,r*h,w,h)}}
                                        }
                                    }
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:((missingCharts.data.matrix||{}).columns||[]).join(" · ");color:muted}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Pearson correlation change · descriptive, first 32 pairs","Pearson korelasyon değişimi · betimsel, ilk 32 çift")}
                                Repeater{model:(missingCharts.data.correlations||[]).slice(0,32)
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.x+" / "+modelData.y+": "+(modelData.before==null?"—":Number(modelData.before).toFixed(3))+" → "+(modelData.after==null?"—":Number(modelData.after).toFixed(3))+" · Δ "+(modelData.delta==null?"—":Number(modelData.delta).toFixed(3))+" · n="+modelData.before_n+" / "+modelData.after_n}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Gaussian MICE: experimental backend only; not an integrated training option.","Gaussian MICE: deneysel backend; entegre eğitim seçeneği değil.")}

                            }
                        }
                        Card{visible:prepPane.tab===2&&!prepPane.dirty&&(prepPane.summary.encoding_graphics||[]).length>0;Layout.fillWidth:true;implicitHeight:encodingCharts.implicitHeight+24
                            ColumnLayout{id:encodingCharts;anchors.fill:parent;anchors.margins:12;spacing:8
                                property var chartData:prepPane.summary.encoding_graphics||[]
                                property var selected:chartData[encodingFeature.currentIndex]||{}
                                property real maxCount:Math.max.apply(null,[1].concat(selected.before||[],selected.after||[]))
                                Txt{text:t("Encoding / scaling distributions","Kodlama / ölçekleme dağılımları");font.bold:true;color:accent}
                                ScienceCombo{id:encodingFeature;Layout.fillWidth:true;model:encodingCharts.chartData.map(function(d){return d.column})}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Training pairs: ","Eğitim çiftleri: ")+(encodingCharts.selected.paired||0)+t(" · excluded: "," · hariç: ")+(encodingCharts.selected.excluded||0)}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    Plot{sourceChannel:"prep";heading:t("Before histogram","Önce histogram");kind:"category";sharedYMax:encodingCharts.maxCount;points:(encodingCharts.selected.before||[]).map(function(n,i){return [Number(encodingCharts.selected.edges[i]).toPrecision(4),n]})}
                                    Plot{sourceChannel:"prep";heading:t("After histogram","Sonra histogram");kind:"category";sharedYMax:encodingCharts.maxCount;points:(encodingCharts.selected.after||[]).map(function(n,i){return [Number(encodingCharts.selected.edges[i]).toPrecision(4),n]})}
                                }
                            }
                        }
                        Card{id:scientificAuditCard;objectName:"scientificAuditPanel";visible:prepPane.tab===3;Layout.fillWidth:true;implicitHeight:scientificAuditLayout.implicitHeight+24;border.color:accent
                            ColumnLayout{id:scientificAuditLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:t("Scientific Advisor & Provenance","Bilimsel Danışman ve İzlenebilirlik");font.bold:true;font.pixelSize:19;color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Training-only guidance • current run identities • review, not approval","Yalnız eğitim önerileri • güncel deney kimlikleri • inceleme, onay değil")}
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"refreshScientificAudit";primary:true;Layout.fillWidth:true;text:t("Generate current audit","Güncel denetim oluştur");enabled:!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:prepPane.scientificReceipt=backend.scientificAudit()}
                                    Action{objectName:"exportScientificAudit";text:t("Export JSON","JSON aktar");enabled:!!prepPane.scientificReceipt.receipt_sha256&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:prepPane.feedback=backend.exportScientificAudit(prepPane.scientificReceipt.receipt_sha256)}
                                }
                                Txt{visible:!!prepPane.scientificReceipt.error;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:prepPane.scientificReceipt.error||""}
                                Txt{visible:!prepPane.scientificReceipt.receipt_sha256&&!prepPane.scientificReceipt.error;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Fit the current draft, then generate an audit. Changes invalidate the displayed receipt.","Güncel taslağı fit edip denetim oluşturun. Değişiklikler görünen kaydı geçersiz kılar.")}
                                GridLayout{visible:!!prepPane.scientificReceipt.receipt_sha256;Layout.fillWidth:true;columns:prepPane.availableWidth>=700?3:1
                                    Repeater{model:[["critical",t("Critical risk indicators","Kritik risk işaretleri")],["review",t("Review items","İncelenecekler")],["info",t("Scientific notes","Bilimsel notlar")]]
                                        Card{required property var modelData;Layout.fillWidth:true;implicitHeight:64
                                            ColumnLayout{anchors.fill:parent;anchors.margins:8
                                                Txt{text:modelData[1];color:muted;font.pixelSize:12}
                                                Txt{text:(prepPane.scientificReceipt.advice||[]).filter(function(a){return a.severity===modelData[0]}).length;font.bold:true;font.pixelSize:23;color:modelData[0]==="critical"?hues[2]:accent}
                                            }
                                        }
                                    }
                                }
                                Repeater{model:prepPane.scientificReceipt.advice||[]
                                    Card{required property var modelData;Layout.fillWidth:true;implicitHeight:adviceContent.implicitHeight+16;border.color:modelData.severity==="critical"?hues[2]:edge
                                        ColumnLayout{id:adviceContent;anchors.fill:parent;anchors.margins:8
                                            Txt{font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap;text:({critical:t("Critical review","Kritik inceleme"),review:t("Review","İnceleme"),info:t("Information","Bilgi")})[modelData.severity];color:modelData.severity==="critical"?hues[2]:accent}
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:turkish?modelData.tr:modelData.en}
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;font.pixelSize:12;text:JSON.stringify(modelData.evidence)}
                                        }
                                    }
                                }
                                Txt{visible:!!prepPane.scientificReceipt.receipt_sha256;Layout.fillWidth:true;font.bold:true;color:accent;text:t("Run lineage · current session","Deney zinciri · güncel oturum")}
                                Repeater{model:prepPane.scientificReceipt.ledger||[]
                                    RowLayout{required property var modelData;Layout.fillWidth:true
                                        Txt{Layout.preferredWidth:95;text:({prep:t("Pipeline","İşlem akışı"),model:t("Model","Model"),comparison:t("Arena","Arena"),cnn:"CNN",multi:t("Multi-target","Çoklu hedef"),validation:t("Validation","Doğrulama"),science:t("Science","Bilim"),search:t("Search","Arama")})[modelData.channel]||modelData.channel||"—"}
                                        Txt{Layout.fillWidth:true;elide:Text.ElideRight;text:(modelData.run_id||"—");color:muted;font.pixelSize:12}
                                        Txt{text:win.workflowLabel(modelData.channel);color:modelData.status==="CURRENT"?accent:muted;Layout.preferredWidth:145;wrapMode:Text.Wrap}
                                    }
                                }
                                Txt{visible:!!prepPane.scientificReceipt.receipt_sha256;Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Pipeline approval: ","Akış onayı: ")+(prepPane.scientificReceipt.pipeline_approval_id?t("Recorded","Kaydedildi"):t("Not approved","Onaylanmadı"))+"  ·  "+t("Validation approval: ","Doğrulama onayı: ")+(prepPane.scientificReceipt.validation_approval_id?t("Recorded","Kaydedildi"):t("Not approved","Onaylanmadı"))}
                                Txt{visible:!!prepPane.scientificReceipt.receipt_sha256;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;font.pixelSize:12;text:"SHA-256: "+(prepPane.scientificReceipt.receipt_sha256||"")}
                            }
                        }
                        Card{visible:prepPane.tab===3&&!!prepPane.summary.target;Layout.fillWidth:true;implicitHeight:leakageAuditLayout.implicitHeight+24;border.color:accent
                            ColumnLayout{id:leakageAuditLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:t("Leakage controls","Veri sızıntısı kontrolleri");font.bold:true;font.pixelSize:17;color:accent}
                                Txt{text:(prepPane.summary.fit_scope==="train_only"?t("✓ Train-only fitting","✓ Yalnızca eğitimde fit"):t("✓ Train fit + partition-local ordered operations","✓ Eğitimde fit + bölüm içi sıralı işlemler"))+t(" · protected target · 0 cross-partition raw groups"," · korunan hedef · bölümler arası ham grup çakışması 0");Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent}
                                Txt{text:t("Raw group isolation is not a guarantee against every form of leakage. Review timestamps, target proxies, identifier columns and domain groups.","Ham grup ayrımı tüm veri sızıntısı türlerini garanti etmez. Zaman damgalarını, hedef vekillerini, kimlik sütunlarını ve alan gruplarını inceleyin.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{visible:!!prepPane.summary.retrospective_future_values;text:t("WARNING: future-value fill used. Not valid for forecasting.","UYARI: gelecek değerlerle doldurma kullanıldı. Tahmin için geçerli değildir.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true}
                                Txt{visible:prepPane.summary.split_mode==="stratified";text:t("Actual class counts (groups kept whole)","Gerçekleşen sınıf sayıları (gruplar korunur)")+": "+JSON.stringify(prepPane.summary.class_counts||{},null,2);Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{text:t("Leakage risk flags · training only","Sızıntı risk işaretleri · yalnızca eğitim");font.bold:true;color:accent}
                                Repeater{model:prepPane.summary.leakage_flags||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:modelData.column+" · "+(modelData.kind==="exact_target_copy"?t("Exact target copy","Hedefin birebir kopyası"):t("Unique values: review identifier/proxy","Tekil değerler: kimlik/vekil kontrolü"))}
                                }
                                Txt{text:t("Source → output lineage","Kaynak → çıktı izlenebilirliği");font.bold:true;color:accent}
                                Repeater{model:prepPane.summary.source_output_lineage||[]
                                    delegate:RowLayout{required property var modelData;Layout.fillWidth:true
                                        Txt{text:modelData.source;Layout.preferredWidth:160;wrapMode:Text.Wrap;font.bold:true}
                                        Txt{text:(modelData.primary_outputs||[]).concat(modelData.derived_outputs||[]).join(" · ")||t("Removed","Çıkarıldı");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                        Txt{text:({target:t("Target","Hedef"),group:t("Group","Grup"),timestamp:t("Timestamp","Zaman"),identifier:t("Identifier","Kimlik"),excluded:t("Excluded","Hariç"),predictor:t("Predictor","Girdi")})[modelData.role]||modelData.role;Layout.preferredWidth:105;wrapMode:Text.Wrap;color:accent}
                                    }
                                }
                                Txt{text:t("Detailed imputation / encoding diagnostics","Ayrıntılı doldurma / kodlama tanıları");font.bold:true;color:accent}
                                Repeater{model:prepPane.dirty?[]:((prepPane.summary.imputation_policies||{})[prepPane.workflowMode]||{}).suggestions||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.column+" · "+prepPane.titleFor(modelData.method)+" · "+modelData.missing+" · "+t("Review only","Yalnız inceleme")}
                                }
                                Repeater{model:prepPane.dirty?[]:((prepPane.summary.encoding_policies||{})[prepPane.workflowMode]||{}).suggestions||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:prepPane.titleFor(modelData.method)+" · "+t("Feature index: ","Özellik indeksi: ")+modelData.column_index+" · "+t("Review only","Yalnız inceleme")}
                                }
                                Repeater{model:prepPane.dirty?[]:((prepPane.summary.encoding_policies||{})[prepPane.workflowMode]||{}).diagnostics||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.column+" · "+modelData.kind+" · "+t("Missing: ","Eksik: ")+modelData.missing}
                                }
                                Action{objectName:"copyPrepManifest";text:t("Copy pipeline manifest","İşlem manifestini kopyala");enabled:!prepPane.dirty;onClicked:prepPane.feedback=backend.copyPrepManifest(turkish)?t("✓ Manifest copied","✓ Manifest kopyalandı"):t("Copy failed","Kopya başarısız")}
                                Txt{text:t("Training blank-cell counts · first 16 source features","Eğitim boş hücre sayıları · ilk 16 kaynak özellik");font.bold:true;color:accent}
                                Repeater{model:prepPane.summary.train_blank_by_feature||[]
                                    delegate:RowLayout{required property var modelData;Layout.fillWidth:true
                                        Txt{text:modelData.column;Layout.preferredWidth:150;elide:Text.ElideRight}
                                        Rectangle{Layout.fillWidth:true;implicitHeight:12;radius:4;color:edge
                                            Rectangle{height:parent.height;width:parent.width*Math.min(1,Number(modelData.before)/Math.max(1,prepPane.summary.counts.train));color:hues[2];radius:4}
                                        }
                                        Txt{text:String(modelData.before)+" → "+(modelData.after===null?t("removed/encoded","çıkarıldı/kodlandı"):String(modelData.after));Layout.preferredWidth:155;elide:Text.ElideRight;color:muted}
                                    }
                                }
                                Repeater{model:prepPane.summary.steps||[]
                                    delegate:Card{required property var modelData;Layout.fillWidth:true;implicitHeight:stepAudit.implicitHeight+20
                                        ColumnLayout{id:stepAudit;anchors.fill:parent;anchors.margins:10
                                            Txt{text:modelData.column+"  ·  "+prepPane.titleFor(modelData.method);font.bold:true;color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                            Txt{text:t("Fit scope: ","Fit kapsamı: ")+modelData.fit_scope;color:muted}
                                            Txt{text:JSON.stringify(modelData,null,2);Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:12}
                                        }
                                    }
                                }
                                Txt{text:"SHA-256: "+(prepPane.summary.source_sha256||"");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;font.pixelSize:12}
                            }
                        }
                        GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1;visible:!!prepPane.summary.target
                            Plot{sourceChannel:"prep";heading:t("Actual split counts","Gerçekleşen bölüm sayıları");subtitle:t("Whole groups are never split","Gruplar hiçbir zaman bölünmez");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.counts||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.counts||{}).validation||0],[t("Test","Test"),(prepPane.summary.counts||{}).test||0]]}
                            Plot{sourceChannel:"prep";heading:t("Original blank feature cells","Orijinal boş özellik hücreleri");subtitle:t("Before pipeline · same retained source records","İşlem öncesi · aynı korunan kaynak kayıtları");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.before_missing_feature_cells||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.before_missing_feature_cells||{}).validation||0],[t("Test","Test"),(prepPane.summary.before_missing_feature_cells||{}).test||0]]}
                            Plot{sourceChannel:"prep";heading:t("Remaining blank feature cells","Kalan boş özellik hücreleri");subtitle:t("After pipeline · audit only","İşlem sonrası · yalnızca denetim");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.missing_feature_cells||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.missing_feature_cells||{}).validation||0],[t("Test","Test"),(prepPane.summary.missing_feature_cells||{}).test||0]]}
                        }

                    }
                }
            }
            ScrollView {
                id: modelPane
                objectName: "modelPane"
                onVisibleChanged: if (visible && contentItem) contentItem.contentY=0
                visible: win.modelPage; Layout.fillWidth:true; Layout.fillHeight:true; clip:true;contentWidth:availableWidth
                ScrollBar.vertical:SlimBar{}
                ScrollBar.horizontal:SlimBar{policy:ScrollBar.AlwaysOff}
                property int tab:0
                onTabChanged: if (contentItem) contentItem.contentY=0
                property var d:backend.modelSummary
                property var charts:modelPane.d.charts||({})
                readonly property real imbalanceAxisMax: Math.max.apply(null,[1].concat((charts.imbalance_before||[]).map(function(v){return v[1]}),(charts.imbalance_after||[]).map(function(v){return v[1]})))
                property var metadata:backend.prepSummary
                property var fittedFeatures: (metadata.output_columns||[]).filter(function(c,i){return i!==metadata.target_output_index && c!==metadata.group_column && c!==metadata.timestamp_column})
                property string notice:""
                property string taskKey: taskModel.currentIndex===0?"regression":"classification"
                property var catalog: backend.modelSpecs(taskKey)
                property var discovery: backend.unifiedSpecs(taskKey)
                property var categoryKeys: ["","","","linear","kernel","neighbors","probabilistic","tree","ensemble","boosting","neural","sequence"]
                property var filtered: discovery.filter(function(m){var i=familyFilter.currentIndex,q=modelSearch.text.trim().toLowerCase();return (i<=0 || i===1&&m.family==="classical" || i===2&&m.family==="deep" || i>=3&&m.category===categoryKeys[i]) && (m.label.toLowerCase().indexOf(q)>=0||m.key.indexOf(q)>=0)})
                property var filteredTabular: filtered.filter(function(m){return m.protocol==="tabular"})
                property var lockedSelection: backend.selectionProtocol
                property bool searchAuto: false
                property bool searchInitialized: false
                property string searchTaskKey: searchTask.currentIndex===0?"regression":"classification"
                property var searchCatalog: backend.modelSpecs(searchTaskKey)
                property var searchAutoModels: []
                property var searchNames: searchAuto?searchAutoModels:(searchCatalog[searchModel.currentIndex]?[searchCatalog[searchModel.currentIndex].key]:[])
                property var searchResult: backend.searchSummary
                property var searchTrials: searchResult.trials||[]
                property bool searchCurrent: win.workflow.search==="CURRENT"
                property var winningTrial: searchTrials.find(function(v){return v.trial_id===searchResult.best_trial})||({})
                property string searchExportMessage:""
                readonly property string searchSignature: JSON.stringify([win.p.sha256||"",searchAuto,searchTaskKey,searchNames,searchStrategy.currentIndex,searchObjective.currentIndex,searchBudget.currentIndex,searchSeed.text,searchPrune.checked,searchPatience.currentIndex,searchSpace.text])
                onSearchSignatureChanged: win.syncWorkflow("search",searchSignature)
                function refreshSearchDraft(){
                    if(searchSpace&&!win.localeSwitching)searchSpace.text=backend.searchPreset(searchTaskKey,searchNames)
                }
                function resetSearchTask(){
                    if(win.localeSwitching)return
                    searchAutoModels=searchTaskKey==="regression"?["ridge","rf","linear"]:["logistic","rf","tree"]
                    searchModel.currentIndex=searchTaskKey==="regression"?1:0
                    searchObjective.currentIndex=searchTaskKey==="regression"?1:0
                    refreshSearchDraft()
                }
                function openSearch(auto){
                    win.openModels()
                    var changed=!searchInitialized||searchAuto!==auto
                    searchAuto=auto;tab=auto?10:9
                    if(changed){
                        searchInitialized=true
                        searchTask.currentIndex=taskKey==="regression"?0:1
                        resetSearchTask()
                        if(!auto&&modelKey){
                            var idx=searchCatalog.findIndex(function(v){return v.key===modelKey})
                            if(idx>=0)searchModel.currentIndex=idx
                        }
                        if(auto&&compareMode.checked&&comparisonModels.length>=2&&comparisonModels.length<=8)searchAutoModels=comparisonModels.slice()
                        refreshSearchDraft()
                    }
                }
                function runSearch(){
                    win.syncWorkflow("search",searchSignature)
                    backend.runSearch(searchTaskKey,searchAuto?"AUTOML":"HPO",["grid","random","bayesian"][searchStrategy.currentIndex],
                                      searchObjective.currentText,searchNames,searchSpace.text,Number(searchBudget.currentText),
                                      Number(searchSeed.text),searchPrune.checked,searchAuto?0:Number(searchPatience.currentText))
                }
                property var stagedSelection: backend.stagedSelections[compareMode.checked?"comparison":"model"]||({})
                property string selectionFeedback:""
                function stageSelection(forceCV){
                    var p=lockedSelection, mode=!forceCV&&stageProtocolChoice.currentIndex===1?"holdout":p.mode
                    var mi=modeKeys.indexOf(mode),ki=[2,3,4,5,6,7,8,9,10].indexOf(p.k),gi=[0,1,2,3,5,10,20,50].indexOf(mode==="walk"||mode==="sliding"?p.gap:0)
                    if(mi<0||ki<0||gi<0||mode==="nested"){selectionFeedback=t("Select a supported locked validation protocol or holdout.","Desteklenen kilitli doğrulama protokolünü veya holdout seçin.");return false}
                    validationMode.currentIndex=mi;foldCount.currentIndex=ki;modelSeed.text=String(p.seed);gapCount.currentIndex=gi
                    win.syncWorkflow(compareMode.checked?"comparison":"model",compareMode.checked?comparisonSignature:runSignature)
                    var result=backend.stageModelSelection(taskKey,compareMode.checked?comparisonConfig():[{name:modelKey,params:singleConfig()}],compareMode.checked?comparisonMetrics:[],compareMode.checked,mode,Number(foldCount.currentText),Number(modelSeed.text),(mode==="walk"||mode==="sliding")?Number(gapCount.currentText):0,featureEnabled.checked?featureDraft.text:"",featureEnabled.checked?featureApproval:"")
                    selectionFeedback=result.error||""
                    return result.status==="READY"
                }
                readonly property bool lockedCvReady: backend.workflowAuditApproved && !!lockedSelection.validation_id && ["test","holdout","nested"].indexOf(lockedSelection.mode)<0 && !prepPane.dirty && !backend.prepBusy && !backend.busy && !backend.scienceBusy
                readonly property bool manualQueueReady: lockedCvReady && !featureEnabled.checked && stagedSelection.status==="READY" && stagedSelection.mode===lockedSelection.mode && stagedSelection.k===lockedSelection.k && stagedSelection.seed===lockedSelection.seed && stagedSelection.gap===lockedSelection.gap
                function skipSearch(){
                    if(!lockedCvReady||featureEnabled.checked)return
                    stageProtocolChoice.currentIndex=0
                    if(stageSelection(true))win.openTraining(false)
                }
                function selectVisibleModels(){var a=comparisonModels.slice();filteredTabular.forEach(function(m){if(a.indexOf(m.key)<0)a.push(m.key)});comparisonModels=a}
                property var selectedSpec: filtered[algorithm.currentIndex] || null
                readonly property bool sequenceSelected: !!selectedSpec&&selectedSpec.protocol==="sequence"
                onSequenceSelectedChanged: if(!win.localeSwitching&&sequenceSelected&&showMultiTarget)showMultiTarget.checked=false
                property bool allSingleMetrics: true
                property var singleMetrics: []
                readonly property var singleMetricChoices: sequenceSelected?(taskKey==="regression"?["MAE","RMSE"]:["Accuracy"]):backend.comparisonMetrics(taskKey).filter(function(k){return k!=="fit_ms"&&k!=="predict_ms"}).concat(taskKey==="regression"?["Adjusted R²","Huber (δ=1)","Pinball Loss"]:["PR-AUC (trapezoid)","Cohen's Kappa","Brier Score"])
                function metricDisplayed(key,resultTask){return resultTask!==taskKey||allSingleMetrics||singleMetrics.indexOf(key)>=0}
                function selectSingleMetric(key,checked){
                    var a=allSingleMetrics?singleMetricChoices.slice():singleMetrics.slice()
                    allSingleMetrics=false
                    singleMetrics=checked?(a.indexOf(key)<0?a.concat([key]):a):a.filter(function(k){return k!==key})
                }
                property var modelKeys: catalog.map(function(m){return m.key})
                property string modelKey: selectedSpec && selectedSpec.protocol==="tabular" ? selectedSpec.key : ""
                property var fields: modelKey ? selectedSpec.parameters : []
                property var values: ({})
                onModelKeyChanged: if(!win.localeSwitching)values=({})
                onTaskKeyChanged: if(!win.localeSwitching){ values=({}); comparisonModels=[]; comparisonMetrics=[]; comparisonParams=({});allSingleMetrics=true;singleMetrics=[] }
                property var comparisonModels: []
                property var comparisonMetrics: []
                property var comparisonParams: ({})
                readonly property string comparisonSignature: JSON.stringify([win.p.sha256||"",taskKey,comparisonModels,comparisonMetrics,comparisonParams,validationMode.currentIndex,foldCount.currentIndex,modelSeed.text,gapCount.currentIndex,featureEnabled.checked,featureDraft.text,featureApproval,imbalanceMethod.currentIndex,(imbalanceK.currentIndex+1)])
                onComparisonSignatureChanged: win.syncWorkflow("comparison",comparisonSignature)
                readonly property bool comparisonStale: win.workflow.comparison==="STALE"
                readonly property string multiSignature: JSON.stringify([win.p.sha256||"",prepPane.multiRoleRevision,prepPane.identifierColumn,groupBox.currentIndex,timestampBox.currentIndex,modeBox.currentIndex,multiTask.currentIndex,multiAlgorithm.currentText])
                onMultiSignatureChanged: win.syncWorkflow("multi",multiSignature)

                function comparisonValue(key,f){var p=comparisonParams[key]||{};return p[f.key]===undefined?f.default:p[f.key]}
                function setComparisonValue(key,f,v){var next=Object.assign({},comparisonParams);var p=Object.assign({},next[key]||{});p[f.key]=v;next[key]=p;comparisonParams=next}
                function comparisonConfig(){return comparisonModels.map(function(key){var spec=catalog.find(function(m){return m.key===key});var p={};spec.parameters.forEach(function(f){var v=comparisonValue(key,f);p[f.key]=f.kind==="choice"?v:Number(v)});if(modelPane.imbalanceActive)p.imbalance=modelPane.imbalanceConfig();return {name:key,params:p}})}
                function comparisonValid(){return comparisonModels.every(function(key){var spec=catalog.find(function(m){return m.key===key});return spec&&(key!=="lgbm"||Number(comparisonValue(key,spec.parameters.find(function(f){return f.key==="num_leaves"})))<=Math.pow(2,Number(comparisonValue(key,spec.parameters.find(function(f){return f.key==="max_depth"})))))&&spec.parameters.every(function(f){var v=comparisonValue(key,f);return f.kind==="choice"?f.choices.indexOf(v)>=0:String(v).trim()!==""&&isFinite(Number(v))&&Number(v)>=f.minimum&&Number(v)<=f.maximum&&(f.kind!=="integer"||Math.floor(Number(v))===Number(v))})})}
                function toggleChoice(items,key,checked){return checked?items.concat([key]):items.filter(function(x){return x!==key})}
                property var modeKeys:["holdout","kfold","stratified","group","walk","test","stratified_group","sliding","monte_carlo","loo","repeated","nested"]
                function valueFor(f){return values[f.key]===undefined?f.default:values[f.key]}
                function setValue(k,v){var next=Object.assign({},values);next[k]=v;values=next;testConfirm.checked=false}
                function validParameters(){
                    for(var i=0;i<fields.length;i++){
                        var f=fields[i],v=valueFor(f)
                        if(f.kind==="choice"){if(f.choices.indexOf(v)<0)return false}
                        else if(String(v).trim()===""||!isFinite(Number(v))||Number(v)<f.minimum||Number(v)>f.maximum||(f.kind==="integer"&&Math.floor(Number(v))!==Number(v)))return false
                    }
                    if(modelKey==="lgbm"){
                        var depth=4, leaves=15
                        for(var j=0;j<fields.length;j++){if(fields[j].key==="max_depth")depth=Number(valueFor(fields[j]));if(fields[j].key==="num_leaves")leaves=Number(valueFor(fields[j]))}
                        if(leaves>Math.pow(2,depth))return false
                    }
                    return modelKey!==""
                }
                property string featureApproval: ""
                readonly property bool featureCvSupported: [1,2,3,4,6,7].indexOf(validationMode.currentIndex)>=0
                readonly property string featureContext: JSON.stringify([win.p.sha256||"",backend.approvedProtocolId,backend.pipelineStatus,prepPane.dirty])
                onFeatureContextChanged: featureApproval=""
                readonly property string runSignature: JSON.stringify([win.p.sha256||"",taskKey,modelKey,fields.map(function(f){return [f.key,valueFor(f)]}),validationMode.currentIndex,foldCount.currentIndex,modelSeed.text,gapCount.currentIndex,featureEnabled.checked,featureDraft.text,featureApproval,imbalanceMethod.currentIndex,(imbalanceK.currentIndex+1)])
                readonly property bool resultStale: win.workflow.model==="STALE"
                onRunSignatureChanged: {
                    if(testConfirm&&!win.localeSwitching)testConfirm.checked=false
                    win.syncWorkflow("model",runSignature)
                }
                readonly property var imbalanceKeys: ["none","random_over","random_under","smote","smotenc","adasyn","class_weight"]
                readonly property bool imbalanceActive: taskKey==="classification" && imbalanceMethod.currentIndex>0
                function imbalanceConfig(){return {method:imbalanceKeys[imbalanceMethod.currentIndex],k_neighbors:(imbalanceK.currentIndex+1)}}
                readonly property bool imbalanceValid: !imbalanceActive || (!featureEnabled.checked && validationMode.currentIndex!==11 && (compareMode.checked?comparisonModels.indexOf("dnn")<0:modelKey!=="dnn") && (imbalanceMethod.currentIndex===6 || ([3,4,6,7].indexOf(validationMode.currentIndex)<0 && !metadata.group_column && !metadata.timestamp_column && ["ordered","chronological"].indexOf(metadata.split_mode)<0)) && (imbalanceMethod.currentIndex!==6 || (compareMode.checked?comparisonModels.indexOf("knn")<0:modelKey!=="knn")))
                function singleConfig(){
                    var cfg={}
                    for(var i=0;i<fields.length;i++){var f=fields[i];cfg[f.key]=f.kind==="choice"?valueFor(f):Number(valueFor(f))}
                    if(imbalanceActive)cfg.imbalance=imbalanceConfig()
                    return cfg
                }
                function run(){
                    notice=""
                    win.syncWorkflow("model",runSignature)
                    var cfg=singleConfig()
                    if(featureEnabled.checked){
                        if(!featureApproval || !featureCvSupported)return
                        backend.runFeatureModelConfigured(taskKey,modelKey,modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),(validationMode.currentIndex===4||validationMode.currentIndex===7)?Number(gapCount.currentText):0,cfg,testConfirm.checked,featureDraft.text,featureApproval)
                    }else{
                    backend.runModelConfigured(taskKey,modelKey,modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),(validationMode.currentIndex===4||validationMode.currentIndex===7)?Number(gapCount.currentText):0,cfg,testConfirm.checked)
                    }
                    testConfirm.checked=false
                    tab=1
                }
                Connections{target:win;function onPChanged(){modelPane.tab=0;modelPane.notice="";testConfirm.checked=false}}
                ColumnLayout{
                    width:modelPane.availableWidth;spacing:12
                    Item{height:4}
                    Txt{text:t("MODELLING / RESEARCH STUDIO","MODELLEME / ARAŞTIRMA STÜDYOSU");color:muted;font.pixelSize:12}
                    RowLayout{
                        Layout.fillWidth:true
                        Txt{text:modelPane.tab===9?t("Hyperparameter Optimization","Hiperparametre Optimizasyonu"):modelPane.tab===10?t("AutoML Engine","AutoML Motoru"):modelPane.tab===6?t("Experiments","Deneyler"):modelPane.tab===7?t("Report Center","Rapor Merkezi"):modelPane.tab===5?t("Model Advisor","Model Danışmanı"):modelPane.tab===8||win.arenaPage&&modelPane.tab===0?t("Model Arena","Model Arenası"):modelPane.tab===0?t("Model Selection","Model Seçimi"):t("Training Studio","Eğitim Stüdyosu");font.pixelSize:28;font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap}
                        Action { objectName:"openSequenceArena";visible: win.arenaPage||modelPane.tab===8; text: t("Sequence Arena", "Zamansal Arena"); enabled: !backend.prepBusy&&!backend.cnnBusy; onClicked: win.openTraining(true) }
                        Action{visible:modelPane.tab===0;text:t("‹ Preprocessing","‹ Ön İşleme");onClicked:{win.modelPage=false;win.prepPage=true}}
                        Action{visible:modelPane.tab!==0;text:t("‹ Model Selection","‹ Model Seçimi");enabled:!backend.prepBusy;onClicked:win.openModels()}
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;color:backend.workflowAuditApproved?accent:hues[2];text:backend.workflowAuditApproved?t("Tabular scientific approval is current.","Tabular bilimsel onay güncel."):t("Tabular candidate registration, search and training require scientific approval. Sequence / multi-target use separate protocols.","Tabular aday kaydı, arama ve eğitim için bilimsel onay gerekir. Zamansal / çoklu hedef ayrı protokoller kullanır.") }
                        Action { objectName:"returnToAuditApproval";visible:!backend.workflowAuditApproved;text:t("Review approval","Onayı incele");onClicked:win.openAuditApproval() }
                    }
                    Rectangle{
                        Layout.fillWidth:true;Layout.preferredHeight:72;radius:12;clip:true;color:dark?"#10182e":"#f5f7ff";border.color:effects?neon:edge
                        Canvas{id:modelAurora;objectName:"modelAuroraWave";width:parent.width*2;height:parent.height*2;scale:.5;transformOrigin:Item.TopLeft;visible:win.effects
                            antialiasing:true;onWidthChanged:requestPaint();onHeightChanged:requestPaint();onVisibleChanged:if(visible)requestPaint()
                            Connections{target:win;function onDarkChanged(){modelAurora.requestPaint()}}
                            onPaint:{
                                var c=getContext("2d");c.resetTransform();c.clearRect(0,0,width,height);c.scale(2,2);var w=width/2,h=height/2
                                for(var i=0;i<18;i++){var g=c.createLinearGradient(0,0,w,0);g.addColorStop(0,"transparent");g.addColorStop(.35,win.dark?"#845dff":"#9671e8");g.addColorStop(.7,win.dark?"#19f9e5":"#20b9c5");g.addColorStop(1,win.dark?"#ea70ff":"#c37de5");c.strokeStyle=g;c.globalAlpha=win.dark?.30:.19;c.lineWidth=2+i*.5;c.beginPath();c.moveTo(w*.2,h*.9+i*2);c.bezierCurveTo(w*.48,-h*.7+i*3,w*.67,h*1.5-i*3,w,h*.15+i*2);c.stroke()}
                            }
                        }
                        Column{anchors.left:parent.left;anchors.leftMargin:14;anchors.verticalCenter:parent.verticalCenter;spacing:5
                            Txt{text:t("AURORA / SUPERVISED LEARNING","AURORA / DENETİMLİ ÖĞRENME");color:neon;font.bold:true}
                            Txt{text:t("Training-only fit · independent evaluation","Yalnız eğitimde fit · bağımsız değerlendirme");color:muted;font.pixelSize:12}
                        }
                    }
                    GridLayout{visible:modelPane.tab>=1&&modelPane.tab<=4;Layout.fillWidth:true;columns:modelPane.availableWidth>850?4:2
                        Repeater{model:[t("Training","Eğitim"),t("Metrics","Metrikler"),t("Charts","Grafikler"),t("Validation","Doğrulama")]
                            Action{required property string modelData;required property int index;Layout.fillWidth:true;Layout.preferredWidth:1;primary:modelPane.tab===index+1;text:modelData;onClicked:modelPane.tab=index+1}
                        }
                    }
                    RowLayout{visible:modelPane.tab===8;Layout.fillWidth:true
                        Action{text:t("Edit comparison models","Karşılaştırma modellerini düzenle");onClicked:{win.arenaPage=true;modelPane.tab=0}}
                        Action{text:t("Training","Eğitim");onClicked:win.openTraining(false)}
                    }
                    Action{visible:modelPane.tab===7;text:t("Data analysis reports","Veri analizi raporları");onClicked:win.openScience(7)}
                    Action{visible:modelPane.tab===5;text:t("Data Smart Advisor","Veri Akıllı Danışmanı");onClicked:win.openScience(6)}
                    Action{visible:modelPane.tab===5||modelPane.tab===7;text:t("Scientific audit","Bilimsel denetim");onClicked:win.openScientificAudit()}
                    Card{Layout.fillWidth:true;implicitHeight:sourceInfo.implicitHeight+24
                        ColumnLayout{id:sourceInfo;anchors.fill:parent;anchors.margins:12;spacing:6
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true;text:modelPane.metadata.target? t("Dataset: ","Veri: ")+backend.filename+"  •  "+t("Target: ","Hedef: ")+modelPane.metadata.target:t("Run preprocessing first","Önce ön işleme akışını çalıştırın");color:modelPane.metadata.target?accent:hues[2]}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:modelPane.metadata.target?t("Train / Validation / Test: ","Eğitim / Doğrulama / Test: ")+modelPane.metadata.counts.train+" / "+modelPane.metadata.counts.validation+" / "+modelPane.metadata.counts.test+"   •   "+modelPane.metadata.split_mode:""}
                            Txt{objectName:"fittedFeatureSummary";visible:!!modelPane.metadata.target;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Fitted predictors (X): ","İşlenmiş girdiler (X): ")+modelPane.fittedFeatures.length+" · "+modelPane.fittedFeatures.join(", ")}
                            Txt{visible:!!modelPane.metadata.target;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Target (y): ","Hedef (y): ")+modelPane.metadata.target+t(" · Group: "," · Grup: ")+(modelPane.metadata.group_column||"—")+t(" · Timestamp: "," · Zaman: ")+(modelPane.metadata.timestamp_column||"—")}
                            Txt{visible:prepPane.dirty;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("The preprocessing draft is not fitted. Run it before training.","Ön işleme taslağı çalıştırılmadı. Modelden önce akışı çalıştırın.")}
                            Txt{visible:modelPane.tab!==0&&modelPane.tab<8&&!!modelPane.d.id;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Displayed experiment: ","Görüntülenen deney: ")+(modelPane.d.model_label||modelPane.d.model)+" · "+modelPane.d.target+" · "+modelPane.d.mode}
                            Txt{visible:modelPane.tab>=1&&modelPane.tab<=4;Layout.fillWidth:true;color:muted;text:t("Run status: ","Çalıştırma durumu: ")+win.workflowLabel(compareMode.checked?"comparison":showMultiTarget.checked?"multi":"model")}
                            Txt{visible:modelPane.tab>=1&&modelPane.tab<8&&modelPane.resultStale;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Historical result — not the current training configuration.","Geçmiş sonuç — mevcut eğitim yapılandırmasına ait değil.")}
                            ProgressBar{visible:modelPane.tab!==0&&backend.modelBusy;indeterminate:true;Layout.fillWidth:true}
                            Txt{visible:modelPane.tab!==0&&modelPane.tab<9&&backend.modelError!=="";Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.modelError}
                            Txt{visible:modelPane.notice!=="";Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:modelPane.notice}
                        }
                    }
                    Card{objectName:"searchConfigPanel";visible:modelPane.tab===9||modelPane.tab===10;Layout.fillWidth:true;implicitHeight:searchCfg.implicitHeight+26
                        ColumnLayout{id:searchCfg;anchors.fill:parent;anchors.margins:13;spacing:10
                            Txt{font.bold:true;font.pixelSize:18;text:modelPane.searchAuto?t("Multi-model search","Çoklu model araması"):t("Single-model search","Tek model araması")}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelPane.lockedSelection.validation_id?accent:hues[2];text:modelPane.lockedSelection.validation_id?t("Locked CV: ","Kilitli CV: ")+modelPane.lockedSelection.mode+" · "+modelPane.lockedSelection.folds+t(" folds · training seed "," fold · eğitim seed ")+modelPane.lockedSelection.seed:t("Approve preprocessing and CV first.","Önce ön işleme ve CV protokolünü onaylayın.")}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Search fits and scores only outer-training CV folds. No outer validation/test fit or scoring. Scores are conditional on this search, not final generalization.","Arama yalnız dış eğitim CV foldlarında fit ve skor üretir. Dış doğrulama/test fit veya skoru yoktur. Skorlar bu aramaya koşulludur; nihai genelleme değildir.")}
                            GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>750?2:1;columnSpacing:12
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Problem","Problem");color:muted}
                                    ScienceCombo{id:searchTask;objectName:"searchTask";Layout.fillWidth:true;model:[t("Regression","Regresyon"),t("Classification","Sınıflandırma")];enabled:!backend.prepBusy;onActivated:modelPane.resetSearchTask()}
                                }
                                ColumnLayout{visible:!modelPane.searchAuto;Layout.fillWidth:true
                                    Txt{text:t("Estimator","Model");color:muted}
                                    ScienceCombo{id:searchModel;objectName:"searchModel";Layout.fillWidth:true;model:modelPane.searchCatalog.map(function(v){return v.label});enabled:!backend.prepBusy;onActivated:modelPane.refreshSearchDraft()}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Search strategy","Arama stratejisi");color:muted}
                                    ScienceCombo{id:searchStrategy;objectName:"searchStrategy";Layout.fillWidth:true;model:["Grid Search","Random Search",t("Bayesian (Gaussian process)","Bayesian (Gauss süreci)")];enabled:!backend.prepBusy}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Optimization objective (fold mean)","Optimizasyon hedefi (fold ortalaması)");color:muted}
                                    ScienceCombo{id:searchObjective;objectName:"searchObjective";Layout.fillWidth:true;model:backend.searchObjectives(modelPane.searchTaskKey);currentIndex:1;enabled:!backend.prepBusy}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Maximum trials","Maksimum deneme");color:muted}
                                    ScienceCombo{id:searchBudget;objectName:"searchBudget";Layout.fillWidth:true;model:[2,4,6,8,12,16,24];currentIndex:1;enabled:!backend.prepBusy}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Search seed (separate from fit seed)","Arama seed (eğitim seed'inden ayrı)");color:muted}
                                    TextField{id:searchSeed;objectName:"searchSeed";Layout.fillWidth:true;text:"42";validator:IntValidator{bottom:0;top:2147483647} enabled:!backend.prepBusy;color:ink;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                }
                            }
                            ColumnLayout{visible:modelPane.searchAuto;Layout.fillWidth:true
                                Txt{font.bold:true;text:t("Candidate models (2–8)","Aday modeller (2–8)")+" · "+modelPane.searchAutoModels.length}
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>850?3:2
                                    Repeater{model:modelPane.searchCatalog
                                        ThemeCheck{required property var modelData;objectName:"search_auto_"+modelData.key;Layout.fillWidth:true;Layout.preferredWidth:1;text:modelData.label;checked:modelPane.searchAutoModels.indexOf(modelData.key)>=0;enabled:!backend.prepBusy&&(checked||modelPane.searchAutoModels.length<8);onClicked:{modelPane.searchAutoModels=modelPane.toggleChoice(modelPane.searchAutoModels,modelData.key,checked);modelPane.refreshSearchDraft()}}
                                    }
                                }
                            }
                            RowLayout{Layout.fillWidth:true
                                ThemeCheck{id:searchPrune;objectName:"searchPrune";text:t("Median prefix pruning","Medyan fold pruning");enabled:!backend.prepBusy}
                                Txt{visible:!modelPane.searchAuto;text:t("Search patience (0 = off)","Arama sabrı (0 = kapalı)");color:muted}
                                ScienceCombo{id:searchPatience;objectName:"searchPatience";visible:!modelPane.searchAuto;model:[0,2,3,4,5,10];Layout.preferredWidth:100;enabled:!backend.prepBusy}
                            }
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Pruned trials are never ranked. Median pruning compares completed same-model prefixes on the same folds. DNN early stopping is controlled by fixed training parameters.","Budanan denemeler sıralanmaz. Medyan pruning aynı modelin aynı fold öneklerini karşılaştırır. DNN erken durdurma sabit eğitim parametreleriyle kontrol edilir.")}
                            RowLayout{Layout.fillWidth:true
                                Txt{Layout.fillWidth:true;text:t("Explicit search space / fixed parameters","Açık arama uzayı / sabit parametreler");font.bold:true}
                                Action{objectName:"searchResetPreset";text:t("Reset preset","Önerilen uzay");enabled:!backend.prepBusy;onClicked:modelPane.refreshSearchDraft()}
                            }
                            TextArea{id:searchSpace;objectName:"searchSpace";Layout.fillWidth:true;Layout.preferredHeight:160;enabled:!backend.prepBusy;color:ink;wrapMode:TextEdit.Wrap;font.family:"Consolas";font.pixelSize:12;background:Rectangle{color:bg;border.color:edge;radius:7}}
                            RowLayout{Layout.fillWidth:true
                                Action{objectName:"runSearch";Layout.fillWidth:true;primary:true;text:t("Run validation search","Doğrulama aramasını başlat");enabled:win.developmentOpen&&backend.workflowAuditApproved&&!!modelPane.lockedSelection.validation_id&&["test","holdout","nested"].indexOf(modelPane.lockedSelection.mode)<0&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&searchSeed.acceptableInput&&searchSpace.text.length>0&&(modelPane.searchAuto?modelPane.searchNames.length>=2&&modelPane.searchNames.length<=Number(searchBudget.currentText):modelPane.searchNames.length===1);onClicked:modelPane.runSearch()}
                                Action{objectName:"cancelSearch";visible:backend.searchBusy;text:t("Cancel","İptal");onClicked:backend.cancelSearch()}
                            }
                            ProgressBar{visible:backend.searchBusy;Layout.fillWidth:true;from:0;to:Math.max(1,backend.searchProgress.total||1);value:backend.searchProgress.done||0;indeterminate:!backend.searchProgress.total}
                            Txt{visible:backend.searchBusy;Layout.fillWidth:true;text:(backend.searchProgress.done||0)+" / "+(backend.searchProgress.total||0)+" · "+(backend.searchProgress.model||"")}
                            Txt{objectName:"searchRunStatus";Layout.fillWidth:true;text:t("Run status: ","Çalıştırma durumu: ")+win.workflowLabel("search");color:modelPane.searchCurrent?accent:muted}
                            Txt{visible:!!backend.searchError;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.searchError}
                        }
                    }
                    Card{objectName:"searchResultsPanel";visible:(modelPane.tab===9||modelPane.tab===10)&&modelPane.searchTrials.length>0;Layout.fillWidth:true;implicitHeight:searchResults.implicitHeight+26
                        ColumnLayout{id:searchResults;anchors.fill:parent;anchors.margins:13;spacing:9
                            Txt{font.bold:true;font.pixelSize:18;text:t("Trial results","Deneme sonuçları")}
                            Txt{visible:!modelPane.searchCurrent;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Historical or incomplete search — not current selection evidence.","Geçmiş veya eksik arama — güncel seçim kanıtı değildir.")}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;font.bold:true;text:modelPane.winningTrial.model?t("Best validation trial: ","En iyi doğrulama denemesi: ")+modelPane.winningTrial.model+" #"+modelPane.winningTrial.trial_id+" · "+modelPane.searchResult.configuration.objective+" = "+Number(modelPane.winningTrial.score).toPrecision(6):t("No valid trial","Geçerli deneme yok")}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Completed / pruned / failed: ","Tamamlanan / budanan / başarısız: ")+((modelPane.searchResult.counts||{}).COMPLETE||0)+" / "+((modelPane.searchResult.counts||{}).PRUNED||0)+" / "+((modelPane.searchResult.counts||{}).FAILED||0)+" · "+(modelPane.searchResult.stop_reason||"")}
                            Plot{sourceChannel:"search";objectName:"searchHistoryPlot";heading:t("Validation objective per completed trial","Tamamlanan deneme doğrulama hedefi");kind:"scatter";points:modelPane.searchTrials.filter(function(v){return v.status==="COMPLETE"}).map(function(v){return [v.trial_id,v.score]});xLabel:t("Trial","Deneme");yLabel:(modelPane.searchResult.configuration||{}).objective||"";subtitle:t("Full locked-fold mean; no test scores","Kilitli fold ortalaması; test skoru yok")}
                            Repeater{model:modelPane.searchTrials
                                delegate:Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:trialRow.implicitHeight+20;radius:8;color:bg;border.color:modelData.trial_id===modelPane.searchResult.best_trial?accent:edge
                                    ColumnLayout{id:trialRow;anchors.fill:parent;anchors.margins:10;spacing:4
                                        RowLayout{Layout.fillWidth:true
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true;text:"#"+modelData.trial_id+" · "+modelData.model+" · "+modelData.status;color:modelData.status==="COMPLETE"?accent:modelData.status==="FAILED"?hues[2]:muted}
                                            Txt{text:modelData.score===null?"—":Number(modelData.score).toPrecision(6)+(modelData.fold_sd===null?"":" ± "+Number(modelData.fold_sd).toPrecision(3));font.bold:true}
                                        }
                                        Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:JSON.stringify(modelData.parameters)}
                                        Txt{visible:!!modelData.reason;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:modelData.reason||""}
                                    }
                                }
                            }
                            Action{objectName:"trainSearchWinner";Layout.fillWidth:true;text:t("Train search winner (locked CV)","Arama kazananını eğit (kilitli CV)");enabled:win.developmentOpen&&backend.workflowAuditApproved&&modelPane.searchCurrent&&!backend.prepBusy;onClicked:backend.trainSearchWinner()}
                            Action{Layout.fillWidth:true;text:t("Cancel training","Eğitimi iptal et");enabled:backend.trainingBusy;onClicked:backend.cancelTraining()}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:(backend.trainingEvent.state||"NOT RUN")+" · "+(backend.trainingEvent.completed_folds||0)+" / "+(backend.trainingEvent.total_work||0)+" folds"}
                            TrainingMonitor{Layout.fillWidth:true}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:backend.trainingError;color:hues[2]}
                            Action{Layout.fillWidth:true;text:t("Export training report (JSON)","Eğitim raporunu aktar (JSON)");enabled:modelPane.searchCurrent&&!backend.prepBusy;onClicked:modelPane.searchExportMessage=backend.exportTrainingReport(win.turkish)}
                            Action{objectName:"exportSearch";Layout.fillWidth:true;text:t("Export search report (JSON)","Arama raporunu aktar (JSON)");enabled:modelPane.searchCurrent&&!backend.prepBusy;onClicked:modelPane.searchExportMessage=backend.exportSearch(win.turkish)}
                            Txt{visible:!!modelPane.searchExportMessage;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelPane.searchExportMessage}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Completed trials are recorded in Experiments / Candidate Registry. No Arena champion is assigned automatically.","Tamamlanan denemeler Deneyler / Aday Kaydına kaydedilir. Otomatik Arena şampiyonu atanmaz.")}
                        }
                    }
                    Card{visible:modelPane.tab===1&&!compareMode.checked&&showMultiTarget.checked;Layout.fillWidth:true;implicitHeight:multiCfg.implicitHeight+26
                        ColumnLayout{id:multiCfg;anchors.fill:parent;anchors.margins:13;spacing:8
                            Txt{text:t("Multi-target exploratory validation","Çoklu hedef keşif doğrulaması");font.bold:true;font.pixelSize:17}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Numeric data only. Separate random 75/25 validation, seed 42. Not suitable for grouped or temporal data.","Yalnızca sayısal veri. Ayrı rastgele %75/%25 doğrulama, seed 42. Grup veya zaman serisi verilerine uygun değildir.")}
                            Action{text:t("Edit exploratory data roles","Keşif veri rollerini düzenle");enabled:!backend.prepBusy;onClicked:{win.modelPage=false;win.arenaPage=false;win.hubTab=3;win.rolesPage=true}}
                            ColumnLayout{Layout.fillWidth:true;spacing:8
                            property var audit: ({})
                            property string assessedSignature: ""
                            function selectedRoles() {
                                var f=[], y=[];for(var i=0;i<cols.length;i++){var control=multiRoles.itemAt(i).children[1];var role=control.enabled?control.currentIndex:0;if(role===1)f.push(cols[i]);if(role===2)y.push(cols[i])}
                                return [f,y,[prepPane.identifierColumn,groupBox.currentIndex-1,timestampBox.currentIndex-1].filter(function(i){return i>=0}).map(function(i){return cols[i]})]
                            }
                            id: multiAuditPanel
                            Action{objectName:"assessMultiTarget";Layout.fillWidth:true;text:t("Assess scientific audit","Bilimsel denetimi değerlendir");enabled:!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:{var r=multiAuditPanel.selectedRoles();multiAuditPanel.audit=backend.assessMultiTarget(r[0],r[1],r[2]);multiAuditPanel.assessedSignature=modelPane.multiSignature;multiAuditReason.text="";multiAuditConfirm.checked=false}}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:multiAuditPanel.audit.error||((multiAuditPanel.audit.issues||[]).map(function(i){return i.level+": "+i.code+" "+(i.feature||"")+" "+(i.target||"")}).join("\n"))}
                            TextField{id:multiAuditReason;Layout.fillWidth:true;placeholderText:t("Warning acknowledgement reason","Uyarı onay gerekçesi");maximumLength:1024}
                            CheckBox{id:multiAuditConfirm;text:t("Approve this assessment","Bu denetimi onayla");enabled:!!multiAuditPanel.audit.assessment_id&&multiAuditPanel.assessedSignature===modelPane.multiSignature}
                            Action{objectName:"runApprovedMultiTarget";Layout.fillWidth:true;text:t("Run approved multi-target validation","Onaylı çoklu hedef doğrulaması");enabled:win.developmentOpen&&multiAuditConfirm.checked&&multiAuditConfirm.enabled&&!(multiAuditPanel.audit.issues||[]).some(function(i){return i.level==="BLOCKER"})&&(!(multiAuditPanel.audit.issues||[]).some(function(i){return i.level==="WARNING"})||multiAuditReason.text.trim().length>0)&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:{
                                var r=multiAuditPanel.selectedRoles();win.syncWorkflow("multi",modelPane.multiSignature)
                                backend.runMultiTarget(r[0],r[1],multiTask.currentIndex===0?"multilabel":"multioutput_regression",multiAlgorithm.currentText,r[2],multiAuditPanel.audit.assessment_id,multiAuditReason.text)
                                multiAuditConfirm.checked=false
                            }}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.labSummary.error||""}
                            Txt{visible:win.workflow.multi==="STALE";Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Previous result — run again before export.","Eski sonuç — aktarmadan önce yeniden çalıştırın.")}
                            Txt{Layout.fillWidth:true;visible:!!backend.labSummary.validation_mode;text:t("Validation rows: ","Doğrulama satırları: ")+(backend.labSummary.validation_rows||0)}
                            Action{Layout.fillWidth:true;visible:backend.labSummary.validation_mode==="random_holdout_75_25";enabled:!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.multi==="CURRENT";text:t("Export multi-target report (JSON)","Çoklu hedef raporunu aktar (JSON)");onClicked:multiExportStatus.text=backend.exportMultiTarget(win.turkish)}
                            Txt{id:multiExportStatus;Layout.fillWidth:true;wrapMode:Text.Wrap;text:""}
                            Repeater{model:Object.keys(backend.labSummary.metrics||{})
                                delegate:RowLayout{required property string modelData;Layout.fillWidth:true
                                    Txt{Layout.fillWidth:true;text:modelData}
                                    Txt{text:Number(backend.labSummary.metrics[modelData]).toFixed(4)}
                                }
                            }
                            Repeater{model:backend.labSummary.per_target||[]
                                delegate:ColumnLayout{required property var modelData;Layout.fillWidth:true
                                    Txt{text:String(modelData.target);font.bold:true}
                                    Txt{text:"MAE: "+Number(modelData.MAE).toPrecision(5)+"  RMSE: "+Number(modelData.RMSE).toPrecision(5)+"  R²: "+(modelData.R2===null?"N/A":Number(modelData.R2).toFixed(4))}
                                }
                            }
                            Repeater{model:backend.labSummary.per_label||[]
                                delegate:ColumnLayout{required property var modelData;Layout.fillWidth:true
                                    Txt{text:String(modelData.label);font.bold:true}
                                    Plot{sourceChannel:"multi";heading:"ROC · "+String(modelData.label);kind:"roc";points:modelData.roc||[];xLabel:"FPR";yLabel:"TPR";subtitle:"AUC: "+(modelData.roc_auc===null?"N/A":Number(modelData.roc_auc).toFixed(4))}
                                    Plot{sourceChannel:"multi";heading:"PR · "+String(modelData.label);kind:"pr";points:modelData.pr||[];xLabel:"Recall";yLabel:"Precision";subtitle:"AP: "+(modelData.average_precision===null?"N/A":Number(modelData.average_precision).toFixed(4))}
                                }
                            }
                        }
                    }
                    }
                    Card{visible:modelPane.tab===0;Layout.fillWidth:true;implicitHeight:cfg.implicitHeight+26
                        ColumnLayout{id:cfg;anchors.fill:parent;anchors.margins:13;spacing:9
                            Txt{text:t("Model and metric configuration","Model ve metrik yapılandırması");font.bold:true;font.pixelSize:18}
                            RowLayout{Layout.fillWidth:true
                                Action{text:t("Single Model","Tek model");primary:!compareMode.checked;Layout.fillWidth:true;enabled:!backend.prepBusy;onClicked:{compareMode.checked=false;win.arenaPage=false}}
                                Action{text:t("Multi-Model Comparison","Çoklu model karşılaştırması");primary:compareMode.checked;Layout.fillWidth:true;enabled:!backend.prepBusy;onClicked:compareMode.checked=true}
                            }
                            GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?2:1;columnSpacing:12
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Problem","Problem");color:muted}
                                    ScienceCombo{id:taskModel;objectName:"modelTask";model:[t("Regression","Regresyon"),t("Classification (binary / multiclass)","Sınıflandırma (ikili / çok sınıflı)")];Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:{familyFilter.currentIndex=0;modelSearch.text="";algorithm.currentIndex=0;modelPane.values=({})}}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Catalog filters","Katalog filtreleri");color:muted}
                                    GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>=900?2:1
                                        ScienceCombo{id:familyFilter;objectName:"modelFamilyFilter";model:[t("All families","Tüm aileler"),t("Classical ML","Klasik ML"),t("Deep Learning","Derin öğrenme"),t("Linear","Doğrusal"),t("Kernel","Çekirdek"),t("Neighbors","Komşuluk"),t("Probabilistic","Olasılıksal"),t("Trees","Ağaçlar"),t("Ensembles","Topluluklar"),t("External boosting","Harici boosting"),t("Neural networks","Sinir ağları"),t("Sequence","Zamansal")];Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:if(!compareMode.checked){algorithm.currentIndex=-1;modelPane.values=({})}}
                                        TextField{id:modelSearch;objectName:"modelSearchField";color:ink;placeholderTextColor:muted;Layout.preferredHeight:40;background:Rectangle{color:bg;border.color:edge;radius:7} placeholderText:t("Search models","Model ara");Layout.fillWidth:true;enabled:!backend.modelBusy;onTextEdited:if(!compareMode.checked){algorithm.currentIndex=-1;modelPane.values=({})}}
                                    }
                                }
                                ColumnLayout{visible:!compareMode.checked;Layout.fillWidth:true
                                    Txt{text:t("Algorithm","Algoritma");color:muted}
                                    ScienceCombo{id:algorithm;objectName:"modelAlgorithm";model:modelPane.filtered.map(function(m){return m.label+(m.protocol==="sequence"?" (sequence)":"")});Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:{modelPane.values=({});testConfirm.checked=false;cnnConfirm.checked=false}}
                                }
                            }
                            ThemeCheck{id:compareMode;objectName:"compareMode";visible:false;checked:false;onCheckedChanged:{if(checked&&validationMode.currentIndex===5)validationMode.currentIndex=0;if(checked&&showMultiTarget)showMultiTarget.checked=false} text:t("Compare multiple models","Birden fazla modeli karşılaştır");enabled:!backend.prepBusy}
                            ColumnLayout{visible:compareMode.checked;Layout.fillWidth:true
                                RowLayout{Action{objectName:"featureSelectAll";text:t("Select visible","Görünenleri seç");enabled:!backend.prepBusy;onClicked:modelPane.selectVisibleModels()} Action{objectName:"featureClearAll";text:t("Clear all","Temizle");enabled:!backend.prepBusy;onClicked:modelPane.comparisonModels=[]}}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Selected / visible","Seçili / görünür")+" · "+modelPane.comparisonModels.length+" / "+modelPane.filteredTabular.length;font.bold:true}
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>850?3:modelPane.availableWidth>580?2:1
                                    Repeater{model:modelPane.filteredTabular
                                        ThemeCheck{required property var modelData;objectName:"compare_model_"+modelData.key;Layout.fillWidth:true;Layout.preferredWidth:1;text:modelData.label;checked:modelPane.comparisonModels.indexOf(modelData.key)>=0;enabled:!backend.prepBusy;onClicked:modelPane.comparisonModels=modelPane.toggleChoice(modelPane.comparisonModels,modelData.key,checked)}
                                    }
                                }
                                Txt{visible:modelPane.filteredTabular.length===0;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("No tabular models match these filters. Existing selections are retained.","Bu filtrelerle eşleşen tabular model yok. Mevcut seçimler korunur.")}
                                RowLayout{Action{text:t("Select all metrics","Tüm metrikler");enabled:!backend.prepBusy;onClicked:modelPane.comparisonMetrics=backend.comparisonMetrics(modelPane.taskKey)} Action{text:t("Clear metrics","Metrikleri temizle");enabled:!backend.prepBusy;onClicked:modelPane.comparisonMetrics=[]}}
                                Txt{text:t("Metrics","Metrikler")+" ("+modelPane.comparisonMetrics.length+")";font.bold:true}
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?3:1
                                    Repeater{model:backend.comparisonMetrics(modelPane.taskKey)
                                        ThemeCheck{required property string modelData;objectName:"compare_metric_"+modelData;text:win.metricLabel(modelData);checked:modelPane.comparisonMetrics.indexOf(modelData)>=0;enabled:!backend.prepBusy;onClicked:modelPane.comparisonMetrics=modelPane.toggleChoice(modelPane.comparisonMetrics,modelData,checked)}
                                    }
                                }
                                Txt{text:t("Individual model parameters","Modele özel parametreler");font.bold:true}
                                Repeater{model:modelPane.catalog.filter(function(m){return modelPane.comparisonModels.indexOf(m.key)>=0})
                                    ColumnLayout{required property var modelData;property var spec:modelData;property bool expanded:true;Layout.fillWidth:true
                                        RowLayout{Layout.fillWidth:true;Action{text:(expanded?"▾ ":"▸ ")+spec.label;Layout.fillWidth:true;onClicked:expanded=!expanded} Action{text:t("Defaults","Varsayılanlar");enabled:!backend.prepBusy;onClicked:{var p=Object.assign({},modelPane.comparisonParams);delete p[spec.key];modelPane.comparisonParams=p}}}
                                        GridLayout{visible:expanded;Layout.fillWidth:true;columns:2
                                            Repeater{model:spec.parameters
                                                ColumnLayout{required property var modelData;Layout.fillWidth:true
                                                    Txt{text:modelData.label;wrapMode:Text.Wrap;Layout.fillWidth:true}
                                                    ScienceCombo{visible:modelData.kind==="choice";model:modelData.choices||[];currentIndex:visible?Math.max(0,model.indexOf(modelPane.comparisonValue(spec.key,modelData))):0;Layout.fillWidth:true;enabled:!backend.prepBusy;onActivated:modelPane.setComparisonValue(spec.key,modelData,currentText)}
                                                    TextField{objectName:"compare_param_"+spec.key+"_"+modelData.key;visible:modelData.kind!=="choice";text:String(modelPane.comparisonValue(spec.key,modelData));Layout.fillWidth:true;enabled:!backend.prepBusy;color:ink;onTextEdited:modelPane.setComparisonValue(spec.key,modelData,text);background:Rectangle{color:bg;border.color:edge;radius:7}}
                                                }
                                            }
                                        }
                                    }
                                }

                            }
                            ColumnLayout{visible:!compareMode.checked&&!modelPane.sequenceSelected;Layout.fillWidth:true
                            Rectangle{Layout.fillWidth:true;Layout.preferredHeight:1;color:edge}
                            RowLayout{Layout.fillWidth:true
                                Txt{text:t("Model hyperparameters","Model hiperparametreleri");font.pixelSize:17;font.bold:true;Layout.fillWidth:true}
                                Action{text:t("Restore defaults","Varsayılanlar");enabled:!backend.modelBusy;onClicked:{modelPane.values=({});testConfirm.checked=false}}
                            }
                            Txt{visible:modelPane.fields.length===0;text:t("No configurable parameters for this model.","Bu model için ayarlanabilir parametre yok.");color:muted;Layout.fillWidth:true}
                            GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?2:1;columnSpacing:12
                                Repeater{model:modelPane.fields
                                    ColumnLayout{required property var modelData;Layout.fillWidth:true
                                        Txt{text:modelData.label;color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                        ScienceCombo{visible:modelData.kind==="choice";Layout.fillWidth:true;enabled:!backend.modelBusy;model:modelData.choices||[];currentIndex:visible?Math.max(0,model.indexOf(modelPane.valueFor(modelData))):0;objectName:"paramChoice_"+modelData.key;onActivated:modelPane.setValue(modelData.key,currentText)}
                                        TextField{visible:modelData.kind!=="choice";Layout.fillWidth:true;enabled:!backend.modelBusy;objectName:"param_"+modelData.key;text:String(modelPane.valueFor(modelData));color:ink;onTextEdited:modelPane.setValue(modelData.key,text);background:Rectangle{color:bg;border.color:edge;radius:7}}
                                        Txt{visible:modelData.kind!=="choice";text:String(modelData.minimum)+" – "+String(modelData.maximum);font.pixelSize:11;color:muted}
                                    }
                                }
                            }
                            Txt{visible:!modelPane.validParameters();text:t("Check parameter ranges and integer values.","Parametre aralıklarını ve tam sayı değerlerini kontrol edin.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap}
                            Txt{visible:modelPane.modelKey==="lgbm";text:t("Leaves ≤ 2^max depth","Yaprak sayısı ≤ 2^maksimum derinlik");Layout.fillWidth:true;color:muted}
                            Txt{visible:modelPane.modelKey==="svm";text:t("SVM uses decision scores, not calibrated probabilities. Log Loss/Brier N/A.","SVM karar skoru kullanır; kalibre olasılık üretmez. Log Loss/Brier N/A.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                            Txt{visible:["xgb","lgbm","cat"].indexOf(modelPane.modelKey)>=0;text:t("CPU boosting · one thread · train-only objective history · no early stopping","CPU boosting · tek iş parçacığı · yalnız eğitim kaybı · erken durdurma yok");color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap}

                            }
                            Txt{visible:!compareMode.checked&&!!modelPane.selectedSpec;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:modelPane.selectedSpec?(modelPane.selectedSpec.protocol==="sequence"?t("Chronological sequence","Kronolojik sekans"):t("Tabular · ","Tabular · ")+modelPane.selectedSpec.category+(modelPane.taskKey==="classification"?(modelPane.selectedSpec.multiclass_supported?t(" · Multiclass"," · Çok sınıflı"):t(" · Binary only"," · Yalnız ikili")):"")):""}
                            ColumnLayout{objectName:"singleMetricPanel";visible:!compareMode.checked;Layout.fillWidth:true
                                Txt{text:t("Evaluation metrics","Değerlendirme metrikleri");font.bold:true;font.pixelSize:17}
                                RowLayout{Layout.fillWidth:true
                                    Action{text:t("Show all","Tümünü göster");onClicked:{modelPane.allSingleMetrics=true;modelPane.singleMetrics=[]}}
                                    Action{text:t("Clear","Temizle");onClicked:{modelPane.allSingleMetrics=false;modelPane.singleMetrics=[]}}
                                }
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?3:1
                                    Repeater{model:modelPane.singleMetricChoices
                                        ThemeCheck{required property string modelData;objectName:"single_metric_"+modelData;Layout.fillWidth:true;text:modelData;checked:modelPane.allSingleMetrics||modelPane.singleMetrics.indexOf(modelData)>=0;onClicked:modelPane.selectSingleMetric(modelData,checked)}
                                    }
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Display selection only. All scientifically applicable metrics are computed and retained in the full experiment report.","Yalnız görüntüleme seçimi. Bilimsel olarak uygulanabilir tüm metrikler hesaplanır ve tam deney raporunda saklanır.")}
                            }
                            ColumnLayout{objectName:"cnnParameterPanel";visible:!compareMode.checked&&modelPane.sequenceSelected;Layout.fillWidth:true
                                RowLayout{Layout.fillWidth:true
                                    Txt{Layout.fillWidth:true;text:t("CNN network parameters","CNN ağ parametreleri");font.bold:true;font.pixelSize:17}
                                    Action{text:t("Restore defaults","Varsayılanlar");onClicked:cnnPane.params=({})}
                                }
                        Repeater { model: backend.cnnSpecs(cnnPane.task); delegate: RowLayout {
                            required property var modelData
                            property var spec: modelData
                            property var match: spec.key.match(/_(\d+)$/)
                            visible: !match || Number(match[1])<=cnnPane.layerCount
                            Layout.fillWidth: true
                            Txt { text: spec.label; Layout.fillWidth: true }
                            ScienceCombo { objectName:"cnnParamChoice_"+spec.key; visible: spec.kind==="choice"; model: spec.choices || []; currentIndex: model.indexOf(cnnPane.params[spec.key]===undefined?spec.default:cnnPane.params[spec.key]); onActivated: cnnPane.setParam(spec.key,currentText); Layout.preferredWidth: 180 }
                            TextField { objectName:"cnnParam_"+spec.key; visible: spec.kind!=="choice"; text: String(cnnPane.params[spec.key]===undefined?spec.default:cnnPane.params[spec.key]); color: win.ink; background: Rectangle {color: win.bg; border.color: win.edge; radius: 6}
                                onEditingFinished: cnnPane.setParam(spec.key, text.trim()===""? -1:Number(text)); Layout.preferredWidth: 180 }
                        } }

                            }
                            ColumnLayout{visible:!compareMode.checked&&!modelPane.sequenceSelected;Layout.fillWidth:true
                                ThemeCheck{id:showMultiTarget;text:t("Optional multi-target exploratory validation","İsteğe bağlı çoklu hedef keşif doğrulaması");checked:false;enabled:!backend.prepBusy}
                                ColumnLayout{visible:showMultiTarget.checked;Layout.fillWidth:true
                            ScienceCombo{id:multiTask;Layout.fillWidth:true;model:[t("Multi-label classification","Çok etiketli sınıflandırma"),t("Multi-output regression","Çok hedefli regresyon")]}
                            ScienceCombo{id:multiAlgorithm;Layout.fillWidth:true;model:multiTask.currentIndex===0?["logistic","tree","rf","extra","mlp"]:["ridge","linear","tree_reg","rf","extra","mlp"]}
                                    Action{text:t("Assign exploratory roles","Keşif rollerini belirle");onClicked:{win.modelPage=false;win.hubTab=3;win.rolesPage=true}}
                                }
                            }
                            Rectangle{Layout.fillWidth:true;Layout.preferredHeight:1;color:edge}
                            ColumnLayout{Layout.fillWidth:true;visible:!showMultiTarget.checked&&(compareMode.checked||!modelPane.sequenceSelected)
                                Txt{text:t("Candidate readiness","Aday hazırlığı");font.bold:true;font.pixelSize:17}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelPane.lockedSelection.validation_id?accent:hues[2];text:modelPane.lockedSelection.validation_id?t("Locked validation: ","Kilitli doğrulama: ")+modelPane.lockedSelection.mode+" · "+modelPane.lockedSelection.folds+t(" folds · seed "," fold · seed ")+modelPane.lockedSelection.seed:t("Approve the pipeline and validation protocol first.","Önce pipeline ve doğrulama protokolünü onaylayın.")}
                                ScienceCombo{id:stageProtocolChoice;objectName:"stageProtocolChoice";Layout.fillWidth:true;model:[t("Approved CV","Onaylı CV"),t("Outer validation holdout","Dış doğrulama holdout")]}
                                Txt{objectName:"modelCandidateReadiness";Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelPane.stagedSelection.status==="READY"?accent:muted;text:modelPane.stagedSelection.status?modelPane.stagedSelection.status+" · "+modelPane.stagedSelection.candidate_ids.length+t(" candidates · "," aday · ")+modelPane.stagedSelection.minimum_training_rows+t(" minimum fitting rows"," minimum eğitim satırı")+" · "+modelPane.stagedSelection.mode+" · seed "+modelPane.stagedSelection.seed:t("No registered selection","Kayıtlı seçim yok")}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("No fit or evaluation is performed here. Fold-local resource and data checks remain mandatory at training.","Burada fit veya değerlendirme yapılmaz. Eğitimde fold bazlı kaynak ve veri kontrolleri zorunludur.")}

                                Action{Layout.fillWidth:true;text:t("Cancel training","Eğitimi iptal et");enabled:backend.trainingBusy;onClicked:backend.cancelTraining()}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:(backend.trainingEvent.state||"NOT RUN")+" · "+(backend.trainingEvent.completed_folds||0)+" / "+(backend.trainingEvent.total_work||0)}
                                TrainingMonitor{Layout.fillWidth:true}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:backend.trainingError;color:hues[2]}
                                Action{Layout.fillWidth:true;text:t("Export training report (JSON)","Eğitim raporunu aktar (JSON)");enabled:!backend.prepBusy;onClicked:modelPane.selectionFeedback=backend.exportTrainingReport(win.turkish)}
                                Action{objectName:"stageModelCandidates";Layout.fillWidth:true;text:t("Register READY candidates","READY adayları kaydet");enabled:win.developmentOpen&&backend.workflowAuditApproved&&!!modelPane.lockedSelection.validation_id&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&(compareMode.checked?modelPane.comparisonModels.length>0&&modelPane.comparisonMetrics.length>0&&modelPane.comparisonValid():modelPane.validParameters());onClicked:modelPane.stageSelection()}
                                Txt{visible:!!modelPane.selectionFeedback;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:modelPane.selectionFeedback}
                            }
                            Action{objectName:"openSelectedHPO";visible:!compareMode.checked&&!modelPane.sequenceSelected&&!showMultiTarget.checked;Layout.fillWidth:true;text:t("Run HPO","HPO Çalıştır");enabled:modelPane.lockedCvReady&&!!modelPane.modelKey&&!featureEnabled.checked;onClicked:{modelPane.searchInitialized=false;modelPane.openSearch(false)}}
                            Action{objectName:"openSelectedAutoML";visible:!modelPane.sequenceSelected&&!showMultiTarget.checked;Layout.fillWidth:true;text:t("Run AutoML","AutoML Çalıştır");enabled:modelPane.lockedCvReady&&!featureEnabled.checked;onClicked:{modelPane.searchInitialized=false;modelPane.openSearch(true)}}
                            Action{objectName:"skipHpoToTraining";visible:!showMultiTarget.checked&&(compareMode.checked||!modelPane.sequenceSelected);Layout.fillWidth:true;primary:true;text:t("Skip HPO & Go to Training","HPO Atla ve Eğitime Geç");enabled:modelPane.lockedCvReady&&!featureEnabled.checked&&(compareMode.checked?modelPane.comparisonModels.length>0&&modelPane.comparisonModels.length<=8&&modelPane.comparisonMetrics.length>0&&modelPane.comparisonValid():modelPane.validParameters());onClicked:modelPane.skipSearch()}
                            Txt{visible:!compareMode.checked&&modelPane.sequenceSelected;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Sequence CNN uses a separate chronological independent-test protocol, not tabular validation selection.","Zamansal CNN ayrı kronolojik bağımsız test protokolü kullanır; tabular doğrulama seçimine dahil değildir.")}
                                                        Action{objectName:"continueTraining";Layout.fillWidth:true;primary:true;text:t("Open training configuration","Eğitim yapılandırmasını aç");enabled:win.developmentOpen&&((!compareMode.checked&&modelPane.sequenceSelected)||backend.workflowAuditApproved)&&!backend.prepBusy&&!backend.cnnBusy&&(compareMode.checked?modelPane.comparisonModels.length>0&&modelPane.comparisonMetrics.length>0&&modelPane.comparisonValid():modelPane.sequenceSelected?cnnPane.validParams():modelPane.validParameters());onClicked:win.openTraining(false)}

                        }
                    }
                    Card{objectName:"trainingControls";visible:modelPane.tab===1&&(!modelPane.sequenceSelected||compareMode.checked);Layout.fillWidth:true;implicitHeight:trainCfg.implicitHeight+26
                        ColumnLayout{id:trainCfg;anchors.fill:parent;anchors.margins:13;spacing:9
                            Txt{text:t("Training configuration","Eğitim yapılandırması");font.bold:true;font.pixelSize:18}
                            Action{objectName:"trainManualReady";visible:!showMultiTarget.checked;Layout.fillWidth:true;text:t("Train READY candidates (locked CV)","READY adaylarını eğit (kilitli CV)");enabled:win.developmentOpen&&modelPane.manualQueueReady;onClicked:backend.trainManualReady(compareMode.checked)}

                            ColumnLayout{Layout.fillWidth:true;visible:backend.finalCandidates.length>0
                                Txt{text:t("Final model artifact (outer train only)","Final model paketi (yalnızca dış eğitim)");font.bold:true}
                                ScienceCombo{id:finalCandidateChoice;Layout.fillWidth:true;model:backend.finalCandidates}
                                ThemeCheck{id:finalPrivacyConsent;checked:false;text:t("Allow export of sensitive training-derived data","Eğitimden türetilen hassas verilerin aktarımına izin ver")}
                                Action{Layout.fillWidth:true;text:t("Refit and save model bundle","Final modeli eğit ve paketi kaydet");enabled:win.developmentOpen&&!backend.prepBusy&&finalCandidateChoice.currentIndex>=0;onClicked:backend.saveFinalBundle(finalCandidateChoice.currentIndex,finalPrivacyConsent.checked,win.turkish)}
                                Action{Layout.fillWidth:true;text:t("Load model and predict CSV","Model yükle ve CSV tahmini yap");enabled:!backend.prepBusy;onClicked:backend.predictModelCsv(win.turkish)}
                                Txt{font.bold:true;text:t("Final Evaluation — one-time local holdout","Nihai Değerlendirme — tek seferlik yerel test")}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Refits the selected candidate on outer training only, then reserves the test permanently on this computer. Prior exploratory exposure is not erased.","Seçilen aday yalnız dış eğitim verisiyle yeniden eğitilir; test bu bilgisayarda kalıcı olarak rezerve edilir. Önceki keşifsel inceleme geri alınamaz.")}
                                Txt{id:holdoutState;property string status: {var refresh=backend.trainingBusy;var source=win.p.sha256;return backend.independentTestStatus()};text:status}
                                ThemeCheck{id:finalTestConsent;checked:false;text:t("Confirm one-time final test; no tuning on its scores","Tek seferlik nihai testi onayla; skorlarla ayar yapma")}
                                Action{objectName:"evaluateFinalCandidate";Layout.fillWidth:true;text:t("Evaluate final candidate","Nihai adayı değerlendir");enabled:backend.workflowAuditApproved&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&finalCandidateChoice.currentIndex>=0&&finalTestConsent.checked&&holdoutState.status==="AVAILABLE";onClicked:{backend.evaluateFinalCandidate(finalCandidateChoice.currentIndex,finalTestConsent.checked,finalPrivacyConsent.checked);finalTestConsent.checked=false}}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;visible:backend.independentTestReport.length>0;text:backend.independentTestReport}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:backend.trainingError}
                            }

                            Txt{visible:!!modelPane.stagedSelection.status;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:modelPane.stagedSelection.status==="READY"?t("READY selection · exact request reused; edits require fresh preflight.","READY seçim · aynı istek kullanılır; düzenlemeler yeni ön kontrol gerektirir."):t("Previous selection is stale.","Önceki seçim güncel değil.")}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:compareMode.checked?t("Selected models: ","Seçili modeller: ")+modelPane.comparisonModels.map(function(k){var m=modelPane.catalog.find(function(v){return v.key===k});return m?m.label:k}).join(", "):t("Selected model: ","Seçili model: ")+(modelPane.selectedSpec?modelPane.selectedSpec.label:"—")}
                            GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?2:1;columnSpacing:12
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Evaluation strategy","Değerlendirme stratejisi");color:muted}
                                    ScienceCombo{id:validationMode;objectName:"modelValidation";model:[t("Holdout – validation","Holdout – doğrulama"),"K-Fold","Stratified K-Fold","Group K-Fold","Walk-Forward",t("Final test — use Final Evaluation panel","Nihai test — Nihai Değerlendirme panelini kullan"),"Stratified Group K-Fold","Sliding Window","Monte Carlo CV","Leave-One-Out","Repeated K-Fold","Nested CV"];Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:testConfirm.checked=false}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:"Seed";color:muted}
                                    TextField{id:modelSeed;objectName:"modelSeed";text:"42";color:ink;Layout.fillWidth:true;validator:IntValidator{bottom:0;top:2147483647} enabled:!backend.modelBusy;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                }
                                ColumnLayout{Layout.fillWidth:true;visible:validationMode.currentIndex>0&&validationMode.currentIndex!==5
                                    Txt{text:t("Number of folds","Fold sayısı");color:muted}
                                    ScienceCombo{id:foldCount;objectName:"modelFolds";model:[2,3,4,5,6,7,8,9,10];currentIndex:3;Layout.fillWidth:true;enabled:!backend.modelBusy}
                                }
                                ColumnLayout{Layout.fillWidth:true;visible:validationMode.currentIndex===4||validationMode.currentIndex===7
                                    Txt{text:t("Gap (rows)","Boşluk (satır)");color:muted}
                                    ScienceCombo{id:gapCount;objectName:"modelGap";model:[0,1,2,3,5,10,20,50];Layout.fillWidth:true;enabled:!backend.modelBusy}
                                }
                            }
                            ColumnLayout{Layout.fillWidth:true;visible:modelPane.taskKey==="classification"
                                Txt{text:t("Imbalanced data · training only","Dengesiz veri · yalnızca eğitim");font.bold:true;color:accent}
                                ScienceCombo{id:imbalanceMethod;objectName:"imbalanceMethod";Layout.fillWidth:true;enabled:!backend.modelBusy&&!backend.comparisonBusy;model:[t("None (baseline)","Yok (referans)"),t("Random oversampling","Rastgele artırma"),t("Random undersampling","Rastgele azaltma"),"SMOTE","SMOTENC","ADASYN",t("Balanced class weights","Dengeli sınıf ağırlığı")]}
                                RowLayout{visible:imbalanceMethod.currentIndex>=3&&imbalanceMethod.currentIndex<=5
                                    Txt{text:t("Neighbors (k)","Komşu sayısı (k)")}
                                    ScienceCombo{id:imbalanceK;objectName:"imbalanceNeighbors";model:[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20];currentIndex:4;Layout.preferredWidth:115;enabled:!backend.modelBusy&&!backend.comparisonBusy}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Sampling is applied after fold-local preprocessing, exclusively to training rows. SMOTENC requires ordinal-encoded categories and continuous features. No group/time resampling.","Örnekleme fold bazlı ön işleme sonrasında yalnızca eğitim satırlarına uygulanır. SMOTENC için ordinal kodlanmış kategoriler ve sürekli özellikler gerekir. Grup/zaman örneklemesi kapalıdır.")}
                                Txt{visible:imputationMode.currentIndex===1;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Smart Advisor: compare an untreated baseline with class weights first; assess macro-F1, MCC and minority recall on unchanged evaluation rows.","Akıllı Danışman: önce referans ile sınıf ağırlıklarını karşılaştırın; değişmeyen değerlendirme satırlarında makro-F1, MCC ve azınlık recall değerlerini inceleyin.")}
                                Txt{visible:!modelPane.imbalanceValid;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Incompatible imbalance method, model or validation protocol.","Dengesizlik yöntemi, model veya doğrulama protokolü uyumsuz.")}
                            }
                            ThemeCheck{id:featureEnabled;objectName:"featureEngineeringEnabled";text:t("Feature engineering (expert)","Özellik mühendisliği (uzman)");enabled:!backend.modelBusy&&!backend.comparisonBusy;onCheckedChanged:modelPane.featureApproval=""}
                            TextArea{id:featureDraft;objectName:"featureEngineeringDraft";visible:featureEnabled.checked;Layout.fillWidth:true;Layout.preferredHeight:100;enabled:!backend.modelBusy&&!backend.comparisonBusy;color:ink;wrapMode:TextEdit.Wrap;text:'[{"kind":"polynomial","degree":2}]';background:Rectangle{color:bg;border.color:edge;radius:7} onTextChanged:modelPane.featureApproval=""}
                            Action{visible:featureEnabled.checked;Layout.fillWidth:true;text:t("Approve feature draft","Özellik taslağını onayla");enabled:backend.pipelineStatus==="APPROVED"&&!!backend.approvedProtocolId&&!prepPane.dirty&&!backend.modelBusy&&!backend.comparisonBusy&&modelPane.featureCvSupported;onClicked:modelPane.featureApproval=backend.approveFeatureDraft(featureDraft.text)}
                            Txt{visible:featureEnabled.checked;Layout.fillWidth:true;wrapMode:Text.Wrap;text:!modelPane.featureCvSupported?t("Supported CV required","Desteklenen CV gerekli"):modelPane.featureApproval?t("Draft approved","Taslak onaylandı"):t("Approval required","Onay gerekli")}
                            ColumnLayout{visible:compareMode.checked;Layout.fillWidth:true
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Independent test is locked during comparison.","Karşılaştırmada bağımsız test kilitlidir.")}
                                Action{objectName:"runComparison";Layout.fillWidth:true;primary:true;text:t("Train & compare","Eğit ve karşılaştır");enabled:win.developmentOpen&&backend.workflowAuditApproved&&backend.pipelineStatus==="APPROVED"&&!!backend.approvedProtocolId&&!!modelPane.metadata.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&modelSeed.acceptableInput&&validationMode.currentIndex!==5&&validationMode.currentIndex!==11&&modelPane.comparisonModels.length>0&&modelPane.comparisonMetrics.length>0&&modelPane.comparisonValid()&&modelPane.imbalanceValid&&(!featureEnabled.checked||(!!modelPane.featureApproval&&modelPane.featureCvSupported));onClicked:{win.syncWorkflow("comparison",modelPane.comparisonSignature);if(featureEnabled.checked)backend.runFeatureComparison(modelPane.taskKey,modelPane.comparisonConfig(),modelPane.comparisonMetrics,modelPane.modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),(validationMode.currentIndex===4||validationMode.currentIndex===7)?Number(gapCount.currentText):0,featureDraft.text,modelPane.featureApproval);else backend.runComparison(modelPane.taskKey,modelPane.comparisonConfig(),modelPane.comparisonMetrics,modelPane.modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),(validationMode.currentIndex===4||validationMode.currentIndex===7)?Number(gapCount.currentText):0)}}
                                ProgressBar{visible:backend.comparisonBusy;from:0;to:Math.max(1,backend.comparisonProgress.total||1);value:backend.comparisonProgress.done||0;Layout.fillWidth:true}
                                RowLayout{visible:backend.comparisonBusy;Layout.fillWidth:true
                                    Txt{Layout.fillWidth:true;text:(backend.comparisonProgress.done||0)+" / "+(backend.comparisonProgress.total||0)+"  "+(backend.comparisonProgress.model||"")}
                                    Action{objectName:"cancelComparison";text:t("Cancel after current model","Mevcut modelden sonra iptal");onClicked:backend.cancelComparison()}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.labSummary.error||""}
                                Action{objectName:"openComparison";visible:backend.labSummary.kind==="comparison";Layout.fillWidth:true;text:t("Open comparison results","Karşılaştırma sonuçlarını aç");onClicked:{win.arenaPage=true;modelPane.tab=8}}

                            }
                            ColumnLayout{visible:!compareMode.checked;Layout.fillWidth:true
                            ThemeCheck{id:testConfirm;objectName:"modelTestConfirm";visible:validationMode.currentIndex===5;text:t("Final evaluation only – I will not tune on test scores","Yalnız final değerlendirme – test skoruyla ayar yapmayacağım");enabled:!backend.modelBusy}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("CV refits the entire stateless preprocessing recipe in each raw outer-training fold. Group and timestamp columns excluded from predictors. Numeric regression / binary and multiclass classification.","CV, her ham dış eğitim fold'unda stateless ön işleme tarifini yeniden fit eder. Grup ve zaman sütunları tahmin edici değildir. Sayısal regresyon / ikili ve çok sınıflı sınıflandırma.")}
                            Action{objectName:"runModel";primary:true;Layout.fillWidth:true;text:t("▶ Train and evaluate","▶ Eğit ve değerlendir");enabled:win.developmentOpen&&backend.workflowAuditApproved&&backend.pipelineStatus==="APPROVED"&&!!backend.approvedProtocolId&&!!modelPane.metadata.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&modelSeed.acceptableInput&&modelPane.validParameters()&&modelPane.imbalanceValid&&validationMode.currentIndex!==5&&(!featureEnabled.checked||(!!modelPane.featureApproval&&modelPane.featureCvSupported));onClicked:modelPane.run()}
                            }
                        }
                    }
                    Txt { visible:modelPane.tab===8&&backend.labSummary.kind!=="comparison"; Layout.fillWidth:true; wrapMode:Text.Wrap; text:t("Select models in Model Selection, then run comparison in Training.","Model Seçiminde modelleri seçip Eğitim bölümünde karşılaştırmayı çalıştırın.") }
                                ColumnLayout{Layout.fillWidth:true;visible:modelPane.tab===8&&backend.labSummary.kind==="comparison"
                                    property var comparisonRows: backend.labSummary.kind==="comparison" ? (backend.labSummary.rows||[]) : []
                                    property var metrics: backend.labSummary.kind==="comparison" ? (backend.labSummary.metrics||[]) : []
                                    id: comparisonResults; objectName:"comparisonResults"
                                    property var distributions: ((backend.labSummary.statistics||{}).distributions||{})[rankMetric.currentText]||[]
                                    Txt{visible:modelPane.comparisonStale;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Historical comparison — current configuration differs.","Geçmiş karşılaştırma — mevcut yapılandırma farklı.")}
                                    RowLayout { Layout.fillWidth:true
                                        Action { objectName:"comparisonExport_json"; text:"JSON"; enabled:!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.comparison==="CURRENT"; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"json") }
                                        Action { objectName:"comparisonExport_csv"; text:"CSV"; enabled:!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.comparison==="CURRENT"; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"csv") }
                                        Action { objectName:"comparisonExport_xlsx"; text:"XLSX"; enabled:!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.comparison==="CURRENT"; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"xlsx") }
                                        Txt { id:comparisonExportStatus; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                    }
                                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Comparison protocol: ","Karşılaştırma protokolü: ")+(backend.labSummary.mode||"")+" · "+comparisonResults.comparisonRows.length+" models"}
                                    Txt{text:t("Model comparison leaderboard","Model karşılaştırma tablosu");font.bold:true;font.pixelSize:17}
                                    ScienceCombo{id:rankMetric;Layout.fillWidth:true;model:parent.metrics}
                                    property var sortedRows: {var m=rankMetric.currentText;var lower=["MAE","MSE","RMSE","MAPE (%)","SMAPE (%)","MedAE","Log Loss","fit_ms","predict_ms"].indexOf(m)>=0;var copy=[];for(var i=0;i<comparisonResults.comparisonRows.length;i++)copy.push(comparisonResults.comparisonRows[i]);return copy.sort(function(a,b){var x=a.values[m],y=b.values[m];if(x===null||x===undefined)return y===null||y===undefined?0:1;if(y===null||y===undefined)return -1;return lower?x-y:y-x})}
                                    Flickable {
                                        id: comparisonTable
                                        Layout.fillWidth:true; Layout.preferredHeight: Math.min(420, comparisonGrid.implicitHeight+12)
                                        contentWidth: comparisonGrid.implicitWidth; contentHeight: comparisonGrid.implicitHeight
                                        clip:true
                                        ScrollBar.horizontal: ScrollBar {}
                                        ScrollBar.vertical: ScrollBar {}
                                        property var resultRows: parent.sortedRows
                                        property var metricKeys: parent.metrics
                                        GridLayout {
                                            id: comparisonGrid
                                            columns: comparisonTable.metricKeys.length+1; columnSpacing:12; rowSpacing:8
                                            Txt { text:t("Model","Model"); font.bold:true; Layout.preferredWidth:180 }
                                            Repeater { model: comparisonTable.metricKeys
                                                Txt { required property string modelData; text:win.metricLabel(modelData); font.bold:true; Layout.preferredWidth:145 }
                                            }
                                            Repeater {
                                                model: comparisonTable.resultRows.length*(comparisonTable.metricKeys.length+1)
                                                Txt {
                                                    required property int index
                                                    property int column: index%(comparisonTable.metricKeys.length+1)
                                                    property var resultRow: comparisonTable.resultRows[Math.floor(index/(comparisonTable.metricKeys.length+1))]||{}
                                                    property string metric: column?comparisonTable.metricKeys[column-1]:""
                                                    Layout.preferredWidth: column?145:180; wrapMode:Text.Wrap
                                                    text: column?fmt((resultRow.values||{})[metric])+(backend.labSummary.mode==="holdout"?"":"\nCV: "+fmt((resultRow.fold_mean||{})[metric])+" ± "+fmt((resultRow.fold_sd||{})[metric])):(resultRow.model||"")
                                                    color:column?ink:accent
                                                }
                                            }
                                        }
                                    }
                                    Txt { text:t("Selected metric comparison","Seçili metrik karşılaştırması"); font.bold:true }
                                    Repeater { model: parent.sortedRows
                                        RowLayout {
                                            required property var modelData
                                            property var value: modelData.values[rankMetric.currentText]
                                            property real extent: comparisonResults.sortedRows.reduce(function(a,r){var v=r.values[rankMetric.currentText];return Math.max(a,v===null||v===undefined?0:Math.abs(v))},0.000000001)
                                            Layout.fillWidth:true
                                            Txt { text:modelData.model; Layout.preferredWidth:145; wrapMode:Text.Wrap }
                                            Rectangle { Layout.fillWidth:true; height:18; color:bg; radius:3
                                                Rectangle { width: parent.width*(value===null||value===undefined?0:Math.abs(value)/extent); height:parent.height; color: value<0?hues[2]:accent; radius:3 }
                                            }
                                            Txt { text:fmt(value); Layout.preferredWidth:85 }
                                        }
                                    }
                                    Txt { visible:backend.labSummary.mode!=="holdout"; text:t("Fold distribution (min / Q1 / median / Q3 / max)","Fold dağılımı (min / Q1 / medyan / Q3 / max)"); font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                    Repeater { model:backend.labSummary.mode==="holdout"?[]:comparisonResults.distributions
                                        ColumnLayout { required property var modelData; Layout.fillWidth:true
                                            Txt { text:modelData.model+" (n="+modelData.n+")"; font.bold:true }
                                            Rectangle {
                                                Layout.fillWidth:true; height:32; color:bg; visible:!!modelData.five_number
                                                property var q: modelData.five_number || [0,0,0,0,0]
                                                property var all: comparisonResults.distributions.filter(function(d){return !!d.five_number})
                                                property real lo: all.reduce(function(a,d){return Math.min(a,d.five_number[0])},q[0])
                                                property real hi: all.reduce(function(a,d){return Math.max(a,d.five_number[4])},q[4])
                                                function pos(v){return 8+(width-16)*(hi===lo?0.5:(v-lo)/(hi-lo))}
                                                Rectangle { x:parent.pos(parent.q[0]); width:Math.max(1,parent.pos(parent.q[4])-x); y:15; height:2; color:muted }
                                                Rectangle { x:parent.pos(parent.q[1]); width:Math.max(1,parent.pos(parent.q[3])-x); y:5; height:22; color:accent; opacity:0.55 }
                                                Rectangle { x:parent.pos(parent.q[2]); width:2; y:4; height:24; color:accent }
                                            }
                                            Txt { Layout.fillWidth:true; wrapMode:Text.Wrap; text:modelData.five_number?modelData.five_number.map(function(v){return fmt(v)}).join(" / "):"N/A" }
                                        }
                                    }
                                    Txt { text:t("Relative radar comparison","Göreli radar karşılaştırması"); font.bold:true }
                                    Canvas {
                                        id: radarCanvas
                                        Layout.fillWidth:true; Layout.preferredHeight:300
                                        property var axes: comparisonResults.metrics
                                        property var series: backend.labSummary.radar || []
                                        visible: axes.length >= 3
                                        onAxesChanged: requestPaint()
                                        onSeriesChanged: requestPaint()
                                        onWidthChanged: requestPaint()
                                        onHeightChanged: requestPaint()
                                        onPaint: {
                                            var c=getContext("2d"); c.clearRect(0,0,width,height)
                                            var n=axes.length; if(n<3)return
                                            var cx=width/2, cy=height/2, r=Math.max(1,Math.min(width,height)/2-48)
                                            function point(i,v){var a=2*Math.PI*i/n-Math.PI/2;return [cx+r*v*Math.cos(a),cy+r*v*Math.sin(a)]}
                                            c.strokeStyle="#718096"; c.lineWidth=1
                                            for(var level=1;level<=4;level++){c.beginPath();for(var i=0;i<n;i++){var p=point(i,level/4);if(i===0)c.moveTo(p[0],p[1]);else c.lineTo(p[0],p[1])}c.closePath();c.stroke()}
                                            c.fillStyle="#94a3b8";c.font="11px sans-serif";c.textAlign="center"
                                            for(var j=0;j<n;j++){var q=point(j,1.2);c.fillText(axes[j],q[0],q[1])}
                                            for(var k=0;k<series.length;k++){var scores=series[k].scores;if(scores.some(function(v){return v===null||v===undefined}))continue;c.strokeStyle=hues[k%hues.length];c.lineWidth=2;c.beginPath();for(var a=0;a<n;a++){var z=point(a,scores[a]);if(a===0)c.moveTo(z[0],z[1]);else c.lineTo(z[0],z[1])}c.closePath();c.stroke()}
                                        }
                                    }
                                    Repeater { model: radarCanvas.visible ? radarCanvas.series : []
                                        Txt { required property var modelData; required property int index; color:hues[index%hues.length]; text:modelData.model+(modelData.scores.some(function(v){return v===null||v===undefined})?" (N/A)":"") }
                                    }
                                    Txt { Layout.fillWidth:true; wrapMode:Text.Wrap; color:muted; text:t("Radar requires at least three metrics. Relative scores only; incomplete series omitted.","Radar en az üç metrik gerektirir. Göreli puanlar; eksik seriler çizilmez.") }
                                    Txt { Layout.fillWidth:true; wrapMode:Text.Wrap; color:muted; text:t("Descriptive only; CV folds are dependent.","Yalnızca betimsel; CV fold'ları bağımsız değildir.") }
                                    Txt { text:t("Bars show absolute magnitude; negative values use a different color.","Çubuklar mutlak büyüklüğü gösterir; negatif değerler farklı renktedir."); color:muted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                }
                    ColumnLayout{Layout.fillWidth:true;visible:!compareMode.checked&&(modelPane.tab===1||modelPane.tab===2)||modelPane.tab===2&&!!modelPane.d.id
                        Txt{visible:!modelPane.d.id;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:backend.modelBusy?t("Training is running in a worker thread…","Eğitim arka plan iş parçacığında çalışıyor…"):t("Configure and run an experiment first.","Önce bir deney yapılandırıp çalıştırın.")}
                        GridLayout{visible:!!modelPane.d.id;Layout.fillWidth:true;columns:modelPane.availableWidth>690?4:2
                            Repeater{model:modelPane.d.id?[[t("Model","Model"),modelPane.d.model_label||modelPane.d.model],[t("Evaluation","Değerlendirme"),modelPane.d.mode],[t("Predictions","Tahmin"),modelPane.d.prediction_count],[t("Time (ms)","Süre (ms)"),modelPane.d.elapsed_ms],[t("Fit (ms)","Eğitim (ms)"),modelPane.d.fit_ms],[t("Predict (ms)","Tahmin (ms)"),modelPane.d.predict_ms]]:[]
                                Card{required property var modelData;Layout.fillWidth:true;implicitHeight:82;border.color:accent
                                    ColumnLayout{anchors.fill:parent;anchors.margins:10
                                        Txt{text:modelData[0];color:muted;font.pixelSize:12}
                                        Txt{text:fmt(modelData[1]);font.pixelSize:20;font.bold:true;Layout.fillWidth:true;elide:Text.ElideRight}
                                    }
                                }
                            }
                        }
                        Card{Layout.fillWidth:true;visible:!!modelPane.d.id;implicitHeight:metricList.implicitHeight+24
                            ColumnLayout{id:metricList;anchors.fill:parent;anchors.margins:12
                                Txt{text:t("Pooled evaluation metrics","Birleştirilmiş değerlendirme metrikleri");font.bold:true;font.pixelSize:17}
                                Txt{visible:!!modelPane.d.positive_label;text:t("Positive label: ","Pozitif etiket: ")+(modelPane.d.positive_label||"");color:accent}
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>720?3:2
                                    Repeater{model:Object.keys(modelPane.d.metrics||{}).filter(function(k){return modelPane.metricDisplayed(k,modelPane.d.task)})
                                        Card{required property string modelData;Layout.fillWidth:true;implicitHeight:64
                                            ColumnLayout{anchors.fill:parent;anchors.margins:8;spacing:2
                                                Txt{text:modelData;Layout.fillWidth:true;elide:Text.ElideRight;color:muted;font.pixelSize:12}
                                                Txt{text:modelPane.d.metrics[modelData]===null?"N/A":fmt(modelPane.d.metrics[modelData]);color:accent;font.bold:true;font.pixelSize:19}
                                            }
                                        }
                                    }
                                }
                                Txt{text:t("N/A = undefined or not scientifically applicable. CV pooled metrics differ from fold averages.","N/A = tanımsız veya bilimsel olarak uygulanamaz. CV birleşik metrikleri fold ortalamalarından farklıdır.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Action{text:t("View scientific charts","Bilimsel grafikleri aç");onClicked:modelPane.tab=3}
                                Action{text:t("Model Advisor","Model Danışmanı");onClicked:modelPane.tab=5}
                            }
                        }
                    }
                    GridLayout{visible:modelPane.tab===3&&!!modelPane.d.id;Layout.fillWidth:true;columns:modelPane.availableWidth>=700?2:1
                        Plot{sourceChannel:"model";heading:t("Training class counts before","Eğitim sınıf sayıları · önce");visible:(modelPane.charts.imbalance_before||[]).length>0;kind:"category";sharedYMax:modelPane.imbalanceAxisMax;points:modelPane.charts.imbalance_before||[];subtitle:t("Fold · class","Fold · sınıf")}
                        Plot{sourceChannel:"model";heading:t("Training class counts after","Eğitim sınıf sayıları · sonra");visible:(modelPane.charts.imbalance_after||[]).length>0;kind:"category";sharedYMax:modelPane.imbalanceAxisMax;points:modelPane.charts.imbalance_after||[];subtitle:t("Fold · class","Fold · sınıf")}
                        Plot{sourceChannel:"model";heading:t("Evaluation recall by class","Değerlendirme · sınıf bazlı recall");visible:(modelPane.charts.class_recall||[]).length>0;kind:"category";categoryUnit:"Recall (0–1)";sharedYMax:1;points:modelPane.charts.class_recall||[]}
                        Plot{sourceChannel:"model";heading:t("Native feature importance (top 20)","Model özellik önemi (ilk 20)");visible:(modelPane.charts.importance||[]).length>0;kind:"category";categoryUnit:t("Importance","Önem");Layout.preferredHeight:expanded?650:Math.max(350,(points.length||0)*23+90);points:modelPane.charts.importance||[];subtitle:(modelPane.d.importance||{}).method||""}
                        Plot{sourceChannel:"model";objectName:"boostingLossPlot";heading:t("Model training loss","Model eğitim kaybı");visible:(modelPane.charts.training_loss||[]).length>0;kind:"line";points:modelPane.charts.training_loss||[];xLabel:t("Iteration","İterasyon");yLabel:t("Training objective","Eğitim kaybı");subtitle:t("Mean over folds · training data only · not a validation curve","Fold ortalaması · sadece eğitim verisi · doğrulama eğrisi değildir")}
                        Plot{sourceChannel:"model";objectName:"dnnValidationLossPlot";heading:t("DNN internal validation loss","DNN iç doğrulama kaybı");visible:(modelPane.charts.validation_loss||[]).length>0;kind:"line";points:modelPane.charts.validation_loss||[];xLabel:t("Epoch","Epoch");yLabel:t("Loss","Kayıp");subtitle:t("Internal split after outer preprocessing · not outer test","Dış ön işleme sonrası iç bölme · dış test değildir")}
                        Plot{sourceChannel:"model";objectName:"dnnLearningRatePlot";heading:t("DNN learning rate","DNN öğrenme oranı");visible:(modelPane.charts.learning_rate||[]).length>0;kind:"line";points:modelPane.charts.learning_rate||[];xLabel:"Epoch";yLabel:"LR"}
                        Plot{sourceChannel:"model";heading:t("Feature count before transformation","Dönüşüm öncesi özellik sayısı");visible:(modelPane.charts.feature_count_before||[]).length>0;kind:"category";points:modelPane.charts.feature_count_before||[]}
                        Plot{sourceChannel:"model";heading:t("Feature count after transformation","Dönüşüm sonrası özellik sayısı");visible:(modelPane.charts.feature_count_after||[]).length>0;kind:"category";points:modelPane.charts.feature_count_after||[]}
                        Plot{sourceChannel:"model";heading:t("Selection frequency (first 100)","Seçim sıklığı (ilk 100)");visible:(modelPane.charts.feature_selection_frequency||[]).length>0;kind:"category";points:modelPane.charts.feature_selection_frequency||[]}
                        Plot{sourceChannel:"model";heading:t("Explained variance ratio (first 100)","Açıklanan varyans oranı (ilk 100)");visible:(modelPane.charts.feature_variance_ratio||[]).length>0;kind:"category";points:modelPane.charts.feature_variance_ratio||[];subtitle:t("Fold training only; component axes are not aligned across folds","Yalnızca fold eğitimi; bileşen eksenleri foldlar arasında hizalanmamıştır")}
                        Plot{sourceChannel:"model";heading:t("Fit time per fold (ms)","Fold eğitim süresi (ms)");kind:"category";categoryUnit:"ms";points:modelPane.charts.fit_times||[]}
                        Plot{sourceChannel:"model";heading:t("Predict time per fold (ms)","Fold tahmin süresi (ms)");kind:"category";categoryUnit:"ms";points:modelPane.charts.predict_times||[]}
                        Plot{sourceChannel:"model";heading:t("Actual vs predicted","Gerçek vs tahmin");visible:modelPane.d.task==="regression";kind:"identity";points:modelPane.charts.actual||[];reference:modelPane.charts.identity||[];xLabel:t("Actual","Gerçek");yLabel:t("Predicted","Tahmin")}
                        Plot{sourceChannel:"model";heading:t("Residual vs predicted","Hata vs tahmin");visible:modelPane.d.task==="regression";kind:"scatter";points:modelPane.charts.residual||[];xLabel:t("Predicted","Tahmin");yLabel:t("Residual","Hata")}
                        Plot{sourceChannel:"model";heading:t("Residual distribution","Hata dağılımı");visible:modelPane.d.task==="regression";kind:"bar";points:modelPane.charts.hist||[];histEnd:modelPane.charts.hist_end||0;xLabel:t("Residual","Hata")}
                        Plot{sourceChannel:"model";heading:"Residual Q–Q";visible:modelPane.d.task==="regression";kind:"qq";points:modelPane.charts.qq||[];xLabel:t("Normal quantile","Normal kantil");yLabel:t("Residual","Hata")}
                        Plot{sourceChannel:"model";heading:t("Confusion matrix (normalized)","Karışıklık matrisi (normalize)");visible:modelPane.d.task==="classification";kind:"confusion";points:modelPane.charts.normalized||[];labels:modelPane.d.labels||[];subtitle:t("Rows actual / columns predicted","Satırlar gerçek / sütunlar tahmin")}
                        Plot{sourceChannel:"model";heading:t("ROC curve","ROC eğrisi");visible:modelPane.d.task==="classification"&&(modelPane.charts.per_class||[]).length===0;kind:"roc";points:modelPane.charts.roc||[];xLabel:"FPR";yLabel:"TPR"}
                        Plot{sourceChannel:"model";heading:t("Precision–Recall curve","Precision–Recall eğrisi");visible:modelPane.d.task==="classification"&&(modelPane.charts.per_class||[]).length===0;kind:"pr";points:modelPane.charts.pr||[];xLabel:"Recall";yLabel:"Precision"}
                        Repeater{model:modelPane.charts.per_class||[]
                            delegate:Plot{sourceChannel:"model";required property var modelData;heading:t("ROC · ","ROC · ")+String(modelData.label);kind:"roc";points:modelData.roc||[];xLabel:"FPR";yLabel:"TPR";subtitle:"OvR · AUC: "+(modelData.roc_auc===null?"N/A":Number(modelData.roc_auc).toFixed(4))}
                        }
                        Repeater{model:modelPane.charts.per_class||[]
                            delegate:Plot{sourceChannel:"model";required property var modelData;heading:t("Precision–Recall · ","Precision–Recall · ")+String(modelData.label);kind:"pr";points:modelData.pr||[];xLabel:"Recall";yLabel:"Precision";subtitle:"OvR · AP: "+(modelData.average_precision===null?"N/A":Number(modelData.average_precision).toFixed(4))}
                        }
                        Card{visible:modelPane.d.task==="classification";Layout.fillWidth:true;implicitHeight:rawConf.implicitHeight+24
                            ColumnLayout{id:rawConf;anchors.fill:parent;anchors.margins:12
                                Txt{text:t("Confusion matrix (counts)","Karışıklık matrisi (adet)");font.bold:true}
                                Txt{text:(modelPane.d.labels||[]).join("  |  ");color:muted}
                                Repeater{model:modelPane.charts.confusion||[];Txt{required property var modelData;required property int index;text:(modelPane.d.labels||[])[index]+":   "+modelData.join("  |  ");font.pixelSize:16}}
                            }
                        }
                    }
                    ColumnLayout{visible:modelPane.tab===4&&!!modelPane.d.id;Layout.fillWidth:true
                        Txt{text:t("Fold-specific refitting and evaluation","Fold bazlı yeniden fit ve değerlendirme");font.bold:true;font.pixelSize:18}
                        Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelPane.d.outer_test_used?hues[2]:accent;text:modelPane.d.outer_test_used?t("Independent outer test was explicitly evaluated.","Bağımsız dış test açık onayla değerlendirildi."):t("Independent outer test not scored in this run.","Bu deneyde bağımsız dış test skorlanmadı.")}
                        Repeater{model:modelPane.d.folds||[]
                            Card{required property var modelData;Layout.fillWidth:true;implicitHeight:foldInfo.implicitHeight+22
                                ColumnLayout{id:foldInfo;anchors.fill:parent;anchors.margins:11
                                    Txt{text:"Fold "+modelData.fold+"  •  Train "+modelData.train_count+" / Eval "+modelData.evaluation_count;color:accent;font.bold:true}
                                    Txt{text:modelData.fit_scope+"  •  "+(modelData.pipeline_fit_sha256?"SHA-256 "+modelData.pipeline_fit_sha256.slice(0,16)+"…":t("Pipeline approval: ","Pipeline onayı: ")+(modelPane.d.pipeline_identity||"—"));color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                    Txt{text:Object.keys(modelData.metrics).filter(function(k){return modelData.metrics[k]!==null}).map(function(k){return k+": "+fmt(modelData.metrics[k])}).join("  ·  ");Layout.fillWidth:true;wrapMode:Text.Wrap}
                                }
                            }
                        }
                        Plot{sourceChannel:"model";heading:t("Evaluation fold sizes","Fold değerlendirme boyutları");kind:"category";points:(modelPane.d.folds||[]).map(function(f){return ["Fold "+f.fold,f.evaluation_count]})}
                        Txt{text:t("Fold mean ± descriptive SD","Fold ortalaması ± betimsel SS");font.bold:true}
                        Repeater{model:Object.keys(modelPane.d.fold_mean||[]);Txt{required property string modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData+": "+fmt(modelPane.d.fold_mean[modelData])+" ± "+fmt(modelPane.d.fold_sd[modelData])}}
                    }
                    ColumnLayout{visible:modelPane.tab===5;Layout.fillWidth:true
                        Txt{text:t("Smart Advisor","Akıllı Danışman");font.bold:true;font.pixelSize:18}
                        Repeater{model:(modelPane.d.folds||[]).filter(function(f){return f.feature_diagnostics && f.feature_diagnostics.advisor})
                            Card{required property var modelData;Layout.fillWidth:true;implicitHeight:featureHint.implicitHeight+24;border.color:accent
                                ColumnLayout{id:featureHint;anchors.fill:parent;anchors.margins:12
                                    Txt{text:t("Feature advisor · Fold ","Özellik danışmanı · Fold ")+modelData.fold;font.bold:true;color:accent}
                                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Training fold only · review only","Yalnızca eğitim fold'u · yalnızca inceleme");color:muted}
                                    Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Constant features: ","Sabit özellikler: ")+(modelData.feature_diagnostics.advisor.constant||[]).join(", ")}
                                    Repeater{model:modelData.feature_diagnostics.advisor.suggestions||[]
                                        Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.method==="variance"?t("Review variance filtering for constant features.","Sabit özellikler için varyans filtresini inceleyin."):modelData.method}
                                    }
                                }
                            }
                        }
                        Repeater{model:modelPane.d.advisor||(modelPane.d.feature_approval_id?[]:[t("Configure an experiment to receive guidance.","Öneriler için bir deney çalıştırın.")])
                            Card{required property string modelData;Layout.fillWidth:true;implicitHeight:hint.implicitHeight+24;border.color:accent
                                Txt{id:hint;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:12;wrapMode:Text.Wrap;text:modelData}
                            }
                        }
                    }
                    ColumnLayout{visible:modelPane.tab===6;Layout.fillWidth:true
                        Card{objectName:"candidateRegistryPanel";Layout.fillWidth:true;implicitHeight:candidateLayout.implicitHeight+24
                            ColumnLayout{id:candidateLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:t("Unified model candidate registry","Birleşik model aday kaydı");font.bold:true;font.pixelSize:17;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Session attempts: ","Oturum denemeleri: ")+backend.modelCandidates.length+" · "+t("Current validation evidence: ","Güncel doğrulama kanıtı: ")+backend.modelCandidates.filter(function(r){return r.validation_evidence_current}).length}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("No automatic ranking across incompatible protocols. Export includes all attempts in the application session, including stale datasets.","Uyumsuz protokoller arasında otomatik sıralama yapılmaz. Dışa aktarım eski veri kümeleri dahil uygulama oturumundaki tüm denemeleri içerir.")}
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{objectName:"candidateStatusFilter";id:candidateFilter;Layout.fillWidth:true;model:[t("All statuses","Tüm durumlar"),t("Current","Güncel"),t("Stale","Eski"),t("Running","Çalışıyor"),t("Failed","Başarısız"),t("Cancelled","İptal"),t("Draft","Taslak"),t("Ready","Hazır"),t("Queued","Sırada")]}
                                    Action{objectName:"exportCandidateRegistry";text:t("Export JSON","JSON aktar");enabled:backend.modelCandidates.length>0&&!backend.prepBusy&&!backend.busy&&!backend.cnnBusy&&!backend.scienceBusy;onClicked:modelPane.notice=backend.exportCandidates(turkish)}
                                }
                                readonly property var statusKeys:["","CURRENT","STALE","RUNNING","FAILED","CANCELLED","DRAFT","READY","QUEUED"]
                                readonly property var candidateRows:backend.modelCandidates.filter(function(r){return candidateFilter.currentIndex<=0||r.status===candidateLayout.statusKeys[candidateFilter.currentIndex]})
                                Txt{visible:candidateLayout.candidateRows.length===0;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("No matching attempts. Run an approved experiment to register a candidate.","Eşleşen deneme yok. Bir aday kaydetmek için onaylı bir deney çalıştırın.")}
                                Txt{visible:candidateLayout.candidateRows.length>30;color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Showing newest 30; export contains the full ledger.","Son 30 gösteriliyor; dışa aktarım tüm kayıtları içerir.")}
                                Repeater{model:candidateLayout.candidateRows.slice(0,30)
                                    Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:candidateRow.implicitHeight+16;radius:8;color:dark?"#10182e":"#f5f7ff";border.color:edge
                                        ColumnLayout{id:candidateRow;anchors.fill:parent;anchors.margins:8;spacing:4
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true;text:modelData.model+" · "+modelData.task+" · "+modelData.protocol}
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:modelData.status==="CURRENT"?accent:modelData.status==="STALE"||modelData.status==="FAILED"?hues[2]:muted;text:({CURRENT:t("Current","Güncel"),STALE:t("Stale","Eski"),RUNNING:t("Running","Çalışıyor"),FAILED:t("Failed","Başarısız"),CANCELLED:t("Cancelled","İptal"),DRAFT:t("Draft","Taslak"),READY:t("Ready","Hazır"),QUEUED:t("Queued","Sırada")})[modelData.status]+" · "+({validation:t("Validation","Doğrulama"),independent_test:t("Independent test","Bağımsız test"),exploratory:t("Exploratory","Keşif"),nested_outer_evaluation:t("Nested outer evaluation","İç içe dış değerlendirme")})[modelData.evaluation_scope]}
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Origin: ","Kaynak: ")+({MANUAL:t("Manual","Manuel"),HPO:"HPO",AUTOML:"AutoML"})[modelData.origin]+" · "+t("Execution: ","Yürütme: ")+modelData.execution_state+" · "+t("Arena role: ","Arena rolü: ")+modelData.arena_role}
                                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Data: ","Veri: ")+modelData.source_sha256.slice(0,12)+" · "+t("Candidate: ","Aday: ")+modelData.candidate_id.slice(0,16)+" · "+t("Run: ","Deneme: ")+modelData.run_id.slice(0,12)}
                                        }
                                    }
                                }
                            }
                        }
                        Txt{text:t("Experiment history · current dataset / last 10","Deney geçmişi · mevcut veri / son 10");font.bold:true;font.pixelSize:17}
                        Repeater{model:backend.modelHistory
                            Card{required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:historyRow.implicitHeight+22
                                RowLayout{id:historyRow;anchors.fill:parent;anchors.margins:11
                                    ColumnLayout{Layout.fillWidth:true
                                        Txt{text:modelData.model+" · "+modelData.mode;font.bold:true}
                                        Txt{text:modelData.created_utc+" · "+modelData.target;color:muted;Layout.fillWidth:true;elide:Text.ElideRight}
                                    }
                                    Action{text:t("Open","Aç");enabled:!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:{backend.selectExperiment(index);modelPane.tab=2}}
                                }
                            }
                        }
                    }
                    ColumnLayout{visible:modelPane.tab===7;Layout.fillWidth:true
                        RowLayout{Layout.fillWidth:true
                            Action{text:t("Copy scientific report","Bilimsel raporu kopyala");enabled:!!modelPane.d.id&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.model==="CURRENT";onClicked:{backend.copyText(backend.modelReport());modelPane.notice=t("Copied","Kopyalandı")}}
                            Action{objectName:"exportExperiment";text:t("Export experiment ZIP","Deney ZIP aktar");enabled:!!modelPane.d.id&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&win.workflow.model==="CURRENT";onClicked:modelPane.notice=backend.exportModel(turkish)}
                        }
                        Card{Layout.fillWidth:true;visible:!!modelPane.d.id;implicitHeight:reportInfo.implicitHeight+24
                            ColumnLayout{id:reportInfo;anchors.fill:parent;anchors.margins:12
                                Txt{text:t("Reproducibility manifest","Tekrarlanabilirlik manifesti");font.bold:true;font.pixelSize:17}
                                Txt{text:"ID: "+(modelPane.d.id||"")+"\nSHA-256: "+(modelPane.d.source_sha256||"")+"\n"+JSON.stringify(modelPane.d.environment||{},null,2)+"\n"+JSON.stringify(modelPane.d.model_params||{},null,2);Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{text:"CPU (s): "+fmt(modelPane.d.process_cpu_seconds)+"   RAM (MiB): "+fmt(modelPane.d.rss_before_mib)+" → "+fmt(modelPane.d.rss_after_mib);Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Txt{visible:!!modelPane.d.importance&&!modelPane.d.importance.available;text:t("Native importance unavailable for this model (or no common fold features).","Bu modelde yerleşik önem yok (veya fold ortak özelliği yok).");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{text:(modelPane.d.limitations||[]).join("\n");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{text:t("Prediction preview (up to 50 rows)","Tahmin önizleme (en çok 50 satır)");font.bold:true}
                                Repeater{model:modelPane.d.prediction_preview||[];Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:"#"+modelData.record+"  |  "+fmt(modelData.actual)+" → "+fmt(modelData.predicted)+(modelData.probability===undefined?(modelData.decision_score===undefined?"":"  |  score="+fmt(modelData.decision_score)):"  |  p="+fmt(modelData.probability))}}
                            }
                        }
                    }
                }
            }
            Card {
                Layout.fillHeight: true; Layout.preferredWidth: 250; visible: win.advisorOpen && win.width >= 1150 && !win.cnnPage && !win.sciencePage && !win.prepPage && !win.rolesPage && !win.modelPage
                ColumnLayout { anchors.fill: parent; anchors.margins: 15; spacing: 15
                    Txt { text: t("✦  Smart Advisor","✦  Akıllı Danışman"); font.bold: true; font.pixelSize: 19; color: accent }
                    Action { text: t("Open scientific advisor","Bilimsel danışmanı aç"); enabled: cols.length>0; Layout.fillWidth: true; onClicked: win.openScience(6) }
                    Repeater {
                        model: cols.length ? [[t("Missing cells","Eksik hücre"),String(missingCount),2],[t("Duplicate rows","Tekrar eden satır"),String(p.duplicates),3],[t("No automatic deletion applied","Otomatik silme uygulanmadı"),"",0]] : [[t("Import a dataset to begin","Başlamak için veri yükleyin"),"",0]]
                        delegate: Card { required property var modelData; Layout.fillWidth: true; Layout.preferredHeight: 62; border.color: hues[modelData[2]]
                            RowLayout { anchors.fill: parent; anchors.margins: 9
                                Image { smooth: true; mipmap: true; sourceSize.width: Math.ceil(width * 2); sourceSize.height: Math.ceil(height * 2); Layout.preferredWidth: 25; Layout.preferredHeight: 25; source: "icons/metric"+modelData[2]+(dark?"d":"l")+".svg" }
                                Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: modelData[0]+(modelData[1]!==""?": "+modelData[1]:""); font.pixelSize: 13 }
                            }
                        }
                    }
                    Card { visible: cols.length>0; Layout.fillWidth: true; Layout.preferredHeight: 195; border.color: hues[0]
                        ColumnLayout { anchors.fill: parent; anchors.margins: 10; spacing: 8
                            Txt { text: t("Dataset information","Veri seti bilgisi"); font.bold: true; font.pixelSize: 15 }
                            Txt { Layout.fillWidth: true; elide: Text.ElideMiddle; text: backend.filename }
                            Txt { text: t("Size: ","Boyut: ")+(p.bytes||0)+" B"; color: muted }
                            Txt { text: t("Encoding: ","Kodlama: ")+(p.encoding||""); color: muted }
                            Txt { text: "SHA-256 · "+(p.sha256||"").slice(0,16)+"…"; font.pixelSize: 12; color: muted }
                            Action { text: t("Copy fingerprint","Parmak izini kopyala"); onClicked: backend.copyFingerprint() }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Txt { text: backend.releaseCandidate+" · AURORA"; color: muted; font.pixelSize: 12 }
                }
            }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 30; color: panel; Txt { anchors.verticalCenter: parent.verticalCenter; x: 14; text:  "●  X-Trust PREMIUM  /  "+backend.releaseCandidate+"  /  CPU "+(telemetry.cpu===undefined?"—":telemetry.cpu+"%")+"   RAM "+(telemetry.ram===undefined?"—":telemetry.ram+"%")+"   APP "+(telemetry.app===undefined?"—":telemetry.app+" MiB"); color: muted; font.pixelSize: 12 } }
    }
}

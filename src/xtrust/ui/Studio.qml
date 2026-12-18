import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: win
    visible: true
    width: 1440; height: 900; minimumWidth: 760; minimumHeight: 650
    title: "X-Trust | Research Studio — S001B-03-E01-HF02"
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
    property bool modelPage: false
    property bool arenaPage: false
    property bool prepPage: false
    property bool sciencePage: false
    property int scienceTab: 0
    function openScience(tab) {
        modelPage = false
        prepPage = false
        scienceTab = tab
        sciencePage = true
        if (cols.length && !backend.science.column && !backend.scienceBusy)
            sciencePane.calculate()
    }
    function fmt(v) {
        return v === undefined || v === null ? "—" : typeof v === "number" ? Number(v.toPrecision(6)).toString() : String(v)
    }
    component ScienceCombo: ComboBox {
        id: sc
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
        property real histEnd: 0
        property bool histConstant: false
        property bool expanded: false
        property var hits: []
        property var selected: null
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
            if (!points.length) return
            exportMessage=backend.saveChartPng(pngData(),heading,win.turkish)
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
                Action { text: "PNG"; implicitHeight: 30; implicitWidth: 48; enabled: plot.points.length>0; onClicked: plot.exportPng()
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
                    onPaint: {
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
                        if(isLine){y0=0;if(isEcdf||isProbability)y1=1}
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
    onClosing: function(close) { if (backend.busy) { close.accepted = false; backend.cancel() } else if (backend.scienceBusy || backend.prepBusy) { close.accepted = false } }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 60; color: panel
            RowLayout {
                anchors.fill: parent; anchors.margins: 14; spacing: 14
                Action { text: "☰"; onClicked: win.compact = !win.compact }
                Rectangle { width: 38; height: 38; radius: 11; gradient: Gradient { GradientStop { position: 0; color: "#7765e8" } GradientStop { position: 1; color: "#24b9bd" } }
 Txt { anchors.centerIn: parent; text: "X"; color: "white"; font.bold: true; font.pixelSize: 24 } }
                Txt { text: "X-TRUST"; font.pixelSize: 23; font.bold: true }
                Txt { text: " / RESEARCH STUDIO"; color: muted; visible: win.width > 1100 }
                Item { Layout.fillWidth: true }
                Action { text: win.effects ? t("Aurora: ON", "Aurora: AÇIK") : t("Aurora: OFF", "Aurora: KAPALI"); primary: win.effects; onClicked: win.effects = !win.effects }
                Action { text: turkish ? "TR / EN" : "EN / TR"; onClicked: win.turkish = !win.turkish }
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
                        model: [ ["WORKSPACE","ÇALIŞMA ALANI",""], ["Data Hub","Veri Merkezi","▦"], ["Data Analysis","Veri Analizi","◫"], ["Preprocessing","Ön İşleme","≋"], ["MODELLING","MODELLEME",""], ["Model Selection","Model Seçimi","◇"], ["Hyperparameter Opt.","Hiperparametre Opt.","⚙"], ["AutoML Engine","AutoML Motoru","▷"], ["Model Arena","Model Arenası","▥"], ["TRUST & RESEARCH","GÜVEN & ARAŞTIRMA",""], ["Explainable AI","Açıklanabilir YZ","◎"], ["Robustness Lab","Dayanıklılık Lab.","◇"], ["Fairness Lab","Adalet Lab.","⚖"], ["Uncertainty Lab","Belirsizlik Lab.","∿"], ["Smart Advisor","Akıllı Danışman","✦"], ["Experiments","Deney Yöneticisi","◈"], ["Report Center","Rapor Merkezi","▤"], ["Settings & Diagnostics","Ayarlar ve Tanılama","⚙"] ]
                        delegate: Rectangle {
                            required property var modelData; required property int index
                            Layout.fillWidth: true; Layout.preferredHeight: modelData[2] ? 32 : 24
                            color: (index === 1 && !sciencePage && !prepPage && !modelPage || index === 2 && sciencePage || index === 3 && prepPage || index === 5 && modelPage && !arenaPage || index === 8 && modelPage && arenaPage) ? (dark ? "#203b50" : "#dceff2") : "transparent"; radius: 8
                            RowLayout { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 5; spacing: 8
                                Image { smooth: true; mipmap: true; sourceSize.width: Math.ceil(width * 2); sourceSize.height: Math.ceil(height * 2); visible: modelData[2]!==""; Layout.preferredWidth: 19; Layout.preferredHeight: 19; source: visible ? "icons/nav"+index+(dark?"d":"l")+".svg" : "" }
                                Txt { visible: !compact; Layout.fillWidth: true; elide: Text.ElideRight; text: t(modelData[0],modelData[1]); color: (index === 1 && !sciencePage && !prepPage && !modelPage || index === 2 && sciencePage || index === 3 && prepPage || index === 5 && modelPage && !arenaPage || index === 8 && modelPage && arenaPage) ? accent : muted; font.pixelSize: modelData[2] ? 13 : 10; font.bold: (index === 1 && !sciencePage && !prepPage && !modelPage || index === 2 && sciencePage || index === 3 && prepPage || index === 5 && modelPage && !arenaPage || index === 8 && modelPage && arenaPage) }
                            }
                            MouseArea { anchors.fill: parent; enabled: [1,2,3,5,8,14,16].indexOf(index)>=0; cursorShape: enabled?Qt.PointingHandCursor:Qt.ArrowCursor; onClicked: { if(index===1) {win.sciencePage=false;win.prepPage=false;win.modelPage=false} else if(index===3) {win.sciencePage=false;win.prepPage=true;win.modelPage=false} else if(index===5||index===8){win.sciencePage=false;win.prepPage=false;win.arenaPage=index===8;win.modelPage=true;modelPane.tab=0;if(index===8){compareMode.checked=true;modelPane.tab=backend.labSummary.kind==="comparison"?8:0}} else win.openScience(index===14?6:index===16?7:0) } }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Txt { text: compact ? "●" : "●  LOCAL WORKSPACE"; color: accent; font.pixelSize: 10 }
                }
                }
            }
            ScrollView {
                id: scroll; visible: !win.sciencePage && !win.prepPage && !win.modelPage; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                ColumnLayout {
                    width: scroll.availableWidth; spacing: 10
                    Item { Layout.preferredHeight: 4 }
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
                        Layout.fillWidth: true; columns: scroll.availableWidth < 760 ? 2 : 4; columnSpacing: 10; rowSpacing: 10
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
                        Layout.fillWidth: true; columns: scroll.availableWidth >= 760 ? 3 : 1; columnSpacing: 10; rowSpacing: 10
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
                    Card {
                        Layout.fillWidth: true; Layout.preferredHeight: Math.max(340, Math.min(520, 340 + shown.length * 31))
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
                objectName: "sciencePane"
                visible: win.sciencePage
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                property var d: backend.science
                property var s: d.statistics || ({})
                property var charts: d.charts || ({})
                property string feedback: ""
                function calculate() {
                    feedback = ""
                    backend.analyze(Math.max(0,statA.currentIndex),Math.max(0,statB.currentIndex))
                }
                function copyReport() {
                    feedback=backend.copyScientificReport(win.turkish)?t("✓ Report copied to clipboard","✓ Rapor panoya kopyalandı"):t("Copy failed — calculate first","Kopyalanamadı — önce hesaplayın")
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
                            Txt { text: t("Full original dataset • read-only analysis","Orijinal veri setinin tamamı • salt okunur analiz"); color: accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            RowLayout { Layout.fillWidth: true
                                ColumnLayout { Layout.fillWidth: true; Txt { text: t("Variable A","Değişken A"); color: muted } ScienceCombo { id: statA; objectName: "scienceVariableA"; model: cols; Layout.fillWidth: true; Layout.preferredWidth: 150; enabled: !backend.scienceBusy; currentIndex: { var types=p.types||[]; var first=types.indexOf("numeric"); return first>=0?first:0 } } }
                                ColumnLayout { Layout.fillWidth: true; Txt { text: t("Variable B","Değişken B"); color: muted } ScienceCombo { id: statB; objectName: "scienceVariableB"; model: cols; Layout.fillWidth: true; Layout.preferredWidth: 150; enabled: !backend.scienceBusy; currentIndex: { var types=p.types||[]; var first=types.indexOf("numeric"); var second=types.indexOf("numeric",first+1); return second>=0?second:cols.length>1?1:0 } } }
                                Action { objectName: "runScience"; text: backend.scienceBusy?t("Working…","Hesaplanıyor…"):t("Calculate","Hesapla"); primary: true; enabled: cols.length>0&&!backend.busy&&!backend.scienceBusy&&!backend.prepBusy; onClicked: sciencePane.calculate() }
                            }
                            RowLayout { Layout.fillWidth: true
                                Action { objectName: "copyScienceReport"; text: t("Copy scientific report","Bilimsel raporu kopyala"); enabled: !!sciencePane.d.column && !backend.scienceBusy; onClicked: sciencePane.copyReport() }
                                Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; text: sciencePane.feedback; color: accent }
                            }
                            Txt { visible: !!sciencePane.d.column; Layout.fillWidth: true; wrapMode: Text.Wrap; text: t("Results for: ","Hesaplanan: ")+(sciencePane.d.column||"")+" / "+(sciencePane.d.comparison||""); color: muted }
                            Txt { visible: backend.scienceError!==""; text: backend.scienceError; color: hues[2]; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            ProgressBar { visible: backend.scienceBusy; indeterminate: true; Layout.fillWidth: true }
                        }
                    }
                    GridLayout {
                        Layout.fillWidth: true; columns: sciencePane.availableWidth>=1120?8:sciencePane.availableWidth>=750?4:2; columnSpacing: 6; rowSpacing: 6
                        Repeater {
                            model: [t("Overview","Genel bakış"),t("Descriptive","Betimsel"),t("Distributions","Dağılımlar"),t("Correlation","Korelasyon"),t("Outliers","Aykırı değer"),t("Quality","Veri kalitesi"),t("Smart Advisor","Akıllı Danışman"),t("Report","Rapor")]
                            delegate: Action { required property string modelData; required property int index; Layout.fillWidth: true; text: modelData; primary: win.scienceTab===index; onClicked: win.scienceTab=index }
                        }
                    }
                    Txt { visible: !sciencePane.d.column; Layout.fillWidth: true; wrapMode: Text.Wrap; text: backend.scienceBusy?t("Analyzing the full dataset…","Tüm veri seti analiz ediliyor…"):t("Choose variables and calculate to view results.","Sonuçları görmek için değişken seçip hesaplayın."); color: muted }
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
                            Plot { heading: t("Histogram","Histogram"); subtitle: t("Full-data bin counts","Tüm veriden aralık frekansları"); points: sciencePane.charts.hist || []; histEnd: (sciencePane.d.chartMeta||{}).hist_end || 0; histConstant: !!(sciencePane.d.chartMeta||{}).hist_constant; xLabel: sciencePane.d.column||""; yLabel: t("Count","Adet") }
                            Plot { heading: t("Five-number summary","Beş sayı özeti"); subtitle: t("Min / Q1 / median / Q3 / max","Min / Q1 / medyan / Q3 / maks"); kind: "box"; points: sciencePane.charts.box || [] }
                            Plot { visible: win.scienceTab===2; heading: t("Kernel density estimate","Çekirdek yoğunluk tahmini"); subtitle: t("Gaussian kernel · Silverman normal-reference bandwidth","Gauss çekirdeği · Silverman normal referans bant genişliği"); kind: "line"; points: sciencePane.charts.kde || []; xLabel: sciencePane.d.column||""; yLabel: t("Density","Yoğunluk") }
                            Plot { visible: win.scienceTab===2; heading: "ECDF"; subtitle: t("Empirical cumulative probability • max 500 points","Ampirik birikimli olasılık • en çok 500 nokta"); kind: "ecdf"; yLabel: t("Probability","Olasılık"); points: sciencePane.charts.ecdf || []; xLabel: sciencePane.d.column||"" }
                            Plot { visible: win.scienceTab===2; heading: "Normal Q–Q"; subtitle: t("Theoretical vs observed quantiles • max 500 points","Teorik ve gözlenen çeyrekler • en çok 500 nokta"); kind: "qq"; reference: (sciencePane.d.chartMeta||{}).qq_reference||[]; yLabel: sciencePane.d.column||""; points: sciencePane.charts.qq || []; xLabel: t("Normal quantile","Normal kantil") }
                            Plot { visible: win.scienceTab===2 || !sciencePane.s.finite; heading: t("Top 12 observed values","En sık 12 gözlenen değer"); kind: "category"; points: sciencePane.charts.categories||[]; yLabel: t("Count","Adet") }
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
                            Plot { heading: t("Scatter plot","Saçılım grafiği"); kind: "scatter"; reference: (sciencePane.d.chartMeta||{}).ols_reference||[]; subtitle: t("Paired finite observations • max 500 points","İkili sonlu gözlemler • en çok 500 nokta"); points: sciencePane.charts.scatter||[]; xLabel: sciencePane.d.column||""; yLabel: sciencePane.d.comparison||"" }
                            Plot { heading: t("Pearson heatmap","Pearson ısı haritası"); kind: "heat"; subtitle: t("Up to 6 numeric variables: ","En çok 6 sayısal değişken: ")+(sciencePane.d.matrixLabels||[]).join(" · "); points: sciencePane.d.matrix||[]; labels: sciencePane.d.matrixLabels||[] }
                        }
                        Plot { visible: win.scienceTab===4; heading: t("IQR outlier screening","IQR aykırı değer taraması"); subtitle: t("Sorted observations • amber = IQR flag • max 500 points","Sıralı gözlemler • turuncu = IQR işareti • en çok 500 nokta"); kind: "outlier"; limits: (sciencePane.d.chartMeta||{}).iqr_limits||[]; yLabel: sciencePane.d.column||""; points: sciencePane.charts.outliers||[]; xLabel: t("Sorted observation index","Sıralı gözlem indeksi") }
                        Plot { visible: win.scienceTab===4; heading: t("Five-number summary","Beş sayı özeti"); subtitle: "Min / Q1 / Med / Q3 / Max"; kind: "box"; points: sciencePane.charts.box||[] }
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
                            Plot { heading: t("Quality indicators","Kalite göstergeleri"); subtitle: t("Counts (different units: cells / rows / selected column flags)","Adet (farklı birimler: hücre / satır / seçili sütun işareti)"); kind: "category"; points: [[t("Missing","Eksik"),sciencePane.d.missing||0],[t("Duplicates","Tekrar"),sciencePane.d.duplicates||0],[t("Invalid A","Geçersiz A"),sciencePane.s.invalid||0],[t("IQR","IQR"),sciencePane.s.iqr_outliers||0]] }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; visible: win.scienceTab===7
                            Plot { heading: t("Report summary","Rapor özeti"); subtitle: t("Full-data counts","Tam veri sayımları"); kind: "category"; points: [[t("Finite A","Sonlu A"),sciencePane.s.finite||0],[t("Missing A","Eksik A"),sciencePane.s.missing||0],[t("Invalid A","Geçersiz A"),sciencePane.s.invalid||0]] }
                            Card { Layout.fillWidth: true; implicitHeight: reportBody.implicitHeight+24
                                ColumnLayout { id: reportBody; anchors.fill: parent; anchors.margins: 12
                                    Action { text: t("Copy full report","Tam raporu kopyala"); primary: true; onClicked: sciencePane.copyReport() }
                                    Txt { text: sciencePane.feedback; color: accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                    TextEdit { objectName: "scienceReportText"; Layout.fillWidth: true; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; color: win.ink; font.pixelSize: 13
                                        text: { var revision=backend.science; return backend.reportText(win.turkish) }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            ScrollView {
                id: prepPane
                objectName: "preprocessingPane"
                visible: win.prepPage
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true; contentWidth: availableWidth
                ScrollBar.vertical: SlimBar {}
                ScrollBar.horizontal: SlimBar { policy: ScrollBar.AlwaysOff }
                property int tab: 0
                property int page: 0
                property string partition: "train"
                property bool before: false
                property bool dirty: true
                property string feedback: ""
                property string fingerprint: ""
                property var steps: []
                property var excludedFeatures: []
                property int identifierColumn: -1
                function eligibleFeature(i) { return i!==identifierColumn && i!==targetBox.currentIndex-1 && i!==groupBox.currentIndex-1 && !(modeBox.currentIndex===3 && i===timestampBox.currentIndex-1) }
                function featureRole(i) { if(i===targetBox.currentIndex-1)return t("Target (y)","Hedef (y)"); if(i===groupBox.currentIndex-1)return t("Group","Grup"); if(modeBox.currentIndex===3&&i===timestampBox.currentIndex-1)return t("Timestamp","Zaman"); if(i===identifierColumn)return t("Identifier (excluded)","Kimlik (hariç)"); return eligibleFeature(i)&&excludedFeatures.indexOf(i)<0&&!steps.some(function(s){return s.column===i&&s.method==="drop"})?t("Predictor (X)","Girdi (X)"):t("Excluded","Hariç") }
                function selectedFeatures() { return cols.filter(function(c,i){return eligibleFeature(i)&&excludedFeatures.indexOf(i)<0&&!steps.some(function(s){return s.column===i&&s.method==="drop"})}) }
                function effectiveExcluded() { return excludedFeatures.filter(function(i){return eligibleFeature(i)&&!steps.some(function(s){return s.column===i&&s.method==="drop"})}).concat(identifierColumn>=0?[identifierColumn]:[]) }
                function effectiveSteps() { return steps }
                function selectionValid() { return (identifierColumn<0 || (identifierColumn!==targetBox.currentIndex-1 && identifierColumn!==groupBox.currentIndex-1 && !(modeBox.currentIndex===3 && identifierColumn===timestampBox.currentIndex-1))) && selectedFeatures().length>0 && effectiveSteps().length<=40 && !steps.some(function(s){return (excludedFeatures.indexOf(s.column)>=0 || s.column===identifierColumn) && (s.method!=="drop" || s.column===identifierColumn) || s.method==="knn" && (s.predictors||[s.predictor]).some(function(i){return excludedFeatures.indexOf(i)>=0 || i===identifierColumn})}) }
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
                property var methods: [[ "mean", t("Mean imputation","Ortalama ile doldur")],["median",t("Median imputation","Medyan ile doldur")],["mode",t("Mode (blank cells)","Mod (boş hücreler)")],["standard",t("Standard scaling","Standart ölçekleme")],["minmax","Min–Max"],["robust",t("Robust scaling","Robust ölçekleme")],["clip_iqr",t("IQR clipping","IQR kırpma")],["clip_z",t("Z-score clipping","Z-score kırpma")],["log1p","Log1p"],["ordinal",t("Ordinal encoding","Ordinal kodlama")],["onehot",t("One-hot encoding","One-hot kodlama")],["drop",t("Drop feature","Özelliği çıkar")],["knn",t("KNN (numeric predictors)","KNN (sayısal yardımcılar)")],["boxcox","Box-Cox"],["yeojohnson","Yeo-Johnson"],["ffill",t("Forward fill (ordered)","İleri doldurma (sıralı)")],["bfill",t("Backward fill (retrospective)","Geri doldurma (retrospektif)")],["interpolate",t("Linear interpolation (retrospective)","Doğrusal interpolasyon (retrospektif)")]]
                function markDirty(){dirty=true;feedback=""}
                function resetDataset(){
                    var fp=p.sha256||""
                    if(fp===fingerprint)return
                    fingerprint=fp;steps=[];excludedFeatures=[];identifierColumn=-1;idBox.currentIndex=0;page=0;partition="train";before=false;tab=0;dirty=true;feedback=""
                    targetBox.currentIndex=0;groupBox.currentIndex=0;partitionBox.currentIndex=0;timestampBox.currentIndex=0
                }
                function titleFor(method){for(var i=0;i<methods.length;i++)if(methods[i][0]===method)return methods[i][1];return method}
                function addStep() {
                    if(featureBox.currentIndex<0||methodBox.currentIndex<0)return
                    var step={column:featureBox.currentIndex,method:methods[methodBox.currentIndex][0]}
                    if(step.method==="knn"){step.predictor=predictorBox.currentIndex;step.k=Number(kBox.currentText);if(predictor2.currentIndex>0)step.predictors=[step.predictor,predictor2.currentIndex-1]}
                    steps=steps.concat([step]);markDirty()
                }
                function moveStep(i,delta){
                    var j=i+delta;if(j<0||j>=steps.length)return
                    var copy=steps.slice(),value=copy[i];copy[i]=copy[j];copy[j]=value;steps=copy;markDirty()
                }
                function removeStep(i){steps=steps.filter(function(v,j){return i!==j});markDirty()}
                function draft(){
                    return {schema:"xtrust-pipeline-draft-v1",columns:cols,target:targetBox.currentIndex-1,group:groupBox.currentIndex-1,mode:["random","ordered","stratified","chronological"][modeBox.currentIndex],train:Number(trainBox.currentText),validation:Number(valBox.currentText),seed:Number(seedBox.text),dedup:dedupBox.checked,steps:effectiveSteps(),excluded_features:effectiveExcluded(),identifier_column:identifierColumn,timestamp:timestampBox.currentIndex-1}
                }
                function restore(){
                    var d=backend.loadPrepPlan(turkish)
                    if(d.error){feedback=d.error;return}
                    if(!d.schema)return
                    var a=[50,60,70,75,80,85,90].indexOf(d.train),b=[5,10,15,20,25].indexOf(d.validation)
                    if(a<0||b<0){feedback=t("Unsupported draft ratio in this UI","Taslak oranı bu arayüzde desteklenmiyor");return}
                    targetBox.currentIndex=d.target+1;groupBox.currentIndex=d.group+1;modeBox.currentIndex=["random","ordered","stratified","chronological"].indexOf(d.mode)
                    timestampBox.currentIndex=d.timestamp===undefined?0:d.timestamp+1;trainBox.currentIndex=a;valBox.currentIndex=b;seedBox.text=String(d.seed);dedupBox.checked=d.dedup;identifierColumn=d.identifier_column===undefined?-1:d.identifier_column;idBox.currentIndex=identifierColumn+1;excludedFeatures=(d.excluded_features||[]).filter(function(i){return i!==identifierColumn});steps=d.steps;markDirty()
                    feedback=t("Draft loaded; rerun to fit on current training data","Taslak yüklendi; mevcut eğitim verisinde yeniden çalıştırın")
                }
                function run(){
                    if(targetBox.currentIndex<=0||!selectionValid())return
                    feedback="";page=0;dirty=false
                    backend.runPrepRoles(targetBox.currentIndex-1,groupBox.currentIndex-1,["random","ordered","stratified","chronological"][modeBox.currentIndex],Number(trainBox.currentText),Number(valBox.currentText),Number(seedBox.text),dedupBox.checked,effectiveSteps(),timestampBox.currentIndex-1,effectiveExcluded(),identifierColumn)
                }
                Connections { target: win; function onPChanged(){prepPane.resetDataset()} }
                Connections { target: backend; function onPrepChanged(){if(!backend.prepBusy&&backend.prepError){prepPane.dirty=true}} }
                ColumnLayout {
                    width: prepPane.availableWidth; spacing: 10
                    Item {height:4}
                    Txt { text: t("WORKSPACE  /  PREPROCESSING","ÇALIŞMA ALANI  /  ÖN İŞLEME"); color:muted; font.pixelSize:12 }
                    RowLayout {
                        Layout.fillWidth:true
                        Txt { text:t("Intelligent Preprocessing","Akıllı Veri Ön İşleme");font.pixelSize:28;font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap }
                        Action { text:t("‹ Data Hub","‹ Veri Merkezi");onClicked:win.prepPage=false }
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
                    Card{
                        Layout.fillWidth:true;implicitHeight:prepTop.implicitHeight+24;border.color:accent
                        ColumnLayout{id:prepTop;anchors.fill:parent;anchors.margins:12
                            RowLayout{Layout.fillWidth:true
                                Txt{text:backend.filename||t("Load a CSV in Data Hub","Veri Merkezi'nde CSV yükleyin");color:accent;Layout.fillWidth:true;elide:Text.ElideMiddle;font.bold:true}
                                Action{objectName:"runPreprocessing";text:backend.prepBusy?t("Processing…","İşleniyor…"):t("Run pipeline","Akışı çalıştır");primary:true;enabled:prepPane.selectionValid()&&cols.length>1&&targetBox.currentIndex>0&&!backend.busy&&!backend.prepBusy&&!backend.scienceBusy&&seedBox.acceptableInput&&Number(trainBox.currentText)+Number(valBox.currentText)<100;onClicked:prepPane.run()}
                                Action{objectName:"exportPreprocessing";text:t("Export ZIP","ZIP aktar");enabled:!!prepPane.summary.target&&!prepPane.dirty&&!backend.prepBusy;onClicked:prepPane.feedback=backend.exportPrep(turkish)}
                            }
                            Txt { Layout.fillWidth:true;wrapMode:Text.Wrap;color:prepPane.dirty?hues[2]:accent;text:backend.prepBusy?t("Computing on the original snapshot…","Orijinal veri kopyası üzerinde hesaplanıyor…"):prepPane.dirty?t("Draft changed or not executed. Run before exporting.","Taslak değişti veya çalıştırılmadı. Aktarmadan önce çalıştırın."):prepPane.summary.target?t("Last result: ","Son sonuç: ")+prepPane.summary.target+"  ·  "+prepPane.summary.eligible_rows+t(" rows"," satır"):t("No result yet","Henüz sonuç yok") }
                            Txt { visible:backend.prepError!=="";text:backend.prepError;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2] }
                            Txt { visible:prepPane.feedback!=="";text:prepPane.feedback;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent }
                            ProgressBar{visible:backend.prepBusy;indeterminate:true;Layout.fillWidth:true}
                        }
                    }
                    GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=850?5:2
                        Repeater{model:[t("1 · Split","1 · Veri ayrımı"),t("2 · Pipeline","2 · İşlem akışı"),t("3 · Preview","3 · Önizleme"),t("4 · Audit","4 · Denetim"),t("5 · Validation lab","5 · Doğrulama lab.")]
                            delegate:Action{required property int index;required property string modelData;Layout.fillWidth:true;text:modelData;primary:prepPane.tab===index;onClicked:prepPane.tab=index}
                        }
                    }
                    ColumnLayout{
                        Layout.fillWidth:true;visible:prepPane.tab===0
                        Card{Layout.fillWidth:true;implicitHeight:splitConfig.implicitHeight+28
                            ColumnLayout{id:splitConfig;anchors.fill:parent;anchors.margins:14;spacing:10
                                Txt{text:t("Split configuration","Veri ayrımı ayarları");font.pixelSize:17;font.bold:true}
                                GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=700?2:1
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Protected target","Korunan hedef");color:muted}
                                        ScienceCombo{id:targetBox;objectName:"prepTarget";Layout.fillWidth:true;model:[t("Select target…","Hedef seçin…")].concat(cols);enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}
                                    }
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Optional group column","İsteğe bağlı grup sütunu");color:muted}
                                        ScienceCombo{id:groupBox;objectName:"prepGroup";Layout.fillWidth:true;model:[t("None","Yok")].concat(cols);enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}
                                    }
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Partition method","Bölme yöntemi");color:muted}
                                        ScienceCombo{id:modeBox;objectName:"prepMode";Layout.fillWidth:true;model:[t("Grouped random (seeded)","Gruplu rastgele (seed)"),t("Ordered by current row order","Mevcut satır sırasına göre"),t("Grouped stratified (classification)","Gruplu tabakalı (sınıflandırma)"),t("Verified chronological (ISO timestamp)","Doğrulanmış kronolojik (ISO zaman)")];enabled:!backend.prepBusy;onActivated:prepPane.markDirty()}
                                    }
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Random seed","Rastgelelik tohumu");color:muted}
                                        TextField{id:seedBox;objectName:"prepSeed";Layout.fillWidth:true;implicitHeight:40;text:"42";color:ink;enabled:!backend.prepBusy;validator:IntValidator{bottom:0;top:2147483647} onTextEdited:prepPane.markDirty();background:Rectangle{color:bg;border.color:edge;radius:7}}
                                    }
                                }
                                RowLayout{Layout.fillWidth:true;visible:modeBox.currentIndex===3
                                    Txt{text:t("Timestamp · ISO-8601 · strictly increasing","Zaman damgası · ISO-8601 · kesin artan");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                    ScienceCombo{id:timestampBox;objectName:"prepTimestamp";model:[t("Select…","Seçin…")].concat(cols);Layout.fillWidth:true;onActivated:prepPane.markDirty();enabled:!backend.prepBusy}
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
                        Card{Layout.fillWidth:true;implicitHeight:featureSelection.implicitHeight+28
                            ColumnLayout{id:featureSelection;anchors.fill:parent;anchors.margins:14;spacing:8
                                Txt{text:t("Target & Feature Selection","Hedef ve Özellik Seçimi");font.pixelSize:17;font.bold:true}
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;text:t("Target: ","Hedef: ")+targetBox.currentText+"  •  "+prepPane.selectedFeatures().length+t(" predictors"," girdi");color:accent}
                                RowLayout{Layout.fillWidth:true
                                    Txt{text:t("Identifier column (optional)","Kimlik sütunu (isteğe bağlı)");color:muted;Layout.fillWidth:true}
                                    ScienceCombo{id:idBox;objectName:"prepIdentifier";Layout.fillWidth:true;model:[t("None","Yok")].concat(cols);enabled:!backend.prepBusy;onActivated:{prepPane.identifierColumn=currentIndex-1;prepPane.excludedFeatures=prepPane.excludedFeatures.filter(function(i){return i!==prepPane.identifierColumn});prepPane.markDirty()}}
                                }
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"featureSelectAll";text:t("Select all","Tümünü seç");enabled:!backend.prepBusy;onClicked:{prepPane.excludedFeatures=[];prepPane.markDirty()}}
                                    Action{objectName:"featureClearAll";text:t("Clear all","Temizle");enabled:!backend.prepBusy;onClicked:{prepPane.excludedFeatures=cols.map(function(c,i){return i}).filter(function(i){return prepPane.eligibleFeature(i)});prepPane.markDirty()}}
                                    TextField{id:featureSearch;objectName:"featureSearch";Layout.fillWidth:true;placeholderText:t("Search columns","Sütun ara");color:ink;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Exclude identifiers and columns unavailable at prediction time. Role protection does not detect all target leakage.","Kimlik sütunlarını ve tahmin anında bilinmeyen sütunları hariç tutun. Rol koruması tüm hedef sızıntılarını tespit etmez.")}
                                Repeater{model:cols
                                    ThemeCheck{required property string modelData;required property int index;objectName:"featureChoice"+index;Layout.fillWidth:true;visible:modelData.toLowerCase().indexOf(featureSearch.text.toLowerCase())>=0;text:modelData+" · "+((p.types||[])[index]==="numeric"?t("Numeric","Sayısal"):((p.types||[])[index]||t("Unknown","Bilinmiyor")))+" · "+prepPane.featureRole(index);enabled:!backend.prepBusy&&prepPane.eligibleFeature(index)&&!prepPane.steps.some(function(s){return s.column===index&&s.method==="drop"});checked:prepPane.eligibleFeature(index)&&prepPane.excludedFeatures.indexOf(index)<0&&!prepPane.steps.some(function(s){return s.column===index&&s.method==="drop"});onClicked:{prepPane.excludedFeatures=checked?prepPane.excludedFeatures.filter(function(i){return i!==index}):prepPane.excludedFeatures.concat([index]);prepPane.markDirty()}}
                                }
                                Txt{visible:!prepPane.selectionValid();Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("Select at least one feature; remove conflicting transformations. Transformation limit: 40; feature selection is independent.","En az bir özellik seçin; çakışan dönüşümleri kaldırın. Dönüşüm sınırı: 40; özellik seçimi bağımsızdır.")}
                            }
                        }
                        Plot{heading:t("Requested split","İstenen veri ayrımı");categoryUnit:t("Percent (%)","Yüzde (%)");subtitle:t("Actual counts may differ because related groups stay together","İlişkili gruplar birlikte kaldığı için gerçekleşen oranlar farklı olabilir");kind:"category";points:[[t("Train","Eğitim"),Number(trainBox.currentText)||0],[t("Validation","Doğrulama"),Number(valBox.currentText)||0],[t("Test","Test"),Math.max(0,100-Number(trainBox.currentText)-Number(valBox.currentText))]];visible:cols.length>0}
                    }
                    ColumnLayout{
                        Layout.fillWidth:true;visible:prepPane.tab===1
                        Card{Layout.fillWidth:true;implicitHeight:addConfig.implicitHeight+28
                            ColumnLayout{id:addConfig;anchors.fill:parent;anchors.margins:14;spacing:8
                                Txt{text:t("Add transformation","Dönüşüm ekle");font.pixelSize:17;font.bold:true}
                                RowLayout{Layout.fillWidth:true
                                    ScienceCombo{id:featureBox;objectName:"prepFeature";model:cols;Layout.fillWidth:true;enabled:!backend.prepBusy}
                                    ScienceCombo{id:methodBox;objectName:"prepMethod";model:prepPane.methods.map(function(m){return m[1]});Layout.fillWidth:true;enabled:!backend.prepBusy}
                                    Action{objectName:"prepAdd";text:t("＋ Add","＋ Ekle");primary:true;enabled:!backend.prepBusy&&featureBox.currentIndex>=0&&featureBox.currentIndex!==targetBox.currentIndex-1&&prepPane.steps.length<40&&(methodBox.currentIndex!==12||(predictorBox.currentIndex!==featureBox.currentIndex&&predictorBox.currentIndex!==targetBox.currentIndex-1&&predictorBox.currentIndex!==groupBox.currentIndex-1));onClicked:prepPane.addStep()}
                                }
                                RowLayout{Layout.fillWidth:true;visible:methodBox.currentIndex===12
                                    Txt{text:t("Numeric predictor","Sayısal yardımcı");color:muted}
                                    ScienceCombo{id:predictorBox;objectName:"prepPredictor";model:cols;Layout.fillWidth:true}
                                    ScienceCombo{id:predictor2;objectName:"prepPredictor2";model:[t("Optional second predictor","İsteğe bağlı ikinci yardımcı")].concat(cols);Layout.fillWidth:true}
                                    Txt{text:"k";color:muted}
                                    ScienceCombo{id:kBox;objectName:"prepK";model:[1,3,5,7,9,11,15];currentIndex:2;Layout.preferredWidth:90}
                                }
                                Txt{visible:methodBox.currentIndex>=15;text:t("Ordered fills stay within each partition and group. Backward fill/interpolation use future values: retrospective only, NOT forecasting.","Sıralı doldurma bölüm ve grup içinde kalır. Geri doldurma/interpolasyon gelecek değer kullanır: yalnızca retrospektif analiz, TAHMİN için değil.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap}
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
                                    delegate:Rectangle{required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:46;color:bg;radius:7;border.color:edge
                                        RowLayout{anchors.fill:parent;anchors.margins:5
                                            Txt{text:(index+1)+". "+(cols[modelData.column]||"—")+"  ·  "+prepPane.titleFor(modelData.method)+(modelData.method==="knn"?" · "+(modelData.predictors||[modelData.predictor]).map(function(j){return cols[j]}).join(", ")+" · k="+modelData.k:"");Layout.fillWidth:true;elide:Text.ElideRight}
                                            Action{text:"↑";implicitHeight:32;enabled:!backend.prepBusy&&index>0;onClicked:prepPane.moveStep(index,-1)}
                                            Action{text:"↓";implicitHeight:32;enabled:!backend.prepBusy&&index<prepPane.steps.length-1;onClicked:prepPane.moveStep(index,1)}
                                            Action{text:"×";implicitHeight:32;enabled:!backend.prepBusy;onClicked:prepPane.removeStep(index)}
                                        }
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout{Layout.fillWidth:true;visible:prepPane.tab===4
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
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Method","Yöntem");color:muted}ScienceCombo{id:cvMode;objectName:"cvMode";model:["K-Fold","Stratified K-Fold","Group K-Fold","Walk-forward"];Layout.fillWidth:true}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:"K";color:muted}ScienceCombo{id:cvK;objectName:"cvK";model:[2,3,4,5,6,7,8,9,10];currentIndex:3;Layout.fillWidth:true}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Gap (rows)","Boşluk (satır)");color:muted}ScienceCombo{id:cvGap;objectName:"cvGap";model:[0,1,2,5,10,20];Layout.fillWidth:true;enabled:cvMode.currentIndex===3}}
                                    ColumnLayout{Layout.fillWidth:true;Txt{text:t("Timestamp","Zaman damgası");color:muted}ScienceCombo{id:cvTime;objectName:"cvTime";model:[t("Select…","Seçin…")].concat(cols);Layout.fillWidth:true;enabled:cvMode.currentIndex===3}}
                                }
                                RowLayout{Layout.fillWidth:true
                                    Action{objectName:"createValidation";primary:true;text:t("Generate folds","Fold üret");enabled:!!prepPane.summary.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.scienceBusy&&seedBox.acceptableInput;onClicked:backend.createValidation(["kfold","stratified","group","walk"][cvMode.currentIndex],Number(cvK.currentText),Number(seedBox.text),cvTime.currentIndex-1,Number(cvGap.currentText))}
                                    Action{objectName:"exportValidation";text:t("Export last fold plan","Son fold planını aktar");enabled:backend.validationReady&&!backend.prepBusy&&!prepPane.dirty;onClicked:prepPane.feedback=backend.exportValidation(turkish)}
                                }
                                Txt{visible:!!prepPane.summary.validation_advice;text:t("Advisor suggestion (review study design): ","Danışman önerisi (araştırma tasarımını kontrol edin): ")+({walk:"Walk-forward",group:"Group K-Fold",stratified:"Stratified K-Fold",kfold:"K-Fold"}[prepPane.summary.validation_advice]||"");color:accent;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Txt{text:t("K-Fold also keeps related raw groups together. Walk-forward requires a verified chronological outer split.","K-Fold ilişkili ham kayıtları da birlikte tutar. Walk-forward için doğrulanmış kronolojik dış ayrım gerekir.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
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
                        Layout.fillWidth:true;visible:prepPane.tab===2||prepPane.tab===3
                        Txt{visible:!prepPane.summary.target;text:t("Run the pipeline to see partition results.","Bölüm sonuçlarını görmek için akışı çalıştırın.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                        Txt{visible:!!prepPane.summary.target&&prepPane.dirty;text:t("Previous result shown; current draft is not applied.","Önceki sonuç gösteriliyor; mevcut taslak uygulanmadı.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap}
                        GridLayout{Layout.fillWidth:true;columns:prepPane.availableWidth>=680?4:2;visible:!!prepPane.summary.target
                            Repeater{model:[[t("Train","Eğitim"),(prepPane.summary.counts||{}).train],[t("Validation","Doğrulama"),(prepPane.summary.counts||{}).validation],[t("Test","Test"),(prepPane.summary.counts||{}).test],[t("Duplicates removed","Kaldırılan tekrar"),prepPane.summary.removed_exact_duplicates]]
                                delegate:Card{required property var modelData;required property int index;Layout.fillWidth:true;Layout.preferredHeight:84;border.color:hues[index]
                                    ColumnLayout{anchors.fill:parent;anchors.margins:10;Txt{text:modelData[0];color:muted;Layout.fillWidth:true;elide:Text.ElideRight}Txt{text:fmt(modelData[1]);color:hues[index];font.pixelSize:25;font.bold:true}}
                                }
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
                            Plot{heading:t("Before · ","Önce · ")+compareFeature.currentText;subtitle:t("Original numeric values · current page only","Orijinal sayısal değerler · yalnızca mevcut sayfa");kind:"scatter";points:prepPane.numericPoints(prepPane.beforePage,compareFeature.currentText);xLabel:t("Source record","Kaynak kayıt");yLabel:compareFeature.currentText}
                            Plot{heading:t("After · ","Sonra · ")+compareFeature.currentText;subtitle:t("Transformed values · current page; removed/encoded features may have no series","Dönüşen değerler · mevcut sayfa; çıkarılan/kodlanan özelliklerde seri olmayabilir");kind:"scatter";points:prepPane.numericPoints(prepPane.afterPage,compareFeature.currentText);xLabel:t("Source record","Kaynak kayıt");yLabel:compareFeature.currentText}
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
                                    Plot{heading:t("Before histogram","Önce histogram");points:(distributionLayout.d.before||{}).hist||[];histEnd:(distributionLayout.d.before||{}).end||0;histConstant:!!(distributionLayout.d.before||{}).constant;xLabel:distFeature.currentText;yLabel:t("Count","Adet")}
                                    Plot{heading:t("After histogram","Sonra histogram");points:(distributionLayout.d.after||{}).hist||[];histEnd:(distributionLayout.d.after||{}).end||0;histConstant:!!(distributionLayout.d.after||{}).constant;xLabel:distFeature.currentText;yLabel:t("Count","Adet")}
                                    Plot{heading:t("Before box plot","Önce kutu grafiği");kind:"box";points:(distributionLayout.d.before||{}).box||[];yLabel:distFeature.currentText}
                                    Plot{heading:t("After box plot","Sonra kutu grafiği");kind:"box";points:(distributionLayout.d.after||{}).box||[];yLabel:distFeature.currentText}
                                }
                            }
                        }
                        Card{visible:prepPane.tab===3&&!!prepPane.summary.target;Layout.fillWidth:true;implicitHeight:auditLayout.implicitHeight+24;border.color:accent
                            ColumnLayout{id:auditLayout;anchors.fill:parent;anchors.margins:12;spacing:8
                                Txt{text:t("Leakage controls","Veri sızıntısı kontrolleri");font.bold:true;font.pixelSize:17;color:accent}
                                Txt{text:(prepPane.summary.fit_scope==="train_only"?t("✓ Train-only fitting","✓ Yalnızca eğitimde fit"):t("✓ Train fit + partition-local ordered operations","✓ Eğitimde fit + bölüm içi sıralı işlemler"))+t(" · protected target · 0 cross-partition raw groups"," · korunan hedef · bölümler arası ham grup çakışması 0");Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent}
                                Txt{text:t("Raw group isolation is not a guarantee against every form of leakage. Review timestamps, target proxies, identifier columns and domain groups.","Ham grup ayrımı tüm veri sızıntısı türlerini garanti etmez. Zaman damgalarını, hedef vekillerini, kimlik sütunlarını ve alan gruplarını inceleyin.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{visible:!!prepPane.summary.retrospective_future_values;text:t("WARNING: future-value fill used. Not valid for forecasting.","UYARI: gelecek değerlerle doldurma kullanıldı. Tahmin için geçerli değildir.");color:hues[2];Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true}
                                Txt{visible:prepPane.summary.split_mode==="stratified";text:t("Actual class counts (groups kept whole)","Gerçekleşen sınıf sayıları (gruplar korunur)")+": "+JSON.stringify(prepPane.summary.class_counts||{},null,2);Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted}
                                Txt{text:t("Leakage risk flags · training only","Sızıntı risk işaretleri · yalnızca eğitim");font.bold:true;color:accent}
                                Repeater{model:prepPane.summary.leakage_flags||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:modelData.column+" · "+(modelData.kind==="exact_target_copy"?t("Exact target copy","Hedefin birebir kopyası"):t("Unique values: review identifier/proxy","Tekil değerler: kimlik/vekil kontrolü"))}
                                }
                                Txt{text:t("Smart Advisor · original training features only","Akıllı Danışman · yalnızca ham eğitim özellikleri");font.bold:true;color:accent;font.pixelSize:17}
                                Txt{visible:(prepPane.summary.advisor_train_only||[]).length===0;text:t("No blank-cell recommendation under these rules.","Bu kurallara göre boş hücre önerisi yok.");color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                Repeater{model:prepPane.summary.advisor_train_only||[]
                                    delegate:Txt{required property var modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData.column+" · "+prepPane.titleFor(modelData.method)+" · "+t("Training blanks: ","Eğitimde boş: ")+modelData.blank_train;color:ink}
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
                            Plot{heading:t("Actual split counts","Gerçekleşen bölüm sayıları");subtitle:t("Whole groups are never split","Gruplar hiçbir zaman bölünmez");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.counts||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.counts||{}).validation||0],[t("Test","Test"),(prepPane.summary.counts||{}).test||0]]}
                            Plot{heading:t("Original blank feature cells","Orijinal boş özellik hücreleri");subtitle:t("Before pipeline · same retained source records","İşlem öncesi · aynı korunan kaynak kayıtları");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.before_missing_feature_cells||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.before_missing_feature_cells||{}).validation||0],[t("Test","Test"),(prepPane.summary.before_missing_feature_cells||{}).test||0]]}
                            Plot{heading:t("Remaining blank feature cells","Kalan boş özellik hücreleri");subtitle:t("After pipeline · audit only","İşlem sonrası · yalnızca denetim");kind:"category";points:[[t("Train","Eğitim"),(prepPane.summary.missing_feature_cells||{}).train||0],[t("Validation","Doğrulama"),(prepPane.summary.missing_feature_cells||{}).validation||0],[t("Test","Test"),(prepPane.summary.missing_feature_cells||{}).test||0]]}
                        }

                    }
                }
            }
            ScrollView {
                id: modelPane
                objectName: "modelPane"
                visible: win.modelPage; Layout.fillWidth:true; Layout.fillHeight:true; clip:true;contentWidth:availableWidth
                ScrollBar.vertical:SlimBar{}
                ScrollBar.horizontal:SlimBar{policy:ScrollBar.AlwaysOff}
                property int tab:0
                property var d:backend.modelSummary
                property var charts:modelPane.d.charts||({})
                property var metadata:backend.prepSummary
                property var fittedFeatures: (metadata.output_columns||[]).filter(function(c,i){return i!==metadata.target_output_index && c!==metadata.group_column && c!==metadata.timestamp_column})
                property string notice:""
                property string taskKey: taskModel.currentIndex===0?"regression":"classification"
                property var catalog: backend.modelSpecs(taskKey)
                property var models: catalog.map(function(m){return m.label})
                property var modelKeys: catalog.map(function(m){return m.key})
                property string modelKey: modelKeys[algorithm.currentIndex]||""
                property var fields: catalog[algorithm.currentIndex]?catalog[algorithm.currentIndex].parameters:[]
                property var values: ({})
                onModelKeyChanged: values=({})
                onTaskKeyChanged: { values=({}); comparisonModels=[]; comparisonMetrics=[]; comparisonParams=({}) }
                property var comparisonModels: []
                property var comparisonMetrics: []
                property var comparisonParams: ({})
                function comparisonValue(key,f){var p=comparisonParams[key]||{};return p[f.key]===undefined?f.default:p[f.key]}
                function setComparisonValue(key,f,v){var next=Object.assign({},comparisonParams);var p=Object.assign({},next[key]||{});p[f.key]=v;next[key]=p;comparisonParams=next}
                function comparisonConfig(){return comparisonModels.map(function(key){var spec=catalog.find(function(m){return m.key===key});var p={};spec.parameters.forEach(function(f){var v=comparisonValue(key,f);p[f.key]=f.kind==="choice"?v:Number(v)});return {name:key,params:p}})}
                function comparisonValid(){return comparisonModels.every(function(key){var spec=catalog.find(function(m){return m.key===key});return spec&&spec.parameters.every(function(f){var v=comparisonValue(key,f);return f.kind==="choice"?f.choices.indexOf(v)>=0:String(v).trim()!==""&&isFinite(Number(v))&&Number(v)>=f.minimum&&Number(v)<=f.maximum&&(f.kind!=="integer"||Math.floor(Number(v))===Number(v))})})}
                function toggleChoice(items,key,checked){return checked?items.concat([key]):items.filter(function(x){return x!==key})}
                property var modeKeys:["holdout","kfold","stratified","group","walk","test"]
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
                function run(){
                    notice=""
                    var cfg={}
                    for(var i=0;i<fields.length;i++){var f=fields[i];cfg[f.key]=f.kind==="choice"?valueFor(f):Number(valueFor(f))}
                    backend.runModelConfigured(taskKey,modelKey,modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),Number(gapCount.currentText),cfg,testConfirm.checked)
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
                        Txt{text:win.arenaPage?t("Model Arena","Model Arenası"):t("Scientific Model Training","Bilimsel Model Eğitimi");font.pixelSize:28;font.bold:true;Layout.fillWidth:true;wrapMode:Text.Wrap}
                        Action{text:t("‹ Preprocessing","‹ Ön İşleme");onClicked:{win.modelPage=false;win.prepPage=true}}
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
                    GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>850?4:2
                        Repeater{model:[t("Configuration","Yapılandırma"),t("Training","Eğitim"),t("Metrics","Metrikler"),t("Charts","Grafikler"),t("Validation","Doğrulama"),t("Advisor","Danışman"),t("Experiments","Deneyler"),t("Report","Rapor"),t("Comparison","Karşılaştırma")]
                            Action{required property string modelData;required property int index;Layout.fillWidth:true;Layout.preferredWidth:1;primary:modelPane.tab===index;text:modelData;onClicked:modelPane.tab=index}
                        }
                    }
                    Card{Layout.fillWidth:true;implicitHeight:sourceInfo.implicitHeight+24
                        ColumnLayout{id:sourceInfo;anchors.fill:parent;anchors.margins:12;spacing:6
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;font.bold:true;text:modelPane.metadata.target? t("Dataset: ","Veri: ")+backend.filename+"  •  "+t("Target: ","Hedef: ")+modelPane.metadata.target:t("Run preprocessing first","Önce ön işleme akışını çalıştırın");color:modelPane.metadata.target?accent:hues[2]}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:modelPane.metadata.target?t("Train / Validation / Test: ","Eğitim / Doğrulama / Test: ")+modelPane.metadata.counts.train+" / "+modelPane.metadata.counts.validation+" / "+modelPane.metadata.counts.test+"   •   "+modelPane.metadata.split_mode:""}
                            Txt{objectName:"fittedFeatureSummary";visible:!!modelPane.metadata.target;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Fitted predictors (X): ","İşlenmiş girdiler (X): ")+modelPane.fittedFeatures.length+" · "+modelPane.fittedFeatures.join(", ")}
                            Txt{visible:!!modelPane.metadata.target;Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Target (y): ","Hedef (y): ")+modelPane.metadata.target+t(" · Group: "," · Grup: ")+(modelPane.metadata.group_column||"—")+t(" · Timestamp: "," · Zaman: ")+(modelPane.metadata.timestamp_column||"—")}
                            Txt{visible:prepPane.dirty;Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:t("The preprocessing draft is not fitted. Run it before training.","Ön işleme taslağı çalıştırılmadı. Modelden önce akışı çalıştırın.")}
                            Txt{visible:modelPane.tab!==8&&!!modelPane.d.id;Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:t("Displayed experiment: ","Görüntülenen deney: ")+(modelPane.d.model_label||modelPane.d.model)+" · "+modelPane.d.target+" · "+modelPane.d.mode}
                            ProgressBar{visible:backend.modelBusy;indeterminate:true;Layout.fillWidth:true}
                            Txt{visible:backend.modelError!=="";Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.modelError}
                            Txt{visible:modelPane.notice!=="";Layout.fillWidth:true;wrapMode:Text.Wrap;color:accent;text:modelPane.notice}
                        }
                    }
                    Card{visible:modelPane.tab===0&&!compareMode.checked;Layout.fillWidth:true;implicitHeight:multiCfg.implicitHeight+26
                        ColumnLayout{id:multiCfg;anchors.fill:parent;anchors.margins:13;spacing:8
                            ThemeCheck{id:showMultiTarget;text:t("Multi-target exploratory validation","Çoklu hedef keşif doğrulaması");checked:false}
                            ColumnLayout{visible:showMultiTarget.checked;Layout.fillWidth:true;spacing:8
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Numeric data only. Separate random 75/25 validation, seed 42. Not suitable for grouped or temporal data.","Yalnızca sayısal veri. Ayrı rastgele %75/%25 doğrulama, seed 42. Grup veya zaman serisi verilerine uygun değildir.")}
                            ScienceCombo{id:multiTask;Layout.fillWidth:true;model:[t("Multi-label classification","Çok etiketli sınıflandırma"),t("Multi-output regression","Çok hedefli regresyon")]}
                            ScienceCombo{id:multiAlgorithm;Layout.fillWidth:true;model:multiTask.currentIndex===0?["logistic","tree","rf","extra","mlp"]:["ridge","linear","tree_reg","rf","extra","mlp"]}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Choose independent roles for this exploratory run. Protected columns cannot be selected.","Bu keşif çalışması için bağımsız roller seçin. Korunan sütunlar seçilemez.")}
                            Repeater{id:multiRoles;model:cols
                                RowLayout{required property string modelData;required property int index;Layout.fillWidth:true
                                    Txt{text:modelData;Layout.fillWidth:true}
                                    ScienceCombo{objectName:"multiRole"+index;Layout.preferredWidth:150;enabled:index!==prepPane.identifierColumn&&index!==groupBox.currentIndex-1&&index!==timestampBox.currentIndex-1;onEnabledChanged:if(!enabled)currentIndex=0;model:[t("Exclude","Hariç"),t("Predictor","Girdi"),t("Target","Hedef")]}
                                }
                            }
                            Action{Layout.fillWidth:true;text:t("Run multi-target validation","Çoklu hedef doğrulaması");enabled:cols.length>=3&&groupBox.currentIndex===0&&modeBox.currentIndex!==3&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy;onClicked:{
                                var f=[], y=[];for(var i=0;i<cols.length;i++){var control=multiRoles.itemAt(i).children[1];var role=control.enabled?control.currentIndex:0;if(role===1)f.push(cols[i]);if(role===2)y.push(cols[i])}
                                backend.runMultiTarget(f,y,multiTask.currentIndex===0?"multilabel":"multioutput_regression",multiAlgorithm.currentText,[prepPane.identifierColumn,groupBox.currentIndex-1,timestampBox.currentIndex-1].filter(function(i){return i>=0}).map(function(i){return cols[i]}))
                            }}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.labSummary.error||""}
                            Txt{Layout.fillWidth:true;visible:!!backend.labSummary.validation_mode;text:t("Validation rows: ","Doğrulama satırları: ")+(backend.labSummary.validation_rows||0)}
                            Action{Layout.fillWidth:true;visible:backend.labSummary.validation_mode==="random_holdout_75_25";enabled:!backend.prepBusy;text:t("Export multi-target report (JSON)","Çoklu hedef raporunu aktar (JSON)");onClicked:multiExportStatus.text=backend.exportMultiTarget(win.turkish)}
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
                                    Plot{heading:"ROC · "+String(modelData.label);kind:"roc";points:modelData.roc||[];xLabel:"FPR";yLabel:"TPR";subtitle:"AUC: "+(modelData.roc_auc===null?"N/A":Number(modelData.roc_auc).toFixed(4))}
                                    Plot{heading:"PR · "+String(modelData.label);kind:"pr";points:modelData.pr||[];xLabel:"Recall";yLabel:"Precision";subtitle:"AP: "+(modelData.average_precision===null?"N/A":Number(modelData.average_precision).toFixed(4))}
                                }
                            }
                        }
                    }
                    }
                    Card{visible:modelPane.tab===0;Layout.fillWidth:true;implicitHeight:cfg.implicitHeight+26
                        ColumnLayout{id:cfg;anchors.fill:parent;anchors.margins:13;spacing:9
                            Txt{text:t("Model and validation configuration","Model ve doğrulama yapılandırması");font.bold:true;font.pixelSize:18}
                            RowLayout{Layout.fillWidth:true
                                Action{text:t("Single Model","Tek model");primary:!compareMode.checked;Layout.fillWidth:true;enabled:!backend.prepBusy;onClicked:compareMode.checked=false}
                                Action{text:t("Multi-Model Comparison","Çoklu model karşılaştırması");primary:compareMode.checked;Layout.fillWidth:true;enabled:!backend.prepBusy;onClicked:compareMode.checked=true}
                            }
                            GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?2:1;columnSpacing:12
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Problem","Problem");color:muted}
                                    ScienceCombo{id:taskModel;objectName:"modelTask";model:[t("Regression","Regresyon"),t("Classification (binary / multiclass)","Sınıflandırma (ikili / çok sınıflı)")];Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:{algorithm.currentIndex=0;modelPane.values=({})}}
                                }
                                ColumnLayout{visible:!compareMode.checked;Layout.fillWidth:true
                                    Txt{text:t("Algorithm","Algoritma");color:muted}
                                    ScienceCombo{id:algorithm;objectName:"modelAlgorithm";model:modelPane.models;Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:{modelPane.values=({});testConfirm.checked=false}}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:t("Evaluation strategy","Değerlendirme stratejisi");color:muted}
                                    ScienceCombo{id:validationMode;objectName:"modelValidation";model:[t("Holdout – validation","Holdout – doğrulama"),"K-Fold","Stratified K-Fold","Group K-Fold","Walk-Forward",t("Independent test (final)","Bağımsız test (final)")];Layout.fillWidth:true;enabled:!backend.modelBusy;onActivated:testConfirm.checked=false}
                                }
                                ColumnLayout{Layout.fillWidth:true
                                    Txt{text:"Seed";color:muted}
                                    TextField{id:modelSeed;objectName:"modelSeed";text:"42";color:ink;Layout.fillWidth:true;validator:IntValidator{bottom:0;top:2147483647} enabled:!backend.modelBusy;background:Rectangle{color:bg;border.color:edge;radius:7}}
                                }
                                ColumnLayout{Layout.fillWidth:true;visible:validationMode.currentIndex>0&&validationMode.currentIndex<5
                                    Txt{text:t("Number of folds","Fold sayısı");color:muted}
                                    ScienceCombo{id:foldCount;objectName:"modelFolds";model:[2,3,4,5,6,7,8,9,10];currentIndex:3;Layout.fillWidth:true;enabled:!backend.modelBusy}
                                }
                                ColumnLayout{Layout.fillWidth:true;visible:validationMode.currentIndex===4
                                    Txt{text:t("Gap (rows)","Boşluk (satır)");color:muted}
                                    ScienceCombo{id:gapCount;objectName:"modelGap";model:[0,1,2,3,5,10,20,50];Layout.fillWidth:true;enabled:!backend.modelBusy}
                                }
                            }
                            ThemeCheck{id:compareMode;objectName:"compareMode";visible:false;checked:false;onCheckedChanged:if(checked&&validationMode.currentIndex===5)validationMode.currentIndex=0;text:t("Compare multiple models","Birden fazla modeli karşılaştır");enabled:!backend.prepBusy}
                            ColumnLayout{visible:compareMode.checked;Layout.fillWidth:true
                                RowLayout{Action{objectName:"featureSelectAll";text:t("Select all","Tümünü seç");enabled:!backend.prepBusy;onClicked:modelPane.comparisonModels=modelPane.modelKeys.slice()} Action{objectName:"featureClearAll";text:t("Clear all","Temizle");enabled:!backend.prepBusy;onClicked:modelPane.comparisonModels=[]}}
                                Txt{text:t("Models","Modeller")+" ("+modelPane.comparisonModels.length+")";font.bold:true}
                                GridLayout{Layout.fillWidth:true;columns:modelPane.availableWidth>700?3:1
                                    Repeater{model:modelPane.catalog
                                        ThemeCheck{required property var modelData;objectName:"compare_model_"+modelData.key;text:modelData.label;checked:modelPane.comparisonModels.indexOf(modelData.key)>=0;enabled:!backend.prepBusy;onClicked:modelPane.comparisonModels=modelPane.toggleChoice(modelPane.comparisonModels,modelData.key,checked)}
                                    }
                                }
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
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("Independent test is locked during comparison.","Karşılaştırmada bağımsız test kilitlidir.")}
                                Action{objectName:"runComparison";Layout.fillWidth:true;primary:true;text:t("Train & compare","Eğit ve karşılaştır");enabled:!!modelPane.metadata.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.busy&&!backend.scienceBusy&&modelSeed.acceptableInput&&validationMode.currentIndex!==5&&modelPane.comparisonModels.length>0&&modelPane.comparisonMetrics.length>0&&modelPane.comparisonValid();onClicked:backend.runComparison(modelPane.taskKey,modelPane.comparisonConfig(),modelPane.comparisonMetrics,modelPane.modeKeys[validationMode.currentIndex],Number(foldCount.currentText),Number(modelSeed.text),Number(gapCount.currentText))}
                                ProgressBar{visible:backend.comparisonBusy;from:0;to:Math.max(1,backend.comparisonProgress.total||1);value:backend.comparisonProgress.done||0;Layout.fillWidth:true}
                                RowLayout{visible:backend.comparisonBusy;Layout.fillWidth:true
                                    Txt{Layout.fillWidth:true;text:(backend.comparisonProgress.done||0)+" / "+(backend.comparisonProgress.total||0)+"  "+(backend.comparisonProgress.model||"")}
                                    Action{objectName:"cancelComparison";text:t("Cancel after current model","Mevcut modelden sonra iptal");onClicked:backend.cancelComparison()}
                                }
                                Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:hues[2];text:backend.labSummary.error||""}
                                Action{objectName:"openComparison";visible:backend.labSummary.kind==="comparison";Layout.fillWidth:true;text:t("Open comparison results","Karşılaştırma sonuçlarını aç");onClicked:modelPane.tab=8}

                            }
                            ColumnLayout{visible:!compareMode.checked;Layout.fillWidth:true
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
                            ThemeCheck{id:testConfirm;objectName:"modelTestConfirm";visible:validationMode.currentIndex===5;text:t("Final evaluation only – I will not tune on test scores","Yalnız final değerlendirme – test skoruyla ayar yapmayacağım");enabled:!backend.modelBusy}
                            Txt{Layout.fillWidth:true;wrapMode:Text.Wrap;color:muted;text:t("CV refits the entire stateless preprocessing recipe in each raw outer-training fold. Group and timestamp columns excluded from predictors. Numeric regression / binary and multiclass classification.","CV, her ham dış eğitim fold'unda stateless ön işleme tarifini yeniden fit eder. Grup ve zaman sütunları tahmin edici değildir. Sayısal regresyon / ikili ve çok sınıflı sınıflandırma.")}
                            Action{objectName:"runModel";primary:true;Layout.fillWidth:true;text:t("▶ Train and evaluate","▶ Eğit ve değerlendir");enabled:!!modelPane.metadata.target&&!prepPane.dirty&&!backend.prepBusy&&!backend.scienceBusy&&!backend.busy&&modelSeed.acceptableInput&&modelPane.validParameters()&&(validationMode.currentIndex!==5||testConfirm.checked);onClicked:modelPane.run()}
                            }
                        }
                    }
                    Txt { visible:modelPane.tab===8&&backend.labSummary.kind!=="comparison"; Layout.fillWidth:true; wrapMode:Text.Wrap; text:t("Run a comparison in Configuration first.","Önce Yapılandırma bölümünde karşılaştırma çalıştırın.") }
                                ColumnLayout{Layout.fillWidth:true;visible:modelPane.tab===8&&backend.labSummary.kind==="comparison"
                                    property var comparisonRows: backend.labSummary.kind==="comparison" ? (backend.labSummary.rows||[]) : []
                                    property var metrics: backend.labSummary.kind==="comparison" ? (backend.labSummary.metrics||[]) : []
                                    id: comparisonResults; objectName:"comparisonResults"
                                    property var distributions: ((backend.labSummary.statistics||{}).distributions||{})[rankMetric.currentText]||[]
                                    RowLayout { Layout.fillWidth:true
                                        Action { objectName:"comparisonExport_json"; text:"JSON"; enabled:!backend.prepBusy; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"json") }
                                        Action { objectName:"comparisonExport_csv"; text:"CSV"; enabled:!backend.prepBusy; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"csv") }
                                        Action { objectName:"comparisonExport_xlsx"; text:"XLSX"; enabled:!backend.prepBusy; onClicked:comparisonExportStatus.text=backend.exportComparison(win.turkish,"xlsx") }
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
                    ColumnLayout{Layout.fillWidth:true;visible:modelPane.tab===1||modelPane.tab===2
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
                                    Repeater{model:Object.keys(modelPane.d.metrics||{})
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
                            }
                        }
                    }
                    GridLayout{visible:modelPane.tab===3&&!!modelPane.d.id;Layout.fillWidth:true;columns:modelPane.availableWidth>=700?2:1
                        Plot{heading:t("Native feature importance (top 20)","Model özellik önemi (ilk 20)");visible:(modelPane.charts.importance||[]).length>0;kind:"category";categoryUnit:t("Importance","Önem");Layout.preferredHeight:expanded?650:Math.max(350,(points.length||0)*23+90);points:modelPane.charts.importance||[];subtitle:(modelPane.d.importance||{}).method||""}
                        Plot{objectName:"boostingLossPlot";heading:t("Model training loss","Model eğitim kaybı");visible:(modelPane.charts.training_loss||[]).length>0;kind:"line";points:modelPane.charts.training_loss||[];xLabel:t("Iteration","İterasyon");yLabel:t("Training objective","Eğitim kaybı");subtitle:t("Mean over folds · training data only · not a validation curve","Fold ortalaması · sadece eğitim verisi · doğrulama eğrisi değildir")}
                        Plot{objectName:"dnnValidationLossPlot";heading:t("DNN internal validation loss","DNN iç doğrulama kaybı");visible:(modelPane.charts.validation_loss||[]).length>0;kind:"line";points:modelPane.charts.validation_loss||[];xLabel:t("Epoch","Epoch");yLabel:t("Loss","Kayıp");subtitle:t("Internal split after outer preprocessing · not outer test","Dış ön işleme sonrası iç bölme · dış test değildir")}
                        Plot{objectName:"dnnLearningRatePlot";heading:t("DNN learning rate","DNN öğrenme oranı");visible:(modelPane.charts.learning_rate||[]).length>0;kind:"line";points:modelPane.charts.learning_rate||[];xLabel:"Epoch";yLabel:"LR"}
                        Plot{heading:t("Fit time per fold (ms)","Fold eğitim süresi (ms)");kind:"category";categoryUnit:"ms";points:modelPane.charts.fit_times||[]}
                        Plot{heading:t("Predict time per fold (ms)","Fold tahmin süresi (ms)");kind:"category";categoryUnit:"ms";points:modelPane.charts.predict_times||[]}
                        Plot{heading:t("Actual vs predicted","Gerçek vs tahmin");visible:modelPane.d.task==="regression";kind:"identity";points:modelPane.charts.actual||[];reference:modelPane.charts.identity||[];xLabel:t("Actual","Gerçek");yLabel:t("Predicted","Tahmin")}
                        Plot{heading:t("Residual vs predicted","Hata vs tahmin");visible:modelPane.d.task==="regression";kind:"scatter";points:modelPane.charts.residual||[];xLabel:t("Predicted","Tahmin");yLabel:t("Residual","Hata")}
                        Plot{heading:t("Residual distribution","Hata dağılımı");visible:modelPane.d.task==="regression";kind:"bar";points:modelPane.charts.hist||[];histEnd:modelPane.charts.hist_end||0;xLabel:t("Residual","Hata")}
                        Plot{heading:"Residual Q–Q";visible:modelPane.d.task==="regression";kind:"qq";points:modelPane.charts.qq||[];xLabel:t("Normal quantile","Normal kantil");yLabel:t("Residual","Hata")}
                        Plot{heading:t("Confusion matrix (normalized)","Karışıklık matrisi (normalize)");visible:modelPane.d.task==="classification";kind:"confusion";points:modelPane.charts.normalized||[];labels:modelPane.d.labels||[];subtitle:t("Rows actual / columns predicted","Satırlar gerçek / sütunlar tahmin")}
                        Plot{heading:t("ROC curve","ROC eğrisi");visible:modelPane.d.task==="classification"&&(modelPane.charts.per_class||[]).length===0;kind:"roc";points:modelPane.charts.roc||[];xLabel:"FPR";yLabel:"TPR"}
                        Plot{heading:t("Precision–Recall curve","Precision–Recall eğrisi");visible:modelPane.d.task==="classification"&&(modelPane.charts.per_class||[]).length===0;kind:"pr";points:modelPane.charts.pr||[];xLabel:"Recall";yLabel:"Precision"}
                        Repeater{model:modelPane.charts.per_class||[]
                            delegate:Plot{required property var modelData;heading:t("ROC · ","ROC · ")+String(modelData.label);kind:"roc";points:modelData.roc||[];xLabel:"FPR";yLabel:"TPR";subtitle:"OvR · AUC: "+(modelData.roc_auc===null?"N/A":Number(modelData.roc_auc).toFixed(4))}
                        }
                        Repeater{model:modelPane.charts.per_class||[]
                            delegate:Plot{required property var modelData;heading:t("Precision–Recall · ","Precision–Recall · ")+String(modelData.label);kind:"pr";points:modelData.pr||[];xLabel:"Recall";yLabel:"Precision";subtitle:"OvR · AP: "+(modelData.average_precision===null?"N/A":Number(modelData.average_precision).toFixed(4))}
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
                                    Txt{text:modelData.fit_scope+"  •  SHA-256 "+modelData.pipeline_fit_sha256.slice(0,16)+"…";color:muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
                                    Txt{text:Object.keys(modelData.metrics).filter(function(k){return modelData.metrics[k]!==null}).map(function(k){return k+": "+fmt(modelData.metrics[k])}).join("  ·  ");Layout.fillWidth:true;wrapMode:Text.Wrap}
                                }
                            }
                        }
                        Plot{heading:t("Evaluation fold sizes","Fold değerlendirme boyutları");kind:"category";points:(modelPane.d.folds||[]).map(function(f){return ["Fold "+f.fold,f.evaluation_count]})}
                        Txt{text:t("Fold mean ± descriptive SD","Fold ortalaması ± betimsel SS");font.bold:true}
                        Repeater{model:Object.keys(modelPane.d.fold_mean||[]);Txt{required property string modelData;Layout.fillWidth:true;wrapMode:Text.Wrap;text:modelData+": "+fmt(modelPane.d.fold_mean[modelData])+" ± "+fmt(modelPane.d.fold_sd[modelData])}}
                    }
                    ColumnLayout{visible:modelPane.tab===5;Layout.fillWidth:true
                        Txt{text:t("Smart Advisor","Akıllı Danışman");font.bold:true;font.pixelSize:18}
                        Repeater{model:modelPane.d.advisor||[t("Configure an experiment to receive guidance.","Öneriler için bir deney çalıştırın.")]
                            Card{required property string modelData;Layout.fillWidth:true;implicitHeight:hint.implicitHeight+24;border.color:accent
                                Txt{id:hint;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:12;wrapMode:Text.Wrap;text:modelData}
                            }
                        }
                    }
                    ColumnLayout{visible:modelPane.tab===6;Layout.fillWidth:true
                        Txt{text:t("Experiment history · current dataset / last 10","Deney geçmişi · mevcut veri / son 10");font.bold:true;font.pixelSize:17}
                        Repeater{model:backend.modelHistory
                            Card{required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:historyRow.implicitHeight+22
                                RowLayout{id:historyRow;anchors.fill:parent;anchors.margins:11
                                    ColumnLayout{Layout.fillWidth:true
                                        Txt{text:modelData.model+" · "+modelData.mode;font.bold:true}
                                        Txt{text:modelData.created_utc+" · "+modelData.target;color:muted;Layout.fillWidth:true;elide:Text.ElideRight}
                                    }
                                    Action{text:t("Open","Aç");enabled:!backend.modelBusy;onClicked:{backend.selectExperiment(index);modelPane.tab=2}}
                                }
                            }
                        }
                    }
                    ColumnLayout{visible:modelPane.tab===7;Layout.fillWidth:true
                        RowLayout{Layout.fillWidth:true
                            Action{text:t("Copy scientific report","Bilimsel raporu kopyala");enabled:!!modelPane.d.id&&!backend.modelBusy;onClicked:{backend.copyText(backend.modelReport());modelPane.notice=t("Copied","Kopyalandı")}}
                            Action{objectName:"exportExperiment";text:t("Export experiment ZIP","Deney ZIP aktar");enabled:!!modelPane.d.id&&!backend.modelBusy;onClicked:modelPane.notice=backend.exportModel(turkish)}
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
                Layout.fillHeight: true; Layout.preferredWidth: 250; visible: win.width >= 1150 && !win.sciencePage && !win.prepPage && !win.modelPage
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
                    Txt { text: "S001B-03-E01-HF02 · AURORA"; color: muted; font.pixelSize: 12 }
                }
            }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 30; color: panel; Txt { anchors.verticalCenter: parent.verticalCenter; x: 14; text: "●  X-Trust PREMIUM  /  S001B-03-E01-HF02  /  CPU "+(telemetry.cpu===undefined?"—":telemetry.cpu+"%")+"   RAM "+(telemetry.ram===undefined?"—":telemetry.ram+"%")+"   APP "+(telemetry.app===undefined?"—":telemetry.app+" MiB"); color: muted; font.pixelSize: 12 } }
    }
}

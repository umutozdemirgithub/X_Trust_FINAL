"""Scientific dashboard: full snapshot calculations, bounded chart payloads."""
from collections import Counter
from statistics import NormalDist, linear_regression
import math

from xtrust.science.statistics import describe, correlation, number


def dashboard(explorer, profile, a, b):
    rows, cols = explorer.records, profile["columns"]
    if not (0 <= a < len(cols) and 0 <= b < len(cols)):
        raise ValueError("Invalid column")
    stats = describe(rows, a)
    xs = sorted(x for r in rows if (x := number(r[a])) is not None)
    n = len(xs)
    charts = {}
    chart_meta = {}
    # Visual samples are deterministic; metrics and bin counts use all observations.
    def sample(seq, limit=500):
        return [seq[i * (len(seq)-1)//(limit-1)] for i in range(limit)] if len(seq)>limit else seq

    if n:
        lo, hi = xs[0], xs[-1]
        k = min(24, max(1, math.ceil(math.sqrt(n)))) if hi != lo else 1
        counts = [0]*k
        for x in xs:
            i = min(k-1, int((x-lo)/(hi-lo)*k)) if hi != lo else 0
            counts[i] += 1
        charts["hist"] = [[lo+(hi-lo)*i/k, c] for i,c in enumerate(counts)]
        chart_meta["hist_end"] = hi
        chart_meta["hist_constant"] = lo == hi
        bandwidth = 1.06 * (stats.get("std") or 0) * n ** (-0.2)
        charts["kde"] = []
        if bandwidth > 0 and math.isfinite(bandwidth):
            for i in range(48):
                x = lo + (hi-lo)*i/47
                density = sum(math.exp(-0.5*((x-v)/bandwidth)*((x-v)/bandwidth)) for v in xs) / (n*bandwidth*math.sqrt(2*math.pi))
                if math.isfinite(density):
                    charts["kde"].append([x,density])
        charts["ecdf"] = sample([[x,(i+1)/n] for i,x in enumerate(xs)])
        norm = NormalDist()
        indices = sample(list(range(n)))
        charts["qq"] = [[norm.inv_cdf((i+.5)/n), xs[i]] for i in indices]
        q1, q3 = stats["q1"], stats["q3"]
        low, high = q1-1.5*stats["iqr"], q3+1.5*stats["iqr"]
        chart_meta["iqr_limits"] = [low, high]
        if q3 > q1:
            slope = (q3-q1)/(norm.inv_cdf(.75)-norm.inv_cdf(.25))
            intercept = q1-slope*norm.inv_cdf(.25)
            x0,x1 = charts["qq"][0][0], charts["qq"][-1][0]
            chart_meta["qq_reference"] = [[x0,intercept+slope*x0],[x1,intercept+slope*x1]]
        charts["outliers"] = [[i+1,x, int(x<low or x>high)] for i,x in sample(list(enumerate(xs)))]
        charts["box"] = [[0,stats[k]] for k in ("minimum","q1","median","q3","maximum")]
    else:
        for key in ("hist","kde","ecdf","qq","outliers","box"):
            charts[key] = []
    counts = Counter(r[a] for r in rows if r[a].strip())
    charts["categories"] = [[v[:100],c] for v,c in counts.most_common(12)]
    pairs = [[x,y] for r in rows if (x:=number(r[a])) is not None and (y:=number(r[b])) is not None]
    charts["scatter"] = sample(pairs)
    corr = correlation(rows,a,b)
    if len(pairs) >= 2:
        px,py=zip(*pairs)
        try:
            fit=linear_regression(px,py)
            x0,x1=min(px),max(px)
            line=[[x0,fit.intercept+fit.slope*x0],[x1,fit.intercept+fit.slope*x1]]
            if all(math.isfinite(v) for point in line for v in point):
                chart_meta["ols_reference"]=line
        except (ValueError, ArithmeticError):
            pass
    numeric = [i for i,t in enumerate(profile["types"]) if t=="numeric"]
    # Cap matrix dimensions explicitly; selected numeric columns take priority.
    indices = list(dict.fromkeys([i for i in (a,b) if i in numeric]+numeric))[:6]
    matrix = [[None]*len(indices) for _ in indices]
    for i,c in enumerate(indices):
        for j in range(i+1):
            v=correlation(rows,c,indices[j])["pearson"]
            matrix[i][j]=matrix[j][i]=v
    quality = [[c,profile["missing"][i],profile["nonfinite"][i]] for i,c in enumerate(cols)]
    advice=[]
    if sum(profile["missing"]):
        advice.append(["Missing cells", "Eksik hücreler", "Investigate missingness; fit imputation on training data only.", "Eksiklik mekanizmasını inceleyin; değer atamayı yalnızca eğitim verisine uydurun."])
    if profile["duplicates"]:
        advice.append(["Duplicate rows","Tekrar eden satırlar","Check provenance and grouped train/test split before removing duplicates.","Tekrarları silmeden önce veri kökenini ve gruplu eğitim/test ayrımını kontrol edin."])
    if stats.get("iqr_outliers"):
        advice.append(["IQR flags","IQR işaretleri","Validate flagged values using domain knowledge; do not delete automatically.","İşaretli değerleri alan bilgisiyle doğrulayın; otomatik silmeyin."])
    if stats["invalid"]:
        advice.append(["Non-numeric values","Sayısal olmayan değerler","Numeric calculations exclude text and non-finite values; verify column semantics.","Sayısal hesaplar metin ve sonlu olmayan değerleri dışlar; sütun anlamını doğrulayın."])
    if not stats.get("std"):
        advice.append(["Low variability","Düşük değişkenlik","Constant or insufficient numeric observations can make correlation undefined.","Sabit veya yetersiz sayısal gözlem korelasyonu tanımsız kılabilir."])
    if not advice:
        advice.append(["No rule triggered","Tetiklenen kural yok","No current warning; this does not establish data validity.","Mevcut uyarı yok; bu durum veri geçerliliğini kanıtlamaz."])
    return dict(column=cols[a], comparison=cols[b], statistics=stats, correlation=corr,
                charts=charts, chartMeta=chart_meta, matrix=matrix, matrixLabels=[cols[i] for i in indices],
                numericColumns=len(numeric), quality=quality, advice=advice,
                rows=len(rows), duplicates=profile["duplicates"], missing=sum(profile["missing"]),
                sha256=profile["sha256"], scope=profile.get("scope", "exploratory_full_data"),
                split_id=profile.get("split_id"), validation_id=profile.get("validation_id"))


def report_text(d, turkish=False):
    def t(en,tr): return tr if turkish else en
    lines=[t("X-Trust | Scientific report","X-Trust | Bilimsel rapor"),
           ({"train_only":t("Scope: training partition only", "Kapsam: yalnızca eğitim bölümü"),
             "train_only_preview":t("Scope: training-only preview · validation not approved", "Kapsam: yalnız eğitim önizlemesi · doğrulama onaylanmadı"),
             "exploratory_full_data":t("Scope: exploratory full dataset · not independent evaluation", "Kapsam: keşifsel tüm veri · bağımsız değerlendirme değildir")}.get(d.get("scope"),t("Scope: unspecified", "Kapsam: belirtilmedi"))),
           "SHA-256: "+d["sha256"], t("Selected variables: ","Seçilen değişkenler: ")+d["column"]+" / "+d["comparison"],
           t("Rows / Missing cells / Duplicate rows: ","Satır / Eksik hücre / Tekrar satır: ")+f"{d['rows']} / {d['missing']} / {d['duplicates']}",
           "",t("Descriptive statistics","Betimsel istatistikler")]
    if d.get("provenance"):
        run = d["provenance"]
        lines[3:3] = ["Run ID: "+run["run_id"], "UTC: "+run["created_utc"], "Configuration SHA-256: "+run["configuration_sha256"]]
        if run.get("artifact_sha256"):
            lines[3:3] = ["Artifact SHA-256: "+run["artifact_sha256"], "Upstream run ID: "+str(run.get("upstream_run_id") or "—")]
    labels = dict(total="Toplam", missing="Eksik", finite="Sonlu", distinct="Benzersiz", invalid="Geçersiz", mean="Ortalama", median="Medyan", minimum="Minimum", maximum="Maksimum", q1="Q1", q3="Q3", iqr="IQR", variance="Varyans", std="Standart sapma", iqr_outliers="IQR işaretleri", z_outliers="Z işaretleri", modes="Modlar", skewness="Çarpıklık", excess_kurtosis="Fazlalık basıklığı")
    for k,v in d["statistics"].items():
        lines.append(f"{labels.get(k,k) if turkish else k}: {v if v is not None else '—'}")
    lines += ["",t("Pairwise complete finite observations","İkili tam sonlu gözlemler")]
    lines += [f"{k}: {v if v is not None else '—'}" for k,v in d["correlation"].items()]
    lines += ["",t("Smart Advisor (rules, not causal claims)","Akıllı Danışman (kurallar, nedensel iddia değil)")]
    for a in d["advice"]: lines.append(a[1 if turkish else 0]+": "+a[3 if turkish else 2])
    lines += ["",t("Sample SD/variance (n−1); linear quartiles; IQR 1.5×; z-score > 3. Charts may be sampled; metrics use all observations in the declared scope.","Örneklem std/varyans (n−1); doğrusal çeyrekler; IQR 1.5×; z-skoru > 3. Grafikler örneklenebilir; metrikler belirtilen kapsamdaki tüm gözlemleri kullanır.")]
    return "\n".join(lines)

"""Bounded model registry and declarative parameter specification; no executable user input."""
import math

def numeric(key,label,default,lo,hi,integer=False):
    return dict(key=key,label=label,default=default,minimum=lo,maximum=hi,kind="integer" if integer else "number")

def choice(key,label,default,values):
    return dict(key=key,label=label,default=default,kind="choice",choices=list(values))

C=numeric("C","C",1.0,0.000001,1000)
ALPHA=numeric("alpha","Alpha",1.0,0.000001,1000)
DEPTH=numeric("max_depth","Max depth / Derinlik",5,1,30,True)
LEAF=numeric("min_samples_leaf","Min leaf / Yaprak",1,1,100,True)
EST=numeric("n_estimators","Estimators / Ağaç sayısı",50,1,200,True)
RATE=numeric("learning_rate","Learning rate / Öğrenme hızı",0.1,0.001,1)
KERNEL=choice("kernel","Kernel","rbf",["rbf","linear","poly","sigmoid"])
GAMMA=choice("gamma","Gamma","scale",["scale","auto"])
GAMMA_VALUE=numeric("gamma_value","Gamma (custom / özel)",0.1,0.000001,1000)
GAMMA_MODE=choice("gamma_mode","Gamma mode / Gamma modu","scale",["scale","auto","custom"])
DEGREE=numeric("degree","Degree / Derece",3,1,5,True)
CLASS_WEIGHT=choice("class_weight","Class weight / Sınıf ağırlığı","none",["none","balanced"])

REG = {
 "linear":("Linear Regression",[]),
 "ridge":("Ridge",[ALPHA]),
 "lasso":("Lasso",[ALPHA]),
 "elasticnet":("ElasticNet",[ALPHA,numeric("l1_ratio","L1 ratio",.5,.01,1)]),
 "svr":("Support Vector Regression",[C,KERNEL,GAMMA_MODE,GAMMA_VALUE,DEGREE,numeric("epsilon","Epsilon",.1,0,100)]),
 "rf":("Random Forest",[EST,DEPTH,LEAF]),
 "huber":("Huber Regression",[numeric("epsilon","Epsilon",1.35,1.01,5),numeric("alpha","Alpha",.0001,0,100)]),
 "quantile":("Quantile Regression",[numeric("quantile","Quantile / Kantil",.5,.01,.99),numeric("alpha","Alpha",.01,0,100)]),
 "tree_reg":("Decision Tree",[DEPTH,LEAF]),
 "extra":("Extra Trees",[EST,DEPTH,LEAF]),
 "gboost":("Gradient Boosting",[EST,RATE,DEPTH,LEAF]),
 "hist":("Histogram Gradient Boosting",[numeric("max_iter","Iterations / İterasyon",100,1,200,True),RATE,DEPTH,numeric("min_samples_leaf","Min leaf / Yaprak",10,1,100,True)]),
 "ada":("AdaBoost",[EST,RATE,DEPTH]),
}
CLS = {
 "logistic":("Logistic Regression",[C,CLASS_WEIGHT]),
 "knn":("KNN",[numeric("n_neighbors","k",5,1,50,True),choice("weights","Weights / Ağırlık","uniform",["uniform","distance"])]),
 "tree":("Decision Tree",[DEPTH,LEAF,CLASS_WEIGHT]),
 "svm":("Support Vector Machine",[C,KERNEL,GAMMA_MODE,GAMMA_VALUE,DEGREE,CLASS_WEIGHT]),
 "rf":("Random Forest",[EST,DEPTH,LEAF,CLASS_WEIGHT]),
 "extra":("Extra Trees",[EST,DEPTH,LEAF,CLASS_WEIGHT]),
 "gboost":("Gradient Boosting",[EST,RATE,DEPTH,LEAF]),
 "hist":("Histogram Gradient Boosting",[numeric("max_iter","Iterations / İterasyon",100,1,200,True),RATE,DEPTH,numeric("min_samples_leaf","Min leaf / Yaprak",10,1,100,True),CLASS_WEIGHT]),
 "ada":("AdaBoost",[EST,RATE,DEPTH]),
 "gnb":("Gaussian Naive Bayes",[numeric("var_smoothing","Variance smoothing",1e-9,1e-12,.1)]),
}

# CPU-only boosting families. Parameters are intentionally bounded for laptops.
BOOSTING = ("xgb", "lgbm", "cat")
BOOST_DEPTH = numeric("max_depth","Max depth / Derinlik",4,1,8,True)
SUBSAMPLE = numeric("subsample","Row sample / Satır örnekleme",.9,.5,1)
COLSAMPLE = numeric("colsample_bytree","Feature sample / Özellik örnekleme",.9,.5,1)
L2 = numeric("reg_lambda","L2 regularization",1,0,100)
XGB_FIELDS = [EST,RATE,BOOST_DEPTH,SUBSAMPLE,COLSAMPLE,L2,
              numeric("min_child_weight","Min child weight",1,0,100),
              numeric("reg_alpha","L1 regularization",0,0,100)]
LGB_FIELDS = [EST,RATE,BOOST_DEPTH,SUBSAMPLE,COLSAMPLE,L2,
              numeric("num_leaves","Leaves / Yapraklar",15,2,255,True),
              numeric("min_child_samples","Min child samples",5,1,100,True)]
CAT_FIELDS = [EST,RATE,numeric("depth","Depth / Derinlik",4,1,8,True),
              numeric("l2_leaf_reg","L2 leaf regularization",3,0,100),
              numeric("random_strength","Random strength",1,0,10),
              numeric("bagging_temperature","Bagging temperature",1,0,10)]
for registry in (REG,CLS):
    registry.update(xgb=("XGBoost",XGB_FIELDS),lgbm=("LightGBM",LGB_FIELDS),cat=("CatBoost",CAT_FIELDS))


NEURAL_FIELDS = [numeric("width","Hidden width / Katman genişliği",32,4,128,True),
                 numeric("layers","Hidden layers / Katman sayısı",2,1,4,True),
                 choice("activation","Activation","relu",["relu","tanh","logistic"]),
                 numeric("alpha","L2 regularization",.0001,0,10),
                 numeric("max_iter","Epoch limit",500,10,1000,True),
                 numeric("learning_rate_init","Learning rate",.01,.0001,.1)]
REG["mlp"]=("MLP Regressor",NEURAL_FIELDS)
CLS["mlp"]=("MLP Classifier",NEURAL_FIELDS)


DNN_FIELDS = [numeric("width","Hidden width",32,4,256,True),numeric("layers","Hidden layers",3,1,8,True),
 *[numeric(f"width_{i}",f"Layer {i} width (0=default)",0,0,256,True) for i in range(1,9)],
 choice("activation","Activation","relu",["relu","gelu","tanh","silu","leaky_relu"]),
 choice("optimizer","Optimizer","AdamW",["Adam","AdamW","SGD","RMSprop"]),
 choice("device","Device","cpu",["cpu","cuda"]),numeric("epochs","Epochs",80,1,500,True),
 numeric("batch_size","Batch size",32,2,512,True),numeric("learning_rate","Learning rate",.01,.00001,.1),
 numeric("validation_fraction","Internal validation fraction",0,0,.4),numeric("patience","Early stopping patience (0=off)",0,0,100,True), choice("scheduler","LR scheduler","off",["off","plateau"]),numeric("lr_patience","LR patience",3,1,50,True),choice("batch_norm","Batch normalization","off",["off","on"]),numeric("dropout","Dropout",0,0,.8),numeric("l1","L1",0,0,1),numeric("l2","L2",.0001,0,1)]
REG["dnn"]=("PyTorch DNN Regressor",DNN_FIELDS)
CLS["dnn"]=("PyTorch DNN Classifier",DNN_FIELDS)

def models(task):
    registry=REG if task=="regression" else CLS if task=="classification" else {}
    return [dict(key=k,label=label,parameters=fields) for k,(label,fields) in registry.items()]

def configuration(task,name,values):
    registry=REG if task=="regression" else CLS if task=="classification" else {}
    if name not in registry:raise ValueError("Unsupported task/model")
    fields=registry[name][1]
    if not isinstance(values,dict):
        # Backward compatible S001B-03-A scalar API.
        if type(values) not in (int,float) or not math.isfinite(values) or not 0<values<=1000:
            raise ValueError("Invalid experiment parameter")
        if name not in ("linear","ridge","lasso","elasticnet","logistic","knn","tree"):
            raise ValueError("Advanced model requires a parameter map")
        values={fields[0]["key"]:values} if fields else {}
    if set(values)-{f["key"] for f in fields}:raise ValueError("Unknown model parameter")
    result={}
    for f in fields:
        v=values.get(f["key"],f["default"])
        if f["kind"]=="choice":
            if v not in f["choices"]:raise ValueError("Invalid "+f["key"])
        else:
            if type(v) not in (float,int) or not math.isfinite(v) or not f["minimum"]<=v<=f["maximum"]:
                raise ValueError("Parameter out of range: "+f["key"])
            if f["kind"]=="integer":
                if int(v)!=v:raise ValueError("Integer required: "+f["key"])
                v=int(v)
            else:v=float(v)
        result[f["key"]]=v
    if name=="lgbm" and result["num_leaves"]>2**result["max_depth"]:
        raise ValueError("LightGBM num_leaves must not exceed 2^max_depth")
    return result

def build(task,name,params,seed,n,features,nclasses=2):
    from sklearn.linear_model import LinearRegression,Ridge,Lasso,ElasticNet,LogisticRegression,HuberRegressor,QuantileRegressor
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.tree import DecisionTreeClassifier,DecisionTreeRegressor
    from sklearn.svm import SVC,SVR
    from sklearn.ensemble import (RandomForestClassifier,RandomForestRegressor,ExtraTreesClassifier,ExtraTreesRegressor,
        GradientBoostingClassifier,GradientBoostingRegressor,HistGradientBoostingClassifier,HistGradientBoostingRegressor,
        AdaBoostClassifier,AdaBoostRegressor)
    from sklearn.naive_bayes import GaussianNB
    p=dict(params);reg=task=="regression"
    if "class_weight" in p and p["class_weight"]=="none":p["class_weight"]=None
    if name=="dnn":
        from xtrust.science.torch_dnn import TorchDNN
        return TorchDNN(task,seed,**p)
    if name=="mlp":
        from sklearn.neural_network import MLPRegressor, MLPClassifier
        width=p.pop("width"); layers=p.pop("layers")
        if n*p["max_iter"]*(features*width+(layers-1)*width*width+width)>500_000_000:
            raise ValueError("MLP work budget exceeded")
        return (MLPRegressor if reg else MLPClassifier)(**p,hidden_layer_sizes=(width,)*layers,
            random_state=seed,early_stopping=False,solver="adam")
    if name=="linear":return LinearRegression()
    if name=="ridge":return Ridge(**p)
    if name=="lasso":return Lasso(**p,max_iter=5000,random_state=seed)
    if name=="elasticnet":return ElasticNet(**p,max_iter=5000,random_state=seed)
    if name=="logistic":return LogisticRegression(**p,max_iter=2000,random_state=seed)
    if name=="knn":
        if p["n_neighbors"]>n:raise ValueError("KNN k exceeds fold training rows")
        return KNeighborsClassifier(**p,n_jobs=1)
    if name in ("svr","svm"):
        if n>8000 or n*n>40_000_000:raise ValueError("Kernel SVM budget exceeded: max 6,324 fold training rows")
        gamma=p.pop("gamma_mode");custom=p.pop("gamma_value");p["gamma"]=custom if gamma=="custom" else gamma
        return (SVR(**p,max_iter=100000,cache_size=128) if reg else SVC(**p,probability=False,max_iter=100000,cache_size=128,random_state=seed))
    if name=="huber":return HuberRegressor(**p,max_iter=2000)
    if name=="quantile":
        if n>5000 or features>200:raise ValueError("Quantile budget: 5000 fold rows / 200 predictors")
        return QuantileRegressor(**p,solver="highs")
    if name in ("tree","tree_reg"):return (DecisionTreeRegressor if reg else DecisionTreeClassifier)(**p,random_state=seed)
    if name in ("rf","extra","gboost","hist","ada"):
        work=n*features*p.get("n_estimators",p.get("max_iter",1))
        if work>100_000_000:raise ValueError("Ensemble work budget exceeded; reduce trees/iterations or predictors")
        if name=="rf":return (RandomForestRegressor if reg else RandomForestClassifier)(**p,n_jobs=1,random_state=seed)
        if name=="extra":return (ExtraTreesRegressor if reg else ExtraTreesClassifier)(**p,n_jobs=1,random_state=seed)
        if name=="gboost":return (GradientBoostingRegressor if reg else GradientBoostingClassifier)(**p,random_state=seed)
        if name=="hist":return (HistGradientBoostingRegressor if reg else HistGradientBoostingClassifier)(**p,early_stopping=False,random_state=seed)
        depth=p.pop("max_depth")
        estimator=(DecisionTreeRegressor if reg else DecisionTreeClassifier)(max_depth=depth,random_state=seed)
        return (AdaBoostRegressor if reg else AdaBoostClassifier)(**p,estimator=estimator,random_state=seed)
    if name in BOOSTING:
        depth=p.get("max_depth",p.get("depth",4))
        work=n*features*p["n_estimators"]
        if work>100_000_000 or n*p["n_estimators"]*2**depth>160_000_000:
            raise ValueError("Boosting work budget exceeded; reduce depth, trees or predictors")
        if name=="xgb":
            from xgboost import XGBClassifier, XGBRegressor
            return (XGBRegressor if reg else XGBClassifier)(
                **p,objective="reg:squarederror" if reg else ("multi:softprob" if nclasses>2 else "binary:logistic"),
                eval_metric="rmse" if reg else ("mlogloss" if nclasses>2 else "logloss"),random_state=seed,
                n_jobs=1,tree_method="hist",device="cpu",verbosity=0)
        if name=="lgbm":
            from lightgbm import LGBMClassifier,LGBMRegressor
            return (LGBMRegressor if reg else LGBMClassifier)(
                **p,objective="regression" if reg else ("multiclass" if nclasses>2 else "binary"),random_state=seed,
                n_jobs=1,verbosity=-1,device_type="cpu",deterministic=True,
                force_col_wise=True,subsample_freq=1)
        from catboost import CatBoostRegressor,CatBoostClassifier
        p["iterations"]=p.pop("n_estimators")
        return (CatBoostRegressor if reg else CatBoostClassifier)(
            **p,loss_function="RMSE" if reg else ("MultiClass" if nclasses>2 else "Logloss"),random_seed=seed,
            thread_count=1,task_type="CPU",verbose=False,allow_writing_files=False,
            bootstrap_type="Bayesian",use_best_model=False)
    if name=="gnb":return GaussianNB(**p)
    raise ValueError("Unsupported model")


def serial_params(model):
    """Represent nested estimator config without executable objects."""
    def clean(v):
        if hasattr(v,"get_params"):return {"estimator":type(v).__name__,"parameters":{k:clean(x) for k,x in v.get_params(deep=False).items()}}
        if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
        if isinstance(v,(list,tuple)):return [clean(x) for x in v]
        if isinstance(v,float) and not math.isfinite(v):
            return "NaN" if math.isnan(v) else ("Infinity" if v>0 else "-Infinity")
        return v
    return {k:clean(v) for k,v in model.get_params(deep=False).items()}

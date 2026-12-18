"""Optional PyTorch estimator; outer evaluation data never enters fit."""
import numpy as np

class TorchDNN:
    def __init__(self, task, seed, **params):
        self.task, self.seed, self.params = task, seed, params

    def get_params(self, deep=False):
        return dict(task=self.task, seed=self.seed, **self.params)

    def fit(self, x, y, *, chronological=False, split=None):
        try:
            import torch
            from torch import nn
        except ImportError as exc:
            raise ValueError('PyTorch unavailable; install the optional DNN runtime.') from exc
        p=self.params
        device=p['device']
        if device=='cuda' and not torch.cuda.is_available():
            raise ValueError('CUDA requested but unavailable')
        self.device_=device
        x=np.asarray(x,dtype=np.float32)
        y=np.asarray(y)
        from sklearn.model_selection import train_test_split
        train=np.arange(len(x)); valid=np.array([],dtype=int)
        if split is not None:
            train,valid=map(lambda v: np.asarray(v,dtype=int),split)
            if sorted(np.concatenate([train,valid]).tolist())!=list(range(len(x))) or not len(train):
                raise ValueError('Invalid explicit internal split')
        elif p.get('validation_fraction',0)>0:
            if chronological:
                cut=len(x)-int(np.ceil(len(x)*p["validation_fraction"]))
                train,valid=train[:cut],train[cut:]
                if cut<2: raise ValueError("Insufficient chronological training rows")
                if self.task=="classification" and set(y[train])!=set(y):
                    raise ValueError("Chronological internal training lacks a class")
            else:
                train,valid=train_test_split(train,test_size=p['validation_fraction'],random_state=self.seed,
                    stratify=y if self.task=='classification' else None)
        self.internal_train_indices_=train.copy(); self.internal_validation_indices_=valid.copy()
        self.mean_=x[train].mean(axis=0); self.scale_=x[train].std(axis=0); self.scale_[self.scale_==0]=1
        X=torch.tensor((x-self.mean_)/self.scale_,device=device)
        if self.task=='classification':
            self.classes_, encoded=np.unique(y,return_inverse=True)
            Y=torch.tensor(encoded,dtype=torch.long,device=device); outputs=len(self.classes_)
            loss_fn=nn.CrossEntropyLoss()
        else:
            y=np.asarray(y,dtype=np.float32); self.ymean_=float(y[train].mean()); self.yscale_=float(y[train].std()) or 1.
            Y=torch.tensor((y-self.ymean_)/self.yscale_,device=device).reshape(-1,1); outputs=1
            loss_fn=nn.MSELoss()
        widths=[p.get(f'width_{i}',0) or p['width'] for i in range(1,p['layers']+1)]; self.hidden_widths_=widths; dims=[x.shape[1],*widths,outputs]
        if len(x)*p['epochs']*sum(a*b for a,b in zip(dims,dims[1:]))>500_000_000:
            raise ValueError('DNN work budget exceeded')
        activation={'relu':nn.ReLU,'gelu':nn.GELU,'tanh':nn.Tanh,'silu':nn.SiLU,'leaky_relu':nn.LeakyReLU}[p['activation']]
        devices=[torch.cuda.current_device()] if device=='cuda' else []
        with torch.random.fork_rng(devices=devices):
            torch.manual_seed(self.seed)
            modules=[]
            for a,b in zip(dims[:-2],dims[1:-1]):
                modules.append(nn.Linear(a,b))
                if p.get('batch_norm')=='on': modules.append(nn.BatchNorm1d(b))
                modules.extend([activation(),nn.Dropout(p['dropout'])])
            modules.append(nn.Linear(dims[-2],outputs))
            self.network_=nn.Sequential(*modules).to(device)
            opt=getattr(torch.optim,p['optimizer'])(self.network_.parameters(),lr=p['learning_rate'],weight_decay=p['l2'])
            self.loss_curve_=[]; self.validation_loss_curve_=[]; self.learning_rate_curve_=[]
            best=float('inf'); best_state=None; stale=0
            scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=p.get('lr_patience',3),factor=.5) if p.get('scheduler')=='plateau' else None
            if (scheduler or p.get('patience',0)) and not len(valid): raise ValueError('Validation required for training control')
            train=torch.tensor(train,device=device); valid=torch.tensor(valid,device=device)
            for epoch in range(p['epochs']):
                self.network_.train()
                for idx in train[torch.randperm(len(train),device=device)].split(p['batch_size']):
                    if len(idx)==1 and p.get('batch_norm')=='on':
                        for m in self.network_.modules():
                            if isinstance(m,nn.BatchNorm1d): m.eval()
                    else: self.network_.train()
                    opt.zero_grad(); loss=loss_fn(self.network_(X[idx]),Y[idx])
                    if p['l1']: loss=loss+p['l1']*sum(w.abs().sum() for w in self.network_.parameters())
                    if not torch.isfinite(loss): raise ValueError('Nonfinite DNN loss')
                    loss.backward(); opt.step()
                self.network_.eval()
                with torch.no_grad():
                    self.loss_curve_.append(float(loss_fn(self.network_(X[train]),Y[train]).item()))
                    if len(valid): self.validation_loss_curve_.append(float(loss_fn(self.network_(X[valid]),Y[valid]).item()))
                self.learning_rate_curve_.append(opt.param_groups[0]['lr'])
                if len(valid):
                    score=self.validation_loss_curve_[-1]
                    if not np.isfinite(score): raise ValueError('Nonfinite validation loss')
                    if score<best:
                        best=score; stale=0; self.best_epoch_=epoch+1
                        best_state={k:v.detach().clone() for k,v in self.network_.state_dict().items()}
                    else: stale+=1
                    if scheduler: scheduler.step(score)
                    if p.get('patience',0) and stale>=p['patience']: break
            if best_state is not None: self.network_.load_state_dict(best_state)
        return self

    def _output(self,x):
        import torch
        X=torch.tensor((np.asarray(x,dtype=np.float32)-self.mean_)/self.scale_,device=self.device_)
        self.network_.eval()
        with torch.no_grad(): return self.network_(X)

    def predict_proba(self,x):
        if self.task!='classification': raise ValueError('Classification only')
        return self._output(x).softmax(dim=1).cpu().numpy()

    def predict(self,x):
        if self.task=='classification': return self.classes_[self.predict_proba(x).argmax(axis=1)]
        return self._output(x).cpu().numpy().ravel()*self.yscale_+self.ymean_

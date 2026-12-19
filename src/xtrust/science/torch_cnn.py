"""E02 core: explicit ordered windows, never implicit tabular convolution."""
import numpy as np
from .torch_dnn import TorchDNN


def ordered_windows(x, y, *, length, horizon=1, segments=None, window_stride=1):
    """Return (windows, targets, raw row memberships); horizon >= 1."""
    x, y = np.asarray(x), np.asarray(y)
    if (x.ndim != 2 or y.ndim != 1 or len(x) != len(y) or x.shape[1]==0 or not np.isfinite(x).all()
            or type(length) is not int or type(horizon) is not int or type(window_stride) is not int
            or not 2<=length<=256 or not 1<=horizon<=256 or not 1<=window_stride<=256):
        raise ValueError('Invalid ordered sequence configuration')
    segments = np.zeros(len(x), dtype=int) if segments is None else np.asarray(segments)
    if segments.shape != (len(x),):
        raise ValueError('Invalid segments')
    if len(x)>50000 or any(v is None or not str(v).strip() for v in segments):
        raise ValueError("Invalid segment values or row budget")
    windows, targets, memberships = [], [], []
    # Independent stride origin in each contiguous block. Reappearing groups do
    # not connect across other groups; the full horizon is also included.
    block_start=0
    for start in range(len(x)-length-horizon+1):
        if start and segments[start]!=segments[start-1]:block_start=start
        if (start-block_start)%window_stride:continue
        end = start+length+horizon-1
        if not np.all(segments[start:end+1] == segments[start]):
            continue
        if (len(windows)+1)*(length*x.shape[1]+length+horizon)>5_000_000:raise ValueError("Window tensor budget exceeded")
        windows.append(x[start:start+length]); targets.append(y[end]); memberships.append(np.arange(start,end+1))
    if not windows: raise ValueError('No valid windows')
    return np.asarray(windows), np.asarray(targets), np.asarray(memberships)


def purged_split(memberships, boundary, embargo=0):
    """Raw-row boundary: no overlap across partitions, including target rows."""
    m = np.asarray(memberships)
    if m.ndim != 2 or not len(m) or type(embargo) is not int or not 0<=embargo<=1000 or type(boundary) is not int or boundary<1: raise ValueError('Invalid memberships or embargo')
    train = np.flatnonzero(m.max(axis=1) < boundary)
    valid = np.flatnonzero(m.min(axis=1) >= boundary+embargo)
    if not len(train) or not len(valid): raise ValueError('Insufficient disjoint windows')
    return train, valid


def build_network(channels, length, outputs, params):
    from torch import nn
    layers = params.get('conv_layers', [{'filters':params.get('filters',16),'kernel_size':params.get('kernel_size',3)}])
    if not isinstance(layers,(list,tuple)) or not 1<=len(layers)<=6:
        raise ValueError('Expected 1–6 convolution layers')
    modules=[]; work=0
    activations={'relu':nn.ReLU,'gelu':nn.GELU,'tanh':nn.Tanh,'silu':nn.SiLU,'leaky_relu':nn.LeakyReLU}
    for layer in layers:
        f,k,stride,pad,dilation=(layer.get(key,default) for key,default in [('filters',16),('kernel_size',3),('stride',1),('padding',0),('dilation',1)])
        if any(type(v) is not int for v in (f,k,stride,pad,dilation)) or not (1<=f<=128 and 1<=k<=64 and 1<=stride<=8 and 0<=pad<=32 and 1<=dilation<=8):
            raise ValueError('Invalid convolution dimensions')
        length=(length+2*pad-dilation*(k-1)-1)//stride+1
        if length<1: raise ValueError('Convolution collapses sequence')
        work+=length*channels*f*k
        modules.append(nn.Conv1d(channels,f,k,stride,pad,dilation)); channels=f
        if layer.get('batch_norm',False): modules.append(nn.BatchNorm1d(f))
        act=layer.get('activation','relu'); drop=layer.get('dropout',0.)
        if act not in activations or not 0<=drop<1: raise ValueError('Invalid activation/dropout')
        modules.extend([activations[act](),nn.Dropout(drop)])
        pool=layer.get('pool','none'); size=layer.get('pool_size',2)
        if pool not in ('none','max','average'): raise ValueError('Invalid pooling')
        if pool!='none':
            if type(size) is not int or not 2<=size<=length: raise ValueError('Invalid pooling size')
            modules.append((nn.MaxPool1d if pool=='max' else nn.AvgPool1d)(size)); length//=size
    modules.extend([nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(channels,outputs)])
    return nn.Sequential(*modules),work


class TorchCNN(TorchDNN):
    """CPU prototype with explicit [sample,time,channel] input and purged validation."""
    def fit(self, x, y, *, memberships, boundary, embargo=0):
        import torch
        from torch import nn
        x=np.asarray(x,dtype=np.float32); y=np.asarray(y)
        if x.ndim!=3 or len(x)!=len(y) or len(x)!=len(memberships) or not np.isfinite(x).all():
            raise ValueError('Expected finite ordered 3D windows')
        train, valid=purged_split(memberships,boundary,embargo)
        self.internal_train_indices_,self.internal_validation_indices_=train,valid
        self.mean_=x[train].mean(axis=(0,1)); self.scale_=x[train].std(axis=(0,1)); self.scale_[self.scale_==0]=1
        self.device_='cpu'; self.input_shape_=x.shape[1:]
        X=torch.tensor((x-self.mean_)/self.scale_).transpose(1,2)
        if self.task=='classification':
            self.classes_, enc=np.unique(y[train],return_inverse=True)
            if len(self.classes_)<2 or not np.isin(y[valid],self.classes_).all(): raise ValueError('Invalid class coverage')
            Y=torch.tensor(np.searchsorted(self.classes_,y),dtype=torch.long); outputs=len(self.classes_); loss_fn=nn.CrossEntropyLoss()
        elif self.task=='regression':
            y=y.astype(np.float32)
            if not np.isfinite(y).all(): raise ValueError('Nonfinite target')
            self.ymean_=float(y[train].mean()); self.yscale_=float(y[train].std()) or 1.
            Y=torch.tensor((y-self.ymean_)/self.yscale_).reshape(-1,1); outputs=1; loss_fn=nn.MSELoss()
        else: raise ValueError('Unsupported task')
        p=self.params; filters=p.get('filters',16); kernel=p.get('kernel_size',3); epochs=p.get('epochs',10)
        if not 1<=filters<=128 or not 1<=kernel<=x.shape[1] or not 1<=epochs<=100: raise ValueError('Invalid CNN parameters')
        if len(x)*x.shape[1]*x.shape[2]*filters*kernel*epochs>500_000_000: raise ValueError('CNN work budget exceeded')
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(self.seed)
            self.network_,work=build_network(x.shape[2],x.shape[1],outputs,p)
            if work*len(x)*epochs>500_000_000: raise ValueError('CNN work budget exceeded')
            optimizer=p.get('optimizer','Adam')
            if optimizer not in ('Adam','AdamW','SGD','RMSprop'): raise ValueError('Invalid optimizer')
            opt=getattr(torch.optim,optimizer)(self.network_.parameters(),lr=p.get('learning_rate',.001),weight_decay=p.get('l2',0.))
            scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=p.get('lr_patience',3)) if p.get('scheduler')=='plateau' else None
            best=float('inf'); best_state=None; stale=0
            self.loss_curve_=[]; self.validation_loss_curve_=[]; self.learning_rate_curve_=[]
            for _ in range(epochs):
                self.network_.train()
                for idx in torch.tensor(train)[torch.randperm(len(train))].split(32):
                    self.network_.train()
                    if len(idx)==1:
                        for module in self.network_.modules():
                            if isinstance(module,nn.BatchNorm1d): module.eval()
                    opt.zero_grad(); loss=loss_fn(self.network_(X[idx]),Y[idx])
                    if p.get('l1',0): loss=loss+p['l1']*sum(v.abs().sum() for v in self.network_.parameters())
                    loss.backward(); opt.step()
                self.network_.eval()
                with torch.no_grad():
                    self.loss_curve_.append(float(loss_fn(self.network_(X[train]),Y[train])))
                    self.validation_loss_curve_.append(float(loss_fn(self.network_(X[valid]),Y[valid])))
                if not np.isfinite([self.loss_curve_[-1],self.validation_loss_curve_[-1]]).all(): raise ValueError('Nonfinite CNN loss')
                self.learning_rate_curve_.append(opt.param_groups[0]['lr'])
                score=self.validation_loss_curve_[-1]
                if score<best:
                    best=score; stale=0; self.best_epoch_=len(self.loss_curve_)
                    best_state={k:v.detach().clone() for k,v in self.network_.state_dict().items()}
                else: stale+=1
                if scheduler: scheduler.step(score)
                if p.get('patience',0) and stale>=p['patience']: break
            self.network_.load_state_dict(best_state)
        return self

    def _output(self,x):
        import torch
        x=np.asarray(x,dtype=np.float32)
        if x.ndim!=3 or x.shape[1:]!=self.input_shape_ or not np.isfinite(x).all(): raise ValueError('Invalid CNN input')
        self.network_.eval()
        with torch.no_grad(): return self.network_(torch.tensor((x-self.mean_)/self.scale_).transpose(1,2))

# D01 candidate — MLP foundation
Parent checkpoint 4a0d58ac54b9e9d808254fa89a935f4164b4915c.
Adds sklearn MLPRegressor and MLPClassifier to existing registry, bounded width/depth/epochs, activation, L2 and learning rate. Adam, fixed seed, no early stopping. Fold-local existing preprocessing; training-only objective history, explicit convergence warnings. Binary classification only. No PyTorch, multiclass, multilabel or new QML acceptance claimed. Windows acceptance pending. 17 regression and 14 classification models.

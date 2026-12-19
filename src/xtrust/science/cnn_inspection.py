"""Inspect actual module output shapes without updating training state."""
def inspect_network(network, channels, length):
    import torch
    states=[(m,m.training) for m in network.modules()]
    rows=[dict(layer='Input',shape=[channels,length])]
    try:
        network.eval()
        with torch.no_grad():
            x=torch.zeros(1,channels,length)
            for module in network:
                x=module(x)
                rows.append(dict(layer=type(module).__name__,shape=list(x.shape[1:])))
    finally:
        for module,state in states: module.training=state
    return rows

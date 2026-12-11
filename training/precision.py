"""Static-scaled optimizer update: overflow aborts, no hidden scaler resume state."""
def finish_update(parameters, optimizer, scale):
    import math
    import torch
    parameters = list(parameters)
    if not math.isfinite(scale) or scale < 1:
        raise ValueError('Invalid static loss scale')
    if not any(p.grad is not None for p in parameters):
        raise ValueError('No gradients to update')
    for parameter in parameters:
        if parameter.grad is not None:
            parameter.grad.div_(scale)
    norm = torch.nn.utils.clip_grad_norm_(parameters, 1.0, error_if_nonfinite=True)
    optimizer.step()
    if any(not torch.isfinite(p).all() for p in parameters):
        raise ValueError('Nonfinite parameter update')
    return norm

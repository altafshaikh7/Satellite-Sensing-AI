import pytest
import torch
from training.precision import finish_update


def test_scaled_update_equals_unscaled_update_and_resume():
    weights=[]
    for scale in [1.0,128.0]:
        p=torch.nn.Parameter(torch.tensor([0.2,-0.1]))
        optimizer=torch.optim.SGD([p],lr=0.01,momentum=0)
        for _ in range(2):
            optimizer.zero_grad();loss=((p-torch.tensor([0.3,0.2]))**2).mean()
            (loss*scale).backward();finish_update([p],optimizer,scale)
        weights.append(p.detach().clone())
    assert torch.equal(*weights)
    p=torch.nn.Parameter(torch.tensor([0.2,-0.1]))
    for _ in range(2):
        # Exact no-momentum resume: fresh optimizer, restored safe parameter values.
        optimizer=torch.optim.SGD([p],lr=0.01,momentum=0)
        (128*((p-torch.tensor([0.3,0.2]))**2).mean()).backward()
        finish_update([p],optimizer,128);p=torch.nn.Parameter(p.detach().clone())
    assert torch.equal(p,weights[0])


def test_overflow_aborts_before_parameter_update():
    p=torch.nn.Parameter(torch.tensor([1.0]));original=p.detach().clone()
    optimizer=torch.optim.SGD([p],lr=0.1);p.grad=torch.tensor([float('inf')])
    with pytest.raises(RuntimeError):finish_update([p],optimizer,128)
    assert torch.equal(p,original)

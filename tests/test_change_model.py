"""Synthetic architecture checks, not trained satellite model evaluation."""
import pytest
import torch
from training.change_model import SatQuerySiameseUNet


def test_exact_cdv1_architecture_and_temporal_symmetry():
    torch.set_num_threads(2)
    torch.manual_seed(26167)
    model = SatQuerySiameseUNet().eval()
    assert sum(p.numel() for p in model.parameters()) == 783425
    before, after = torch.rand(1, 3, 32, 40), torch.rand(1, 3, 32, 40)
    with torch.inference_mode():
        a, b = model(before, after), model(after, before)
    assert a.shape == (1, 1, 32, 40) and torch.isfinite(a).all()
    assert torch.equal(a, b)
    with pytest.raises(ValueError, match='shapes differ'):
        model(before, after[..., :-1])


def test_cdv1_rejects_invalid_channels():
    model = SatQuerySiameseUNet()
    with pytest.raises(ValueError, match='RGB'):
        model(torch.ones(1, 1, 16, 16), torch.ones(1, 1, 16, 16))

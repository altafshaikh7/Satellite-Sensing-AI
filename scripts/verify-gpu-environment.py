"""Small synthetic CUDA/AMP correctness check; does not train any satellite model."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from training.precision import finish_update


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);a=parser.parse_args()
    if a.output.exists():raise ValueError('Refusing to overwrite GPU evidence')
    import torch
    if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
    torch.manual_seed(26167);torch.cuda.manual_seed_all(26167)
    x=torch.tensor([[0.1,0.2],[0.3,0.4]],device='cuda');target=torch.tensor([[0.2],[0.1]],device='cuda')
    results=[]
    for amp in [False,True]:
        model=torch.nn.Linear(2,1,bias=False).to('cuda')
        with torch.no_grad():model.weight.fill_(0.1)
        optimizer=torch.optim.SGD(model.parameters(),lr=0.01,momentum=0);scale=128 if amp else 1
        with torch.autocast('cuda',dtype=torch.float16,enabled=amp):loss=((model(x).float()-target)**2).mean()
        (loss*scale).backward();norm=finish_update(model.parameters(),optimizer,scale)
        assert torch.isfinite(model.weight).all()
        results.append({'autocast':amp,'loss':float(loss.detach()),'norm':float(norm),'weights':model.weight.detach().cpu().tolist()})
    delta=float((torch.tensor(results[0]['weights'])-torch.tensor(results[1]['weights'])).abs().max())
    assert delta<1e-5
    report={'status':'PASS','torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0),
        'synthetic_linear_updates':2,'satellite_training_executed':False,'float32_float16_max_weight_difference':delta,'results':results}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as fp:json.dump(report,fp,indent=2)
    print(json.dumps(report))


if __name__=='__main__':main()

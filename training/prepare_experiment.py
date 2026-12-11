"""Prepare a versioned, unsubmitted V5/V2 experiment from reviewed real manifests."""
import argparse
import json
from pathlib import Path
from training.audit import audit
from training.contracts import Manifest, Experiment, read_json
from backend.app.pipeline.files import safe_path


def prepare(version, manifest, root, dependencies, base_revision, base_license):
    if version not in ('optical-v5', 'cdvqa-v2'):
        raise ValueError('Only new V5/V2 experiments are supported')
    data = Manifest.model_validate(manifest)
    if 'test' not in {r.split for r in data.records}:
        raise ValueError('Independent test split required; never select checkpoints on it')
    allowed = {'binary', 'caption', 'vqa', 'mcq'} if version == 'optical-v5' else {'change_vqa'}
    if any(r.task not in allowed for r in data.records):
        raise ValueError('Task does not match experiment identity')
    report = audit(manifest, root)
    config = Experiment(run_id=version+'-preflight', base_revision=base_revision,
        base_license_reference=base_license, manifest_sha256=report['manifest_sha256'],
        precision='float16', loss_scale=128, balance_answers=True, steps=4, accumulation=1, eval_every=2,
        max_tokens=2048, max_new_tokens=48 if version=='cdvqa-v2' else 192,
        dependencies=dependencies)
    return {'experiment':config.model_dump(mode='json'), 'dataset_audit':report,
        'training_executed':False, 'submitted':False, 'approved':False,
        'gates':['Review answerability and caption metadata claims before training.',
                 'Balance reference answers within question families and geography.',
                 'Counterfactual controls require reviewed labels and a separately identified origin.',
                 'Current training manifest accepts geospatial TIFFs; benchmark PNGs must not receive invented dates.',
                 'Run four-step CUDA preflight, inspect finite losses, then create a NEW run config for full training.',
                 'Select using validation only; evaluate frozen checkpoint on independent test once.']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', required=True, choices=['optical-v5','cdvqa-v2'])
    p.add_argument('--manifest', required=True); p.add_argument('--root', required=True)
    p.add_argument('--dependencies', required=True); p.add_argument('--base-revision', required=True)
    p.add_argument('--base-license', required=True); p.add_argument('--output', required=True)
    a = p.parse_args()
    result = prepare(a.version, read_json(a.manifest), a.root, read_json(a.dependencies), a.base_revision, a.base_license)
    output = safe_path(Path(a.output).absolute()); output.mkdir(parents=True, exist_ok=False)
    for name, value in [('experiment.json',result['experiment']), ('preflight.json',result)]:
        with (output/name).open('x', encoding='utf-8') as fp: json.dump(value,fp,indent=2,allow_nan=False)
    print('Prepared only: training_executed=false; submitted=false; approved=false')


if __name__ == '__main__':
    main()

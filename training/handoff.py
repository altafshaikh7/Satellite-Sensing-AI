"""Translate a reviewed merged export into the existing model-card contract.
This validates a handoff; it never registers or approves a model.
"""
import argparse,json
from pathlib import Path
from backend.app.schemas.models import ModelMetadata
from backend.app.ai.registry import inspect_artifacts
from training.exports import verify
from training.contracts import read_json

def validate(card,directory,export):
    card=ModelMetadata.model_validate(card)
    verify(directory,export['files'])
    if card.artifact_kind!='trained_export' or card.adapter_id!='smolvlm_merged_cpu_v1':raise ValueError('Reviewed merged optical adapter required')
    if set(card.tasks)-{'vqa','caption'} or len(card.inputs)!=1:raise ValueError('Current deployment adapter is single-image optical only')
    if [f.model_dump(mode='json') for f in card.files]!=export['files']:raise ValueError('Card/export inventory mismatch')
    p=export['provenance']
    if card.provenance.base_model_revision!=p['base_revision'] or card.provenance.split_manifest_sha256!=p['manifest_sha256'] or card.inputs[0].model_dump(mode='json')!=p['preprocessing']:raise ValueError('Training/deployment provenance or preprocessing differs')
    if not card.provenance.training_run or not card.provenance.validation_reference:raise ValueError('Actual training/evaluation references required')
    inspect_artifacts(card,Path(directory).absolute())
    return {'handoff_contract_valid':True,'approved':False,'runtime_verified':False,'required_next':['operator source/license review','reference tensor and preprocessing parity','real local model load/generation','independent scientific evaluation','explicit existing RegistrationApproval']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--card',required=True);p.add_argument('--directory',required=True);p.add_argument('--export',required=True);a=p.parse_args()
    print(json.dumps(validate(read_json(a.card),a.directory,read_json(a.export))))
if __name__=='__main__':main()

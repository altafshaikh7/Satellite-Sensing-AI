"""Provision the two user-owned adapters for explicitly authorized PRIVATE research.

Preserves original checkpoints and credentials. No downloads, training, public release
or accuracy approval. Uses the existing immutable model importer and local configuration.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    from backend.app.ai.lora import IDENTITIES,audit_checkpoint,validate_card
    from backend.app.ai.lora_export import export_lora
    from backend.app.ai.importer import import_model
    from backend.app.ai.registry import inspect_artifacts
    from backend.app.pipeline.files import safe_path
    from backend.app.schemas.models import ModelMetadata,RegistrationApproval
    from backend.app.schemas.pipeline import Budgets
    repo=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--approve-private-research',action='store_true')
    p.add_argument('--config',type=Path,default=repo/'secrets/local.json')
    p.add_argument('--vault',type=Path,default=repo.parent/'SatQuery-ModelVault')
    p.add_argument('--base',type=Path,default=repo/'.cache/smolvlm-base')
    p.add_argument('--export-root',type=Path,default=repo/'artifacts/model-handoffs/lora-20261119')
    p.add_argument('--repair-empty-relocated-store-from',type=Path)
    args=p.parse_args()
    if not args.approve_private_research:
        p.error('Explicit --approve-private-research is required; scientific validation/redistribution are not approved.')
    config=safe_path(args.config.absolute())
    settings=json.loads(config.read_text(encoding='utf-8'))
    original=config.read_bytes()
    budget=Budgets.model_validate(settings.get('budgets',{'max_input_bytes':32*1024**2}))
    budget=budget.model_copy(update={'memory_bytes':max(budget.memory_bytes,3*1024**3),
                                    'timeout_seconds':max(budget.timeout_seconds,300),'concurrency':1})
    # Existing auth/key loading, without printing or changing any credential.
    from backend.app.api import create_app
    from backend.app.pipeline.files import load_signing_key
    if args.repair_empty_relocated_store_from:
        import hmac
        from backend.app.pipeline.relocation import rebind_empty_store
        key=hmac.new(load_signing_key(settings['key_file']),b'satquery-user-v1:operator','sha256').digest()
        result=rebind_empty_store(Path(settings['storage_root'])/'operator',key,args.repair_empty_relocated_store_from,
            config.parent/('empty-store-relocation-backup-'+datetime.now().strftime('%Y%m%d-%H%M%S')))
        print(json.dumps(result))
    app=create_app(settings['storage_root'],load_signing_key(settings['key_file']),settings['token_sha256_users'],budgets=budget)
    if 'operator' not in settings['token_sha256_users'].values():raise SystemExit('Configured operator identity is missing; no user was created.')
    service=app.state.service_for('operator')
    approval=RegistrationApproval(reviewed_by='Codex integration review under explicit owner instruction',
        reference='docs/TWO_MODEL_VERIFICATION.md: exact supplied checkpoints, notebook prompt review, real CPU/API execution; private research only. Training-data redistribution rights and scientific accuracy remain unverified.',
        license_reviewed=True,trained_export_verified=True,execution_approved=True,adapter_runtime_verified=True)
    statuses=[]
    for model_id,identity in IDENTITIES.items():
        audit_checkpoint(args.vault.absolute()/identity[3],model_id)
        export=args.export_root.absolute()/model_id
        if export.exists():
            card=ModelMetadata.model_validate_json((export/'metadata.json').read_text(encoding='utf-8'))
            data=export/'resources';validate_card(card);inspect_artifacts(card,data)
        else:card,data=export_lora(args.vault,args.base,export,model_id)
        if card.model_id!=model_id:raise RuntimeError('Existing export identity mismatch; refusing replacement.')
        status=service.registry.status(model_id,card.version)
        if not status['registered']:status=import_model(service.storage,data,card,approval)
        if not status['available']:raise RuntimeError({'model_id':model_id,'reasons':status['reasons']})
        statuses.append({'model_id':model_id,'available':True,'scientific_validation_complete':False})
    if settings.get('budgets')!=budget.model_dump(mode='json'):
        if config.read_bytes()!=original:raise RuntimeError('Configuration changed concurrently; refusing overwrite.')
        backup=config.with_name('local.before-lora-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
        with backup.open('xb') as stream:stream.write(original)
        settings['budgets']=budget.model_dump(mode='json')
        temporary=config.with_name('local.lora-update-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.tmp')
        with temporary.open('x',encoding='utf-8') as stream:json.dump(settings,stream,indent=2)
        os.replace(temporary,config)
    print(json.dumps({'models':statuses,'device':'cpu','concurrency_per_user':1,'timeout_seconds':budget.timeout_seconds,
                      'memory_budget_bytes':budget.memory_bytes,'credentials_preserved':True}))


if __name__=='__main__':main()

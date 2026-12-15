"""Read-only private account checks. Does not wake a Space or run inference."""
import json
import os
import re

from huggingface_hub import HfApi, get_token


def inspect(api, space):
    if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+', space):
        raise ValueError('Set SATQUERY_SPACE_ID to owner/space')
    info = api.space_info(space)
    if info.private is not True:
        raise ValueError('Require private Space')
    runtime = api.get_space_runtime(space)
    quota = api.get_zero_gpu_quota()
    return {'private':True, 'sdk':info.sdk, 'stage':runtime.stage,
            'hardware':runtime.hardware, 'requested_hardware':runtime.requested_hardware,
            'quota_seconds':quota.base, 'remaining_seconds':quota.remaining,
            'resets_at':str(quota.resets_at), 'overquota_used':quota.overquota_used}


if __name__ == '__main__':
    token = get_token()
    if not token:
        raise SystemExit('BLOCKED: no private Hub login. Use hf auth login locally.')
    try:
        result = inspect(HfApi(token=token, endpoint='https://huggingface.co'),
                         os.environ['SATQUERY_SPACE_ID'])
    except Exception:
        raise SystemExit('BLOCKED: private metadata or quota unavailable. Check account and read scope.') from None
    print(json.dumps(result, default=str))

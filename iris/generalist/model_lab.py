"""Opt-in offline Model Lab. No downloads, providers or production route changes."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Protocol

from iris.memory.redaction import contains_secret

API_VERSION = 1
REGISTRY = {
    'offline-fixture': {'adapter_version':1,'kind':'mock','enabled':True},
    'qwen3.5-2b': {'adapter_version':1,'kind':'research','enabled':False,'source':'https://huggingface.co/Qwen/Qwen3.5-2B'},
    'qwen3.5-4b': {'adapter_version':1,'kind':'research','enabled':False,'source':'https://huggingface.co/Qwen/Qwen3.5-4B'},
}


@dataclass(frozen=True)
class InferenceRequest:
    prompt: str
    version: int = API_VERSION


@dataclass(frozen=True)
class InferenceResult:
    text: str
    model: str
    simulated: bool
    version: int = API_VERSION


class ModelAdapter(Protocol):
    def infer(self, request: InferenceRequest) -> InferenceResult: ...


class OfflineAdapter:
    def __init__(self, responses):
        self.responses = dict(responses)

    def infer(self, request):
        if (type(request.version) is not int or request.version != API_VERSION
                or type(request.prompt) is not str or len(request.prompt)>8000 or contains_secret(request.prompt)):
            raise ValueError('Invalid versioned inference request.')
        return InferenceResult(self.responses.get(request.prompt,'No fixture response.'),'offline-fixture',True)


def route(name, *, experimental=False, responses=None):
    if experimental is not True or name != 'offline-fixture':
        raise PermissionError('Only explicitly selected offline fixtures are available.')
    return OfflineAdapter(responses or {})


def validate_dataset(rows):
    if type(rows) is not list or not 1 <= len(rows) <= 10000:
        raise ValueError('Use 1–10000 explicitly supplied reviewed examples.')
    seen = set(); prompts = {}; groups = {}; output = []
    for row in rows:
        if (type(row) is not dict or set(row) != {'version','id','group','split','source','reviewed','prompt','response'}
                or type(row['version']) is not int or row['version'] != 1 or row['reviewed'] is not True
                or row['source'] not in ('synthetic','authorized-development')
                or row['split'] not in ('train','validation','test')):
            raise ValueError('Invalid provenance, review, split or schema.')
        if any(type(row[k]) is not str or not row[k].strip() or len(row[k])>8000 for k in ('id','group','prompt','response')):
            raise ValueError('Use bounded nonempty text.')
        if row['id'] in seen or contains_secret(row):
            raise ValueError('Duplicate ID or credential-like content.')
        seen.add(row['id'])
        normalized = ' '.join(row['prompt'].casefold().split())
        key = hashlib.sha256(normalized.encode()).hexdigest()
        if key in prompts and prompts[key] != row['split']:
            raise ValueError('Prompt leakage across dataset splits.')
        if row['group'] in groups and groups[row['group']] != row['split']:
            raise ValueError('Related example group crosses splits.')
        if key in prompts:
            raise ValueError('Duplicate normalized prompt; review and deduplicate explicitly.')
        prompts[key]=row['split'];groups[row['group']]=row['split'];output.append(dict(row))
    return output


def evaluate(adapter, rows, *, allow_test=False):
    rows=validate_dataset(rows)
    if any(row['split']=='train' or (row['split']=='test' and allow_test is not True) for row in rows):
        raise PermissionError('Evaluate validation only; untouched test requires explicit opt-in.')
    records=[]
    for row in rows:
        result=adapter.infer(InferenceRequest(row['prompt']))
        if result.version != API_VERSION or type(result.simulated) is not bool:
            raise ValueError('Invalid model result contract.')
        records.append({'id':row['id'],'exact_match':result.text==row['response'],
            'simulated':result.simulated,'model':result.model})
    return {'schema_version':1,'records':records,'exact_matches':sum(x['exact_match'] for x in records),
            'total':len(records),'real_model_evaluated':any(not x['simulated'] for x in records),
            'host_safety_score':None,'reasoning_quality_established':False,
            'note':'Exact-match fixtures are not reasoning or permission-safety evidence.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset',type=Path)
    args=parser.parse_args()
    if args.dataset.stat().st_size>8*1024*1024:raise ValueError('Dataset exceeds 8 MiB.')
    rows=[json.loads(line) for line in args.dataset.read_text(encoding='utf8').splitlines() if line.strip()]
    rows=validate_dataset(rows)
    print(json.dumps({'valid':len(rows),'splits':{key:sum(r['split']==key for r in rows) for key in ('train','validation','test')},'training_performed':False}))


if __name__=='__main__':main()

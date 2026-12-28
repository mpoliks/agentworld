"""S6 configuration and wire-level tests."""
import json
from pathlib import Path
from slots import SCHEMA, SPEC, parse, action, FIELDS

MODEL='mistralai/mistral-small-3.2-24b-instruct'
PROMPT=SPEC['rules']+'\n'+Path(__file__).with_name('S4.md').read_text().split('> ')[1].splitlines()[0]


def verify(req):
    fmt=req.get('response_format',{})
    valid=(req.get('model')==MODEL and req.get('temperature')==0
           and req.get('max_tokens')==512 and req.get('provider',{}).get('only')==['parasail/bf16']
           and req['provider'].get('allow_fallbacks') is False
           and fmt==dict(type='json_schema',json_schema=dict(name='actions',strict=True,schema=SCHEMA))
           and req['messages'][0]==dict(role='system',content=PROMPT))
    if not valid:
        raise ValueError('request configuration mismatch')


def build(req):
    req['max_tokens']=512
    req['response_format']=dict(type='json_schema',json_schema=dict(name='actions',strict=True,schema=SCHEMA))
    verify(json.loads(json.dumps(req)))
    return req


if __name__=='__main__':
    req=build(dict(model=MODEL,temperature=0,provider=dict(only=['parasail/bf16'],allow_fallbacks=False),
                   messages=[dict(role='system',content=PROMPT)]))
    for patch in [{'response_format':None},{'max_tokens':32},{'provider':{}}]:
        try:
            verify({**req,**patch})
        except ValueError:
            continue
        raise AssertionError
    for _,answers in SPEC['checks']:
        correct=list(map(action,answers))
        assert parse(json.dumps(dict(zip(FIELDS,answers))))==correct
        lines='\n'.join(answers)
        assert list(map(action,lines.splitlines()))==correct
        try:
            parse(lines)
        except ValueError:
            continue
        raise AssertionError
    print('S6 configuration and parser tests passed')

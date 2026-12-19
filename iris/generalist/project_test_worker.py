"""Trusted offline checks only. Never import or execute project source."""
import ast
import json
import os
from pathlib import Path
import sys


def main():
    # The host assigns the Windows Job Object before supplying this input.
    request=json.loads(sys.stdin.buffer.read(160001))
    def guard(event,args):
        if event.startswith(('socket.','subprocess.','os.system','os.spawn','ctypes.')):
            raise PermissionError('Offline fixture has no external authority')
        if event=='open':
            raise PermissionError('Tests use only the approved in-memory input snapshot')
    sys.addaudithook(guard)
    rows=[]
    for path,text in request['texts'].items():
        try:
            if request['configuration']['name']=='json-contract':
                value=json.loads(text)
                passed=json.dumps(value,sort_keys=True,allow_nan=False)==json.dumps(request['configuration']['expected'][path],sort_keys=True,allow_nan=False)
            elif request['configuration']['name']=='python-syntax':
                ast.parse(text);passed=True
            else:raise ValueError('Unknown fixed check')
        except (ValueError,SyntaxError,RecursionError):passed=False
        rows.append({'path':path,'passed':passed})
    passed=all(row['passed'] for row in rows)
    print(json.dumps({'checks':rows,'passed':passed},sort_keys=True))
    if not passed:print('One or more approved fixture checks failed.',file=sys.stderr)
    return 0 if passed else 1


if __name__=='__main__':
    try:sys.exit(main())
    except Exception:
        print('Trusted fixture worker failed.',file=sys.stderr)
        sys.exit(2)

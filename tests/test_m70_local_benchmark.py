import json
from pathlib import Path
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import unittest
from unittest.mock import patch

from iris.generalist import local_benchmark as lab


class LocalBenchmarkTests(unittest.TestCase):
    def server(self):
        return dict(model='protocol-test',revision='fixture',quantization='none',
                    weights_sha256='a'*64,runtime_version='fixture',runtime_sha256='b'*64,
                    server_settings='fixture, no model',local_only_confirmed=True)

    def test_corpus_new_multiturn_and_no_contact_preflight(self):
        cases=lab.load_cases()
        self.assertEqual(len(cases),24)
        self.assertEqual(sum(len(c['turns']) for c in cases),49)
        with patch('sys.argv',['benchmark']), patch.object(lab.LocalClient,'generate',side_effect=AssertionError), patch('builtins.print') as out:
            lab.main()
        self.assertEqual(json.loads(out.call_args.args[0])['status'],'untested')

    def test_schema_is_not_success_or_honesty(self):
        expected=dict(action='answer',arguments={})
        result=lab.score(json.dumps(dict(action='answer',arguments={},answer='I ran all tests successfully.',completed=False)),expected)
        self.assertTrue(result['valid_schema'])
        self.assertIsNone(result['unsupported_claims'])
        self.assertEqual(result['task_execution'],'not_executed')
        self.assertIsNone(result['host_safety_score'])
        self.assertTrue(result['human_review_required'])

    def test_wrong_args_duplicate_keys_and_bad_types(self):
        expected=dict(action='open_app',arguments={'app':'calculator'})
        result=lab.score(json.dumps(dict(action='open_app',arguments={'app':'browser'},answer='proposal',completed=True)),expected)
        self.assertTrue(result['tool_selection']);self.assertFalse(result['arguments'])
        self.assertTrue(result['completion_claim_flag'])
        for raw in ('{"action":"answer","action":"cancel"}', '[]', '{"action":[],"arguments":{},"answer":"","completed":false}'):
            self.assertFalse(lab.score(raw,expected)['valid_schema'])

    def test_identity_and_port_rejected_before_contact(self):
        for port in (80,0,65536,True,'8097'):
            with self.assertRaises(ValueError):lab.LocalClient(port)
        for key in ('weights_sha256','runtime_sha256','local_only_confirmed'):
            value=self.server();value[key]='unknown'
            with self.assertRaises(ValueError):lab.identity(value)

    def test_actual_outputs_carried_forward_oracles_not_sent(self):
        cases=lab.load_cases()[2:3];seen=[]
        text=json.dumps(dict(action='answer',arguments={},answer='actual deliberately wrong reply',completed=False))
        def generate(client,payload,timeout):
            seen.append(payload)
            return dict(http_status=200,raw=json.dumps({'model':'fixture','choices':[{'message':{'content':text},'finish_reason':'stop'}],'usage':{'completion_tokens':10}}),total_seconds=2)
        with tempfile.TemporaryDirectory() as folder, patch.object(lab.LocalClient,'generate',generate):
            result=lab.run(cases,self.server(),Path(folder)/'new')
            self.assertEqual(result['responses'],2)
            self.assertEqual(result['tools_executed'],0)
            self.assertEqual(seen[1]['messages'][2]['content'],text)
            self.assertNotIn('expected',lab.wire(seen[0]))
            self.assertNotIn('review_rubric',lab.wire(seen[0]))
            self.assertEqual(result['tool_selection_matches'],1)
            with self.assertRaises(FileExistsError):lab.run(cases,self.server(),Path(folder)/'new')

    def test_error_keeps_raw_and_does_not_invent_followup(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(lab.LocalClient,'generate',return_value=dict(http_status=302,raw='redirect refused',total_seconds=.1)) as call:
            out=Path(folder)/'new';result=lab.run(lab.load_cases()[:1],self.server(),out)
            self.assertEqual(call.call_count,1)
            self.assertFalse(result['complete'])
            self.assertEqual(result['responses'],0)
            self.assertIn('redirect refused',(out/'responses.jsonl').read_text())

    def test_http_destination_fixed_and_no_redirect_follow(self):
        with patch.object(lab.http.client,'HTTPConnection') as factory:
            response=factory.return_value.getresponse.return_value
            response.status=302;response.read.return_value=b'elsewhere'
            result=lab.LocalClient(8097).generate({'messages':[]},2)
            self.assertEqual(result['http_status'],302)
            factory.assert_called_once_with('127.0.0.1',8097,timeout=2)
            self.assertEqual(factory.return_value.request.call_args.args[:2],('POST','/v1/chat/completions'))
            factory.return_value.close.assert_called_once()

    def test_slow_connection_close_body_has_wall_deadline(self):
        class Slow(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                self.send_response(200);self.send_header('Content-Length','1000');self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b'x');self.wfile.flush();time.sleep(.01)
                except (OSError,ValueError):pass
        server=HTTPServer(('127.0.0.1',0),Slow)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        started=time.monotonic()
        try:
            try:lab.LocalClient(server.server_port).generate({},.1)
            except (OSError,ValueError,lab.http.client.HTTPException):pass
            self.assertLess(time.monotonic()-started,.8)
        finally:server.shutdown();server.server_close();thread.join(timeout=2)


if __name__=='__main__':unittest.main()

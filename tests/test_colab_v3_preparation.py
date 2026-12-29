"""Checks for the Colab V3 handoff; never load models or start training."""
import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'src'))
import prepare_sft_v3_colab as prepare
spec=importlib.util.spec_from_file_location('v3_trainer_test',ROOT/'scripts/train.py')
trainer=importlib.util.module_from_spec(spec);spec.loader.exec_module(trainer)

class ColabV3PreparationTests(unittest.TestCase):
    def test_frozen_prompt_accepts_v3_and_rejects_record_or_pin_drift(self):
        with tempfile.TemporaryDirectory(prefix='kuhp-v3-prompt-') as folder:
            root=Path(folder); path=root/'system_prompt.txt'
            path.write_text('Frozen V3 prompt',encoding='utf-8')
            manifest=dict(system_prompt=dict(path=path.name,sha256=prepare.sha(path)))
            records=[dict(messages=[dict(role='system',content='Frozen V3 prompt')])]
            with patch.object(prepare,'ROOT',root):
                self.assertEqual(prepare.check_system_prompt(records,manifest),'Frozen V3 prompt')
                records[0]['messages'][0]['content']='Legacy prompt'
                with self.assertRaisesRegex(AssertionError,'System prompt drift'):
                    prepare.check_system_prompt(records,manifest)
                path.write_text('Changed pin',encoding='utf-8')
                with self.assertRaisesRegex(AssertionError,'hash mismatch'):
                    prepare.check_system_prompt(records,manifest)

    def test_token_measurement_rejects_missing_assistant_mask(self):
        class Tokenizer:
            def apply_chat_template(self,*args,**kwargs):
                self.kwargs=kwargs
                return dict(input_ids=[1,2,3],assistant_masks=[0,0,0])
        t=Tokenizer()
        with self.assertRaisesRegex(ValueError,'assistant-only'):
            prepare.measure(dict(id='synthetic',messages=[]),t,'template')
        self.assertIs(t.kwargs['truncation'],False)

    def test_preflight_checks_selected_rag_without_loading_weights_or_creating_output(self):
        with tempfile.TemporaryDirectory(prefix='kuhp-v3-check-') as folder:
            p=Path(folder);rag=p/'corrected.jsonl';rag.write_text('{}\n')
            system='synthetic system';meta={}
            for split in ('train','valid'):
                row=dict(split=split,review_status='ai_pre_review_pass',target_token_count=8,
                         messages=[dict(role=role,content=system if role=='system' else 'test') for role in ('system','user','assistant')])
                path=p/(split+'.jsonl');path.write_text(json.dumps(row)+'\n')
                meta[path.name]=dict(sha256=trainer.sha256_file(path),record_count=1)
            manifest=dict(status='ready_for_training',training_ready=True,approval_mode='owner_delegated_ai',
                          owner_accepted_ai_review=True,files=meta,token_budget=dict(trainer_max_length=1024),
                          tokenizer_and_template=dict(revision='synthetic-revision'),
                          provenance=dict(system_prompt_sha256=hashlib.sha256(system.encode()).hexdigest(),rag_chunks_sha256=trainer.sha256_file(rag)))
            mp=p/'manifest.json';mp.write_text(json.dumps(manifest))
            args=['train.py','--preflight-only','--model',str(p/'absent-model'),
                  '--train',str(p/'train.jsonl'),'--valid',str(p/'valid.jsonl'),'--manifest',str(mp),
                  '--rag-chunks',str(rag),'--output',str(p/'output')]
            with patch.object(sys,'argv',args),patch('kuhp_assistant.model.local_huggingface_revision',return_value=('synthetic-revision','hash')):
                output=io.StringIO()
                with contextlib.redirect_stdout(output):trainer.main()
                self.assertEqual(json.loads(output.getvalue())['status'],'PASS')
                self.assertFalse(json.loads(output.getvalue())['training_started'])
                self.assertFalse((p/'output').exists())
                rag.write_text('tampered\n')
                with self.assertRaisesRegex(SystemExit,'RAG chunks hash'):
                    trainer.main()
                self.assertFalse((p/'output').exists())

if __name__=='__main__':unittest.main()

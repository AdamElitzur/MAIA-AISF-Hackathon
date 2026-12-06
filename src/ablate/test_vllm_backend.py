import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from src.ablate.vllm_backend import VllmBackend, make_backend


LABELS = {'A': 101, 'B': 102, 'C': 103, 'D': 104}
REQUESTS = [
    {'input_token_ids': prefix, 'label_token_ids': LABELS, 'max_new_tokens': 1}
    for prefix in ([1, 2, 3], [4, 5])
]


class VllmBackendTests(unittest.TestCase):
    def setUp(self):
        self.backend = VllmBackend('https://vllm.example.invalid/v1', 'qwen-pinned', 'test-only')

    def mock_response(self, choices, model='qwen-pinned'):
        body = io.BytesIO(json.dumps({'model': model, 'choices': choices}).encode())
        return patch.object(self.backend.opener, 'open', return_value=body)

    def test_native_batch_and_response_indices(self):
        choices = [
            {'index': 1, 'prompt_token_ids': [4, 5], 'token_ids': [102]},
            {'index': 0, 'prompt_token_ids': [1, 2, 3], 'token_ids': [104], 'text': 'A'},
        ]
        with self.mock_response(choices) as opened:
            observed = self.backend.answer_batch(REQUESTS)
        self.assertEqual([row['answer'] for row in observed], ['D', 'B'])
        self.assertEqual([row['input_token_ids'] for row in observed], [[1, 2, 3], [4, 5]])
        request = opened.call_args.args[0]
        self.assertEqual(request.full_url, 'https://vllm.example.invalid/v1/completions')
        self.assertEqual(request.get_header('Authorization'), 'Bearer test-only')
        self.assertEqual(json.loads(request.data), {
            'model': 'qwen-pinned', 'prompt': [[1, 2, 3], [4, 5]],
            'allowed_token_ids': [101, 102, 103, 104], 'max_tokens': 1, 'temperature': 0,
            'n': 1, 'return_token_ids': True, 'add_special_tokens': False, 'stream': False,
        })

    def test_returns_observed_mismatched_prefix_for_runner_to_reject(self):
        with self.mock_response([{'index': 0, 'prompt_token_ids': [9], 'token_ids': [101]}]):
            row = self.backend.answer_batch(REQUESTS[:1])[0]
        self.assertEqual(row['input_token_ids'], [9])

    def test_missing_and_disallowed_generation_evidence(self):
        with self.mock_response([
            {'index': 0, 'token_ids': [101]},
            {'index': 1, 'prompt_token_ids': [4, 5], 'token_ids': [999], 'text': 'B'},
        ]):
            first, second = self.backend.answer_batch(REQUESTS)
        self.assertEqual(first['status'], 'error')
        self.assertIsNone(second['answer'])
        self.assertEqual(second['n_new_tokens'], 1)

    def test_wrong_alias_and_duplicate_indices_rejected(self):
        with self.mock_response([], model='wrong-model'):
            with self.assertRaisesRegex(ValueError, 'model alias'):
                self.backend.answer_batch(REQUESTS)
        with self.mock_response([{'index': 0}, {'index': 0}]):
            with self.assertRaisesRegex(ValueError, 'duplicated'):
                self.backend.answer_batch(REQUESTS)

    def test_service_errors_do_not_include_private_provider_messages(self):
        cases = [
            (HTTPError('https://private.invalid', 401, 'test-only', {}, io.BytesIO()), 'HTTP 401'),
            (URLError('private.invalid test-only'), 'could not reach'),
        ]
        for error, message in cases:
            with patch.object(self.backend.opener, 'open', side_effect=error):
                with self.assertRaisesRegex(ValueError, message) as ctx:
                    self.backend.answer_batch(REQUESTS)
                self.assertNotIn('test-only', str(ctx.exception))
                self.assertNotIn('private.invalid', str(ctx.exception))

    def test_factory_alias_and_endpoint_validation(self):
        with patch.dict('os.environ', {'ABLATION_VLLM_URL': 'https://vllm.example.invalid'}, clear=True):
            backend = make_backend(manifest={'model': 'artifact', 'served_model_name': 'warm'})
            self.assertEqual(backend.model, 'warm')
            self.assertEqual(backend.endpoint, 'https://vllm.example.invalid/v1/completions')
        with self.assertRaisesRegex(ValueError, 'credential-free HTTPS'):
            VllmBackend('https://test-only@vllm.example.invalid/v1?secret=1', 'warm')


if __name__ == '__main__':
    unittest.main()

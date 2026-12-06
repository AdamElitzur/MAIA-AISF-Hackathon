"""Use a shared HTTPS vLLM completion service for exact one-token replay."""

import json
import math
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirects(HTTPRedirectHandler):
    """Keep prompt IDs and the bearer token on the configured host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _ids(value):
    return isinstance(value, list) and all(type(token) is int and token >= 0 for token in value)


class VllmBackend:
    def __init__(self, endpoint, model, token=None, timeout=60):
        url = urlsplit(endpoint)
        if (url.scheme != 'https' or not url.hostname or url.username is not None
                or url.password is not None or url.query or url.fragment):
            raise ValueError('configure a credential-free HTTPS URL in ABLATION_VLLM_URL')
        if not model or not isinstance(model, str):
            raise ValueError('give the served model alias in the manifest or ABLATION_VLLM_MODEL')
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('ABLATION_VLLM_TIMEOUT must be positive and finite')
        if token and any(not 33 <= ord(char) <= 126 for char in token):
            raise ValueError('ABLATION_VLLM_TOKEN contains an invalid bearer credential')
        self.endpoint = endpoint.rstrip('/')
        if self.endpoint.endswith('/v1'):
            self.endpoint += '/completions'
        elif not self.endpoint.endswith('/v1/completions'):
            self.endpoint += '/v1/completions'
        self.model = model
        self.token = token
        self.timeout = timeout
        self.opener = build_opener(NoRedirects())

    def answer_batch(self, requests):
        if not requests:
            return []
        labels = requests[0].get('label_token_ids')
        if (not isinstance(labels, dict) or set(labels) != set('ABCD')
                or not _ids(list(labels.values())) or len(set(labels.values())) != 4):
            raise ValueError('vLLM batch needs four distinct A–D label token IDs')
        if any(req.get('label_token_ids') != labels or req.get('max_new_tokens') != 1
               or not _ids(req.get('input_token_ids')) or not req['input_token_ids']
               for req in requests):
            raise ValueError('vLLM batch needs nonempty ID prefixes, matched labels, and one-token output')
        response = self._request({
            'model': self.model, 'prompt': [req['input_token_ids'] for req in requests],
            'allowed_token_ids': [labels[letter] for letter in 'ABCD'],
            'max_tokens': 1, 'temperature': 0, 'n': 1,
            'return_token_ids': True, 'add_special_tokens': False, 'stream': False,
        })
        if not isinstance(response, dict) or response.get('model') != self.model:
            raise ValueError('vLLM response did not identify the expected served model alias')
        choices = response.get('choices')
        if not isinstance(choices, list) or len(choices) != len(requests):
            raise ValueError('vLLM response must include one indexed choice per prompt')
        by_index = {}
        reverse_labels = {token: label for label, token in labels.items()}
        for choice in choices:
            index = choice.get('index') if isinstance(choice, dict) else None
            if type(index) is not int or not 0 <= index < len(requests) or index in by_index:
                raise ValueError('vLLM response choice indices are invalid or duplicated')
            prompt = choice.get('prompt_token_ids')
            generation = choice.get('token_ids')
            if not _ids(prompt) or not _ids(generation):
                by_index[index] = {'status': 'error', 'error': 'vLLM choice is missing token ID evidence'}
                continue
            answer = reverse_labels.get(generation[0]) if len(generation) == 1 else None
            by_index[index] = {
                'input_token_ids': prompt, 'n_new_tokens': len(generation), 'answer': answer,
            }
        return [by_index[index] for index in range(len(requests))]

    def _request(self, payload):
        headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        try:
            req = Request(self.endpoint, data=json.dumps(payload).encode('utf-8'), headers=headers)
            with self.opener.open(req, timeout=self.timeout) as response:
                return json.load(response)
        except HTTPError as error:
            error.close()
            raise ValueError(f'vLLM replay returned HTTP {error.code}') from None
        except (URLError, OSError):
            raise ValueError('could not reach the configured vLLM replay service') from None
        except (ValueError, UnicodeError):
            raise ValueError('vLLM replay response could not be decoded as JSON') from None


def make_backend(*, manifest):
    endpoint = os.environ.get('ABLATION_VLLM_URL')
    if not endpoint:
        raise ValueError('set ABLATION_VLLM_URL to the shared warm vLLM HTTPS service')
    pinned_alias = manifest.get('served_model_name')
    override_alias = os.environ.get('ABLATION_VLLM_MODEL')
    if pinned_alias and override_alias and pinned_alias != override_alias:
        raise ValueError('ABLATION_VLLM_MODEL disagrees with the manifest served model alias')
    try:
        timeout = float(os.environ.get('ABLATION_VLLM_TIMEOUT', '60'))
    except ValueError:
        raise ValueError('ABLATION_VLLM_TIMEOUT must be a number') from None
    return VllmBackend(endpoint, pinned_alias or override_alias or manifest.get('model'),
                       os.environ.get('ABLATION_VLLM_TOKEN'), timeout)

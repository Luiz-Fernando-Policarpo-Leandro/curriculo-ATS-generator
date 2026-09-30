import importlib

import pytest


def test_utils_llm_imports_with_current_langchain_core():
    module = importlib.import_module('utils.llm')
    assert hasattr(module, 'PROVIDERS')


def test_call_with_fallback_passes_provider_and_model_context(monkeypatch):
    module = importlib.import_module('utils.llm')

    class FakeLLM:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class DummyPrompt:
        def __or__(self, other):
            return DummyChain(other)

    class DummyChain:
        def __init__(self, llm):
            self.llm = llm

        def invoke(self, variables):
            assert variables['provedor'] == 'provider1'
            assert variables['modelo_usado'] == 'stable-model'
            assert variables['curriculo'] == 'cv'
            assert variables['vaga'] == 'vaga'
            return type('Response', (), {'content': 'ok'})()

    def fake_factory(provider_name=None, model_name=None):
        assert provider_name == 'provider1'
        assert model_name == 'stable-model'
        return DummyPrompt()

    monkeypatch.setattr(module, 'PROVIDERS', {
        'provider1': {
            'env': 'KEY1',
            'cls': FakeLLM,
            'models': [
                {'name': 'stable-model', 'kwargs': lambda key: {'api_key': key, 'model': 'stable-model'}},
            ],
        },
    })
    monkeypatch.setenv('KEY1', 'abc')

    result = module.call_with_fallback({'curriculo': 'cv', 'vaga': 'vaga'}, fake_factory, provider_order=['provider1'])
    assert result == 'ok'


def test_call_with_fallback_raises_clear_error_when_all_providers_fail(monkeypatch):
    module = importlib.import_module('utils.llm')

    def fake_factory(provider_name=None, model_name=None):
        return "prompt"

    class FakeLLM:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __or__(self, other):
            return self

        def invoke(self, variables):
            raise RuntimeError("serviço indisponível")

    monkeypatch.setattr(module, 'PROVIDERS', {
        'provider1': {
            'env': 'KEY1',
            'cls': FakeLLM,
            'models': [
                {'name': 'stable-model', 'kwargs': lambda key: {'key': key}},
            ],
        },
    })
    monkeypatch.setenv('KEY1', 'abc')

    with pytest.raises(RuntimeError, match='Nenhum provedor de IA disponível'):
        module.call_with_fallback({'curriculo': 'cv', 'vaga': 'vaga'}, fake_factory, provider_order=['provider1'])


def test_curriculo_prompt_discourages_overemphasizing_irrelevant_techs():
    from prompt.prompt_curriculo_backup import HUMAN_TEMPLATE, SYSTEM_PROMPT

    prompt_text = f"{SYSTEM_PROMPT}\n{HUMAN_TEMPLATE}"
    assert 'evite exagerar' in prompt_text.lower()
    assert 'ruby on rails' in prompt_text.lower()
    assert 'irrelevante' in prompt_text.lower()

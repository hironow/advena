import pytest
import tenacity

from src.llm import agent


# 外部依存する GeminiModel のダミー実装
class DummyGeminiModel:
    def __init__(self, model_id, temperature, config):
        self.model_id = model_id
        self.temperature = temperature
        self.config = config


# 外部依存する ToolCallingAgent のダミー実装
class DummyToolCallingAgent:
    def __init__(self, tools, model, prompt_templates, max_steps):
        self.tools = tools
        self.model = model
        self.prompt_templates = prompt_templates
        self.max_steps = max_steps

    def run(self, task: str, stream: bool) -> str:
        # 常に <think> タグを含む文字列を返すことでテスト通過させる
        return "<think>dummy response</think>"


def test_call_agent(monkeypatch):
    """
    call_agent 関数が、エージェントの run メソッドを呼び出して正しく結果を返すか検証するテスト
    """
    # agent モジュール内の GeminiModel, ToolCallingAgent, INSTRUCTION_PROMPT をダミーに置き換える
    monkeypatch.setattr(agent, "GeminiModel", DummyGeminiModel)
    monkeypatch.setattr(agent, "ToolCallingAgent", DummyToolCallingAgent)
    monkeypatch.setattr(agent, "INSTRUCTION_PROMPT", "dummy prompt")

    # テスト用の文字列を用意して call_agent を呼び出す
    test_text = "test message"
    result = agent.call_agent_with_dataset(test_text)

    # DummyToolCallingAgent.runと同じ
    assert result == "<think>dummy response</think>"


@pytest.mark.parametrize(
    "override, expected", [(None, "gemini-3.8-flash"), ("custom-model", "custom-model")]
)
def test_call_agent_selects_model_from_environment(monkeypatch, override, expected):
    if override is None:
        monkeypatch.delenv("GEMINI_MODEL", raising=False)
    else:
        monkeypatch.setenv("GEMINI_MODEL", override)
    selected = []

    def model_factory(model_id, **kwargs):
        selected.append(model_id)
        return DummyGeminiModel(model_id, **kwargs)

    monkeypatch.setattr(agent, "GeminiModel", model_factory)
    monkeypatch.setattr(agent, "ToolCallingAgent", DummyToolCallingAgent)
    assert agent.call_agent_with_dataset("dataset") == "<think>dummy response</think>"
    assert selected == [expected]


@pytest.mark.parametrize(
    ("seconds_per_attempt", "expected_attempts"),
    [(100, 3), (298, 2), (299, 1), (300, 1)],
)
def test_call_agent_starts_no_new_attempt_after_300_seconds(
    monkeypatch, seconds_per_attempt, expected_attempts
):
    clock = [0.0]
    attempts = []

    class UntaggedAgent(DummyToolCallingAgent):
        def run(self, task: str, stream: bool) -> str:
            attempts.append(task)
            clock[0] += seconds_per_attempt
            return "no tag"

    monkeypatch.setattr(tenacity.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(tenacity.nap.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(agent, "GeminiModel", DummyGeminiModel)
    monkeypatch.setattr(agent, "ToolCallingAgent", UntaggedAgent)

    with pytest.raises(tenacity.RetryError):
        agent.call_agent_with_dataset("dataset")

    assert len(attempts) == expected_attempts


def test_call_agent_starts_each_show_at_the_initial_temperature(monkeypatch):
    temperatures = []

    def model_factory(model_id, temperature, config):
        temperatures.append(temperature)
        return DummyGeminiModel(model_id, temperature, config)

    class UntaggedAgent(DummyToolCallingAgent):
        def run(self, task: str, stream: bool) -> str:
            return "no tag"

    monkeypatch.setattr(tenacity.nap.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(agent, "GeminiModel", model_factory)
    monkeypatch.setattr(agent, "ToolCallingAgent", UntaggedAgent)

    for _ in range(2):
        with pytest.raises(tenacity.RetryError):
            agent.call_agent_with_dataset("dataset")

    assert temperatures == pytest.approx([0.08, 0.11, 0.14] * 2)

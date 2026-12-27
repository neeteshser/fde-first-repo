"""Settings come from the environment; the key is required and never shown."""
import os
import subprocess
import sys

import config


def run_python(code, **env):
    full_env = {k: v for k, v in os.environ.items() if k != "GROQ_API_KEY"}
    full_env.update(env)
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=full_env,
                          cwd="/")                                # no .env file there


def test_key_is_hidden_when_printed():
    assert "test-key-not-real" not in repr(config.settings)
    assert "groq_api_key" not in config.settings.public()


def test_env_overrides_defaults():
    code = f"import sys; sys.path.insert(0, {os.getcwd()!r}); from config import settings; " \
           "print(settings.app_env, settings.llm_timeout)"
    out = run_python(code, GROQ_API_KEY="x", APP_ENV="prod", LLM_TIMEOUT="7")
    assert out.stdout.strip() == "prod 7"


def test_missing_or_empty_key_stops_startup():
    code = f"import sys; sys.path.insert(0, {os.getcwd()!r}); import config"
    for env in ({}, {"GROQ_API_KEY": ""}):
        out = run_python(code, **env)
        assert out.returncode == 1 and "['GROQ_API_KEY']" in out.stderr


def test_bad_value_is_rejected():
    code = f"import sys; sys.path.insert(0, {os.getcwd()!r}); import config"
    out = run_python(code, GROQ_API_KEY="x", APP_ENV="staging")
    assert out.returncode == 1 and "APP_ENV" in out.stderr

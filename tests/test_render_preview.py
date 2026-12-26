from unittest.mock import MagicMock

import pytest

from commander import render_preview


def test_preview_defaults_and_custom_origin():
    env = {"RENDER_EXTERNAL_URL": "https://example.onrender.com/", "PORT": "10123"}
    result = render_preview.service_environment(env)
    assert result["APP_ORIGIN"] == "https://example.onrender.com"
    assert result["PORT"] == "10123"
    assert result["PRODUCTION"] == result["DATABASE_NOTES"] == "true"
    assert result["SANDBOX_ENABLED"] == "false"
    assert "APP_ORIGIN" not in env
    origin = "https://example.org"
    assert render_preview.service_environment({"APP_ORIGIN": origin})["APP_ORIGIN"] == origin
    with pytest.raises(ValueError):
        render_preview.service_environment({"RENDER_EXTERNAL_URL": "http://example.onrender.com"})


def test_preview_stops_web_if_worker_exits(monkeypatch):
    web, worker = MagicMock(), MagicMock()
    web.poll.return_value = None
    worker.poll.return_value = 1
    launch = MagicMock(side_effect=[web, worker])
    monkeypatch.setenv("APP_ORIGIN", "https://example.org")
    monkeypatch.setattr(render_preview.subprocess, "Popen", launch)
    monkeypatch.setattr(render_preview.signal, "signal", MagicMock())
    assert render_preview.main() == 1
    assert launch.call_args_list[0].args[0][2] == "uvicorn"
    assert launch.call_args_list[1].args[0][2] == "commander.worker"
    web.terminate.assert_called_once()
    worker.terminate.assert_not_called()
    web.wait.assert_called_once()
    worker.wait.assert_called_once()

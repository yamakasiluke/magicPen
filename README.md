# MagicPen

MagicPen is a CLI-first Python code agent scaffold built around LangGraph. The first slice wires the user-facing commands, shared service layer, LangGraph graph, read-only repository inspection tool, approval interrupt, and FastAPI adapter.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
magicpen plan "Inspect this repo and propose next steps"
```

The default model provider is `mock`, so the first implementation slice runs without API keys. Configure a real provider with environment variables:

```bash
export MAGICPEN_MODEL__PROVIDER=openai
export MAGICPEN_MODEL__MODEL=gpt-4.1-mini
```

Provider packages are optional extras:

```bash
pip install -e ".[openai,dev]"
pip install -e ".[anthropic,dev]"
pip install -e ".[ollama,dev]"
```

## CLI

```bash
magicpen plan "Design the change" --repo .
magicpen run "Implement the change" --repo .
magicpen approve THREAD_ID
magicpen resume THREAD_ID --resume-value '{"approved": false}'
magicpen history
magicpen config --json
magicpen serve --host 127.0.0.1 --port 8010
```

`run` currently reaches the approval gate before side effects. This is intentional: the agent has the orchestration and approval shape first, with edit and shell tools present but not yet autonomously scheduled by the mock planner.

## API

Start the API with:

```bash
magicpen serve
```

Routes:

- `POST /runs`
- `POST /runs/{thread_id}/resume`
- `POST /runs/{thread_id}/approve`
- `GET /runs`
- `GET /config`

## Architecture

- Typer and Rich own the CLI user experience.
- FastAPI exposes the same service boundary as the CLI.
- `AgentService` is the single orchestration entry point.
- LangGraph owns state, checkpoints, interrupts, and graph execution.
- LangChain tool schemas describe repository and side-effecting tools.
- Pydantic Settings handles environment and `.env` configuration.
- SQLite stores checkpoints and run metadata locally by default.

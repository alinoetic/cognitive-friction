# Cognitive Friction Engine

Adversarial multi-agent debate system using LLMs. Agents get assigned epistemic roles
(risk analyst, contrarian, fact checker, etc) and run through structured critique rounds
to stress-test ideas.

The point: get real pushback from multiple perspectives, not the usual agreeable LLM output.
Repeated randomized runs show which parts of an idea survive or fall apart under pressure.

## Setup

```bash
pip install -r requirements.txt
```

Set your API key in `.env`:
```
OPENAI_API_KEY=sk-xxxx
```

## Usage

Edit `run_config.yaml` with your premise and process instruction, then:
```bash
python main.py --config run_config.yaml
```

Or pass everything via CLI:
```bash
python main.py --premise "..." --process-instruction "..." --multi-run 5 --max-iter 3 --verbose
```

Results go to `logs/run_*/` as JSON and markdown.

To aggregate across runs:
```bash
python aggregate.py logs/
```

## Docker

```bash
docker build -t cognitive-friction .
docker run -e OPENAI_API_KEY=sk-xxxx -v $(pwd)/logs:/app/logs cognitive-friction --config config.yaml
```

## Config files

- `archetypes.yaml` - required epistemic roles
- `agents_board.yaml` - board members that propose agent panels
- `meta_agent.yaml` - oversight agent, monitors debate health
- `user_agents.yaml` - your custom starting panel
- `run_config.yaml` - main config (premise, iterations, etc)

## How it works

1. Board members propose critique panels based on the premise
2. User-defined agents merged in, archetype gaps filled automatically
3. Multi-round debate: critique -> user Q&A -> crossfire -> synthesis
4. Meta-agent checks convergence, halts when exhausted
5. Everything logged, optionally aggregated across runs

## Known limitations

- Sequential agent calls (no parallel yet, keeping it simple for now)
- OpenAI only, multi-model support planned
- No framework deps (no langchain/crewai), just raw openai sdk
- Aggregation clustering is basic, needs work

## TODO

- parallel agent calls
- multi-provider support
- better risk clustering in aggregation
- web UI for inspecting runs (maybe)

.PHONY: setup test test-ui test-slow lint schema demo eval eval-baseline eval-gate eval-smoke

setup:  ## Python deps, renderer deps and the headless browser Revideo renders with
	uv sync --extra dev $(EXTRAS)
	uv run playwright install chromium
	uv run python -c "import importlib.util, subprocess, sys; importlib.util.find_spec('copilot') and subprocess.run([sys.executable, '-m', 'copilot', 'download-runtime'], check=True)"
	npm ci
	npx puppeteer browsers install chrome-headless-shell

test:
	uv run --all-extras pytest --cov --cov-report=term-missing --cov-fail-under=85
	npm test -w renderer
	npm test -w ui

test-ui:  ## studio end to end + accessibility (Playwright + axe) against the real server
	npm run build -w ui
	npm run test:e2e -w ui

test-slow:  ## real Kokoro + real render
	uv run pytest -m slow

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	npx -w renderer tsc --noEmit
	npm run build -w ui

schema:  ## regenerate renderer/src/spec.schema.json from the Pydantic models
	uv run python -m reelhive.schemas.scene_spec
	uv run python scripts/generate_ui.py

demo:
	uv run reelhive run examples/briefs/low.yaml

eval:  ## compare providers from config.yaml or set PROVIDERS=claude,bedrock and JUDGE=copilot
	uv run reelhive eval $(if $(PROVIDERS),--providers $(PROVIDERS)) $(if $(JUDGE),--judge $(JUDGE)) --set core

COPILOT_EVAL = uv run --frozen --extra copilot reelhive eval --config evals/copilot.yaml --providers copilot --judge copilot
COPILOT_BASELINE = evals/baselines/copilot-core.json

eval-baseline:  ## record a reviewed Copilot baseline
	$(COPILOT_EVAL) --set core --save-baseline $(COPILOT_BASELINE)

eval-gate:  ## compare the core set with the checked-in Copilot baseline
	$(COPILOT_EVAL) --set core --baseline $(COPILOT_BASELINE)

eval-smoke:  ## run the five-brief Copilot evaluation
	$(COPILOT_EVAL) --set smoke

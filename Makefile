.PHONY: dev run check bootstrap dev-deps lint test test-contract eval spec-lint coverage sbom web-install web-i18n-check web-lint web-typecheck web-test web-build web-start clean

PYTHON ?= python3
NPM ?= npm
WEB := apps/web

# Default application: dependency-free Python runtime + SQLite, bound to loopback.
dev run:
	PYTHONPATH=runtime $(PYTHON) -m maintain_os

bootstrap:
	$(PYTHON) --version
	PYTHONPATH=runtime $(PYTHON) -m maintain_os --check --db ./data/maintain-os.sqlite3

dev-deps:
	$(PYTHON) -m pip install -r requirements-dev.txt

check: lint test test-contract eval spec-lint coverage

lint:
	$(PYTHON) -m compileall -q runtime tools
	@if command -v node >/dev/null 2>&1; then node --check runtime/maintain_os/static/app.js; else echo "Node.js not installed; skipping browser JS syntax check"; fi

test:
	PYTHONPATH=runtime $(PYTHON) -m unittest discover -s runtime/tests -v

test-contract:
	$(PYTHON) tools/contract_check.py

eval:
	PYTHONPATH=runtime $(PYTHON) -m unittest runtime.tests.test_runtime.RuntimeTestCase.test_agent_run_creates_human_approval_draft_only runtime.tests.test_runtime.RuntimeTestCase.test_agent_does_not_execute_ot_or_r4_actions -v

spec-lint:
	$(PYTHON) tools/spec_lint.py

coverage:
	$(PYTHON) tools/spec_lint.py --coverage

sbom:
	$(PYTHON) tools/generate_sbom.py

# Optional legacy Next.js vertical slice. The default local product no longer needs it.
web-install:
	cd $(WEB) && $(NPM) install
web-i18n-check:
	cd $(WEB) && $(NPM) run i18n:check
web-lint:
	cd $(WEB) && $(NPM) run lint
web-typecheck:
	cd $(WEB) && $(NPM) run typecheck
web-test:
	cd $(WEB) && $(NPM) run test
web-build:
	cd $(WEB) && $(NPM) run build
web-start:
	cd $(WEB) && $(NPM) run start

clean:
	rm -rf runtime/maintain_os/__pycache__ runtime/tests/__pycache__ tools/__pycache__ $(WEB)/.next $(WEB)/node_modules $(WEB)/coverage

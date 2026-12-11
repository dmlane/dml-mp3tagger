SHELL := bash

UV          ?= uv
RUFF        ?= $(UV) run ruff
PYTEST      ?= $(UV) run pytest
MYPY        ?= $(UV) run mypy
PREK        ?= $(UV) run prek
FMT_PATHS   ?= src tests
PYTEST_ARGS ?= -q

C_RESET=\033[0m
C_HEAD=\033[1;36m
C_OK=\033[1;32m

define section
echo -e "$(C_HEAD)\n==> $(1)$(C_RESET)"
endef

.PHONY: help
help: ## Show this help
	@awk 'BEGIN{FS=":.*##"; printf "\nTargets:\n"} /^[a-zA-Z0-9_.-]+:.*##/{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

.PHONY: format
format: ## Auto-format with Ruff and sort imports (writes changes)
	@$(call section,Formatting with Ruff)
	@$(RUFF) format $(FMT_PATHS)
	@$(RUFF) check --select I --fix $(FMT_PATHS)

.PHONY: format-check
format-check: ## Verify Ruff formatting & import order (no writes)
	@$(call section,Checking formatting with Ruff)
	@$(RUFF) format --check $(FMT_PATHS)
	@$(RUFF) check --no-fix --select I $(FMT_PATHS)

.PHONY: lint
lint: ## Lint with Ruff (no writes)
	@$(call section,Linting with Ruff)
	@$(RUFF) check --no-fix .

.PHONY: typecheck
typecheck: ## Type-check with mypy
	@$(call section,Type checking with mypy)
	@$(MYPY) $(FMT_PATHS)

.PHONY: test
test: ## Run tests
	@$(call section,Running tests)
	@echo "Command: $(PYTEST) $(PYTEST_ARGS)"
	@start=$$(date +%s) && \
	$(PYTEST) $(PYTEST_ARGS) && \
	dur=$$(( $$(date +%s) - $$start )) && \
	printf "$(C_OK)✓ Tests passed in %02d:%02d$(C_RESET)\n" $$((dur/60)) $$((dur%60))

.PHONY: sync
sync: ## Sync the local environment, creating uv.lock on first use
	$(UV) sync $(if $(wildcard uv.lock),--locked)

.PHONY: hooks
hooks: ## Install the prek Git hook
	$(PREK) install

.PHONY: check
check: format-check lint typecheck test ## Run local checks

.PHONY: build
build: ## Build the wheel and source distribution
	$(UV) build

.PHONY: version
version: ## Show current version
	@$(UV) version

.PHONY: bump
bump: ## Set the release month and increment the build number
	@set -e; \
	current=$$($(UV) version --short); \
	case "$$current" in \
		0.0.0|0.1.0) build=999 ;; \
		*) if [[ "$$current" =~ ^[0-9]{4}\.(0?[1-9]|1[0-2])\.([0-9]+)$$ ]]; then \
			build="$${BASH_REMATCH[2]}"; \
		else \
			printf 'Expected YYYY.MM.BUILD, got %s\n' "$$current" >&2; \
			exit 1; \
		fi ;; \
	esac; \
	release_month=$$(date +%Y.%m); \
	year=$${release_month%.*}; month=$${release_month##*.}; \
	$(UV) version --frozen "$$year.$$((10#$$month)).$$((10#$$build + 1))"

.PHONY: release
release: ## Check, bump, commit, and push a tag to build on GitHub
	@test "$$(git branch --show-current)" = main || { echo "Release from main." >&2; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "Commit or stash local changes before releasing." >&2; exit 1; }
	@git ls-files --error-unmatch flake.lock uv.lock >/dev/null
	@$(UV) lock --check
	@git fetch origin main --tags
	@test "$$(git rev-parse HEAD)" = "$$(git rev-parse FETCH_HEAD)" || { echo "Sync main with origin/main before releasing." >&2; exit 1; }
	@$(MAKE) check
	@set -e; \
	$(MAKE) bump; \
	$(UV) lock; \
	tag="v$$($(UV) version --short)"; \
	if git show-ref --verify --quiet "refs/tags/$$tag"; then \
		echo "Tag $$tag already exists." >&2; exit 1; \
	fi; \
	git add -- pyproject.toml uv.lock; \
	git commit -m "Release $$tag"; \
	git tag -a "$$tag" -m "Release $$tag"; \
	git push --atomic origin refs/heads/main "refs/tags/$$tag"

# ==============================================================================
# Maharashtra Public Health Observatory (MPHO) Developer Tasks
# ==============================================================================

.PHONY: help setup clean verify test

help:
	@echo "Available commands:"
	@echo "  setup    - Initialize the environment (.env) if not exists"
	@echo "  clean    - Remove temporary files, caches, and build artifacts"
	@echo "  verify   - Verify that all core project directories are initialized"
	@echo "  test     - Run placeholder unit/integration tests (future phase)"

setup:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created local .env file. Please configure variables."; \
	else \
		echo ".env already exists."; \
	fi

clean:
	@echo "Cleaning up temporary files and caches..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "Cleanup completed."

verify:
	@echo "Verifying project directory structure..."
	@errors=0; \
	for dir in docs scripts docker/dev docker/prod database backend/alembic backend/app backend/tests frontend/public frontend/src frontend/tests tests; do \
		if [ ! -d $$dir ]; then \
			echo "[-] Missing directory: $$dir"; \
			errors=$$((errors+1)); \
		else \
			echo "[+] Directory exists:  $$dir"; \
		fi \
	done; \
	if [ $$errors -ne 0 ]; then \
		echo "Verification failed: $$errors missing directories."; \
		exit 1; \
	fi; \
	echo "All core directories initialized successfully."

test:
	@echo "Testing integration placeholder..."
	@echo "Pytest not yet configured in this step. Please refer to Phase 2."

.PHONY: help install update test test-unit test-integration clean verify

# Default install location (can be overridden)
INSTALL_DIR ?= $(HOME)/bin/pr-review-tool

help:
	@echo "PR Review Order Tool - Makefile Commands"
	@echo "========================================"
	@echo ""
	@echo "Available commands:"
	@echo "  make install        - Install tool globally to $(INSTALL_DIR)"
	@echo "  make update         - Update already installed tool"
	@echo "  make test           - Run all tests"
	@echo "  make test-unit      - Run only unit tests"
	@echo "  make test-integration - Run only integration tests"
	@echo "  make verify         - Verify tool works in current directory"
	@echo "  make clean          - Remove Python cache files"
	@echo ""
	@echo "Override install location:"
	@echo "  make install INSTALL_DIR=/custom/path"
	@echo ""

install:
	@echo "Installing pr-review-order to $(INSTALL_DIR)..."
	@mkdir -p $(INSTALL_DIR)
	@cp pr-review-order $(INSTALL_DIR)/
	@cp -r pr_review_tool $(INSTALL_DIR)/
	@chmod +x $(INSTALL_DIR)/pr-review-order
	@echo ""
	@echo "✓ Installation complete!"
	@echo ""
	@echo "Make sure $(INSTALL_DIR) is in your PATH:"
	@echo "  export PATH=\"$(INSTALL_DIR):\$$PATH\""
	@echo ""
	@echo "Add this line to your ~/.bashrc or ~/.zshrc to make it permanent."
	@echo ""

update:
	@if [ ! -d "$(INSTALL_DIR)" ]; then \
		echo "Error: $(INSTALL_DIR) does not exist."; \
		echo "Run 'make install' first to install the tool."; \
		exit 1; \
	fi
	@echo "Updating pr-review-order in $(INSTALL_DIR)..."
	@cp pr-review-order $(INSTALL_DIR)/
	@rm -rf $(INSTALL_DIR)/pr_review_tool
	@cp -r pr_review_tool $(INSTALL_DIR)/
	@chmod +x $(INSTALL_DIR)/pr-review-order
	@echo ""
	@echo "✓ Update complete!"
	@echo ""
	@echo "Version info:"
	@git log -1 --oneline 2>/dev/null || echo "Not a git repository"
	@echo ""

test:
	@echo "Running all tests..."
	@pytest tests/ -v

test-unit:
	@echo "Running unit tests..."
	@pytest tests/unit/ -v

test-integration:
	@echo "Running integration tests..."
	@pytest tests/integration/ -v

verify:
	@echo "Verifying tool in current directory..."
	@./pr-review-order --help

clean:
	@echo "Cleaning up Python cache files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@echo "✓ Clean complete!"

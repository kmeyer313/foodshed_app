# This Makefile assumes macOS / Linux and a venv folder in the project root.

# Makefile for Foodshed Farm Totals by County app

PYTHON := python3
VENV_DIR := venv
VENV_BIN := $(VENV_DIR)/bin
PIP := $(VENV_BIN)/pip
STREAMLIT := $(VENV_BIN)/streamlit

.DEFAULT_GOAL := help

.PHONY: help
help:
	@echo "Foodshed App Makefile commands:"
	@echo "  make init       - Create virtualenv and install dependencies"
	@echo "  make run        - Run the Streamlit app"
	@echo "  make test       - Placeholder for tests (no-op for now)"
	@echo "  make clean      - Remove virtualenv and temporary files"

$(VENV_DIR):
	$(PYTHON) -m venv $(VENV_DIR)

.PHONY: init
init: $(VENV_DIR)
	@echo "Activating venv and installing requirements..."
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "Done. Activate with: source venv/bin/activate"

.PHONY: run
run:
	@echo "Starting Streamlit app..."
	$(STREAMLIT) run app.py

.PHONY: test
test:
	@echo "No automated tests defined yet. Please add tests here later."

.PHONY: clean
clean:
	@echo "Removing virtualenv and temporary files..."
	rm -rf $(VENV_DIR)
	find . -name "__pycache__" -type d -exec rm -rf {} +
	find . -name "*.pyc" -delete
	@echo "Clean complete."

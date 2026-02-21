"""Pytest configuration and shared fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def tests_dir():
    """Return the tests directory path."""
    return Path(__file__).parent


@pytest.fixture
def project_root(tests_dir):
    """Return the project root directory path."""
    return tests_dir.parent


@pytest.fixture
def integration_fixtures_dir(tests_dir):
    """Return the integration fixtures directory path."""
    return tests_dir / "integration" / "fixtures" / "full_workflow"

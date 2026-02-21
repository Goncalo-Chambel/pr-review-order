# Test Suite for PR Review Order Tool

Comprehensive test suite with clear separation between unit and integration tests.

## Structure

```
tests/
├── unit/                          # Unit tests (fast, isolated)
│   ├── test_models.py            # Data model tests
│   ├── test_formatters.py        # Output formatter tests
│   └── test_analyzers.py         # Language analyzer tests
│
├── integration/                   # Integration tests (end-to-end)
│   ├── fixtures/
│   │   └── full_workflow/        # Complete test scenario
│   │       ├── dummy_pr1/        # Orchestrator pattern
│   │       └── dummy_pr2/        # Layered architecture with tests
│   └── test_full_workflow.py     # Full workflow tests
│
├── conftest.py                    # Pytest configuration
└── README.md                      # This file
```

## Running Tests

### All Tests
```bash
pytest tests/
```

### Unit Tests Only (Fast)
```bash
pytest tests/unit/
```

### Integration Tests Only
```bash
pytest tests/integration/
```

### Specific Test File
```bash
pytest tests/unit/test_models.py
pytest tests/integration/test_full_workflow.py
```

### With Verbose Output
```bash
pytest tests/ -v
```

### With Coverage
```bash
pytest tests/ --cov=pr_review_tool --cov-report=html
```

## Test Categories

### Unit Tests (`tests/unit/`)

Fast, isolated tests for individual components:

**test_models.py** (19 tests)
- Dependency creation and hashing
- FileNode with dependencies and reasoning
- ReviewOrder with multiple groups
- All data model edge cases

**test_formatters.py** (8 tests)
- Console formatter (with/without details, multiple groups)
- Markdown formatter (basic, empty, multiple groups)
- Formatter integration (order preservation, completeness)

**test_analyzers.py** (13 tests)
- Import extraction (simple, relative, multiple)
- File type classification (test, utility, core, config, etc.)
- Import details capture
- Test target identification
- Module path mapping

### Integration Tests (`tests/integration/`)

End-to-end workflow tests using real fixtures:

**test_full_workflow.py** (13 tests)
- Complete PR review order generation
- Dependency detection across files
- Topological ordering correctness
- File type classification in context
- Reasoning generation
- Formatter output validation
- Edge cases (empty set, single file, etc.)

## Test Fixtures

### full_workflow Fixture

A complete integration test scenario with two related PR directories:

**dummy_pr1/** - Orchestrator pattern
```
module_a.py              # Root module (no dependencies)
├── module_b.py          # Imports module_a
├── module_c.py          # Imports module_a
├── module_d.py          # Imports module_a
└── main_orchestrator.py # Imports b, c, d
```

Expected order: `module_a → {b,c,d} → orchestrator`

**dummy_pr2/** - Layered architecture with tests
```
utils.py                 # Utility functions
└── core.py              # Uses utils
    └── feature.py       # Uses core
        ├── main.py      # Uses feature
        └── test_feature.py # Tests feature
```

Expected order: `utils → core → feature → main → test`

## Adding New Test Cases

### For Unit Tests

Add test methods to existing files or create new test files in `tests/unit/`:

```python
# tests/unit/test_my_component.py
import pytest
from pr_review_tool.my_component import MyComponent

class TestMyComponent:
    def test_basic_functionality(self):
        component = MyComponent()
        result = component.do_something()
        assert result == expected_value
```

### For Integration Tests

#### Option 1: Extend Existing Fixture

Add new files to `tests/integration/fixtures/full_workflow/`:

```bash
mkdir tests/integration/fixtures/full_workflow/dummy_pr3
# Add your Python files
```

Then add tests in `test_full_workflow.py`:

```python
def test_dummy_pr3_ordering(self, fixtures_dir):
    files = {"dummy_pr3/file1.py", "dummy_pr3/file2.py"}
    analyzer = PythonAnalyzer(fixtures_dir)
    graph = DependencyGraph(files, analyzer)
    review_order = graph.compute_review_order()
    # Your assertions
```

#### Option 2: Create New Integration Fixture

For completely different scenarios:

```bash
mkdir -p tests/integration/fixtures/my_scenario
# Add your fixture files
```

Create new test file:

```python
# tests/integration/test_my_scenario.py
@pytest.fixture
def my_fixtures_dir():
    return Path(__file__).parent / "fixtures" / "my_scenario"

class TestMyScenario:
    def test_my_case(self, my_fixtures_dir):
        # Your test
```

## Test Patterns

### Unit Test Pattern
```python
class TestComponent:
    @pytest.fixture
    def component(self):
        """Create test instance."""
        return Component()

    def test_specific_behavior(self, component):
        """Test one specific behavior."""
        result = component.method()
        assert result == expected
```

### Integration Test Pattern
```python
class TestWorkflow:
    def test_end_to_end(self, fixtures_dir):
        """Test complete workflow."""
        # Setup
        files = {"file1.py", "file2.py"}
        analyzer = PythonAnalyzer(fixtures_dir)

        # Execute
        graph = DependencyGraph(files, analyzer)
        order = graph.compute_review_order()

        # Verify
        assert len(order.ordered_files) == 2
        # More assertions
```

## Test Statistics

- **Total tests**: 46
- **Unit tests**: 33 (72%)
- **Integration tests**: 13 (28%)
- **Execution time**: < 0.15 seconds
- **Test files**: 4

## Benefits of This Organization

### Clear Separation
- **Unit tests**: Fast, focused, isolated
- **Integration tests**: Realistic, end-to-end validation

### Easy to Run Subsets
```bash
# Run only fast unit tests during development
pytest tests/unit/

# Run integration tests before committing
pytest tests/integration/
```

### Easy to Extend
- Add unit tests for new components in `tests/unit/`
- Add integration scenarios in `tests/integration/`
- Clear boundaries between test types

### Better Performance
- Unit tests run in ~0.05s
- Integration tests run in ~0.10s
- Can run unit tests frequently, integration less often

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - run: pip install pytest
      - run: pytest tests/unit/ -v

  integration-tests:
    runs-on: ubuntu-latest
    needs: unit-tests
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - run: pip install pytest
      - run: pytest tests/integration/ -v
```

## Debugging Tests

### Verbose Output
```bash
pytest tests/ -vv
```

### Stop at First Failure
```bash
pytest tests/ -x
```

### Run Last Failed
```bash
pytest tests/ --lf
```

### Show Print Statements
```bash
pytest tests/ -s
```

### Run Specific Test
```bash
pytest tests/unit/test_models.py::TestDependency::test_dependency_creation
```

## Coverage

```bash
# Generate coverage report
pip install pytest-cov
pytest tests/ --cov=pr_review_tool --cov-report=html

# View report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

## Best Practices

### ✅ Do
- Keep unit tests fast and isolated
- Use fixtures for common setup
- Test one thing per test method
- Use descriptive test names
- Add docstrings explaining what's tested

### ❌ Don't
- Don't mix unit and integration tests
- Don't make tests depend on each other
- Don't test implementation details
- Don't use magic numbers without explanation
- Don't skip tests without good reason

## Quick Reference

```bash
# All tests
pytest tests/

# Just unit tests (fast)
pytest tests/unit/

# Just integration tests
pytest tests/integration/

# With coverage
pytest tests/ --cov=pr_review_tool

# Verbose
pytest tests/ -v

# Stop on first failure
pytest tests/ -x
```

## Need Help?

- See test code for examples
- Check `conftest.py` for available fixtures
- Look at existing tests for patterns
- All tests have docstrings explaining what they test

Happy testing! 🧪

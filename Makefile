.PHONY: install lint type test data run app docs clean check-private

Q ?= 2025Q4

install:
	python -m pip install -e ".[dev,app,report,pdf]"

lint:
	ruff check src tests
	ruff format --check src tests

type:
	mypy

test:
	pytest -m "not network"

data:
	s2 fetch-cas --line ppauto

run:
	s2 run --closing $(Q)

app:
	streamlit run app/streamlit_app.py

docs:
	mkdocs serve

clean:
	rm -rf outputs logs .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage

check-private:
	@if git ls-files --error-unmatch private >/dev/null 2>&1; then \
		echo "ERREUR : des fichiers de private/ sont suivis par git"; exit 1; \
	else echo "OK : private/ n'est pas publié"; fi

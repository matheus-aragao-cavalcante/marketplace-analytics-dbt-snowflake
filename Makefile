.PHONY: setup generate build kpis assets all parse-snowflake semantic-view clean

PYTHON ?= python
DBT ?= dbt

setup:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

generate:
	$(PYTHON) data_gen/generate.py --seed 42 --output-dir seeds

build:
	$(DBT) build --profiles-dir . --target duckdb

kpis:
	$(PYTHON) scripts/kpis.py --warehouse marketplace.duckdb --output docs/kpis.json

assets:
	$(PYTHON) scripts/render_readme_assets.py --kpis docs/kpis.json --output-dir docs/assets

parse-snowflake: generate
	SNOWFLAKE_ACCOUNT=ci_account \
	SNOWFLAKE_USER=ci_user \
	SNOWFLAKE_PASSWORD=ci_password \
	$(DBT) parse --profiles-dir . --target snowflake --no-partial-parse --show-all-deprecations --warn-error-options '{"error": ["Deprecations"]}'

semantic-view:
	$(DBT) run-operation create_semantic_view --profiles-dir . --target duckdb

all: generate build kpis assets

clean:
	rm -rf target logs dbt_packages marketplace.duckdb marketplace.duckdb.wal seeds/*.csv

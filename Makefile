.PHONY: build verify integration integration-postgres integration-components
build:
	python3 scripts/build.py
verify:
	python3 scripts/build.py --check
	python3 -m unittest discover -s tests
	node --check assets/course.js
	node --test tests/progress.test.cjs
integration: integration-postgres integration-components
integration-postgres:
	python3 labs/postgres.py all
	python3 labs/service.py all
integration-components:
	python3 labs/components.py proxy
	python3 labs/components.py etcd
	python3 labs/components.py redis
	python3 labs/components.py broker

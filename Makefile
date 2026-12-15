.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara826 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara826 demo

grafico:
	./bin/ara826 grafico > assets/grafico.svg

serve:
	./bin/ara826 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara826 grafico > /tmp/ara826-grafico-check.svg
	diff assets/grafico.svg /tmp/ara826-grafico-check.svg
	./bin/ara826 demo > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +

.PHONY: test collect analyze analyze-batch diff

test:
	python3 -m unittest discover -s tests -v

collect:
	python3 -m src.run_collect --keyword "$${KEYWORD:-AI Agent}" --pages "$${PAGES:-1}"

analyze:
	python3 -m src.run_analyze --input "$${INPUT:-data/raw/jobs.jsonl}"

analyze-batch:
	python3 -m src.run_analyze --input "$${INPUT}"

diff:
	python3 -m src.run_diff --previous "$${PREVIOUS}" --current "$${CURRENT}" --output "$${OUTPUT:-reports/diff.md}"

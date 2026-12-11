.PHONY: test demo install

test:
	PYTHONPATH=src python3 -m unittest discover -s src/ai_adr_reviewer/tests -v

demo:
	PYTHONPATH=src python3 -m ai_adr_reviewer.cli --adr examples/sample-adr.md --diff examples/sample-pr.diff --mode mock

install:
	pip install -e .

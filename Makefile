.PHONY: install install-termux run test clean

install:
	python3 -m pip install -r requirements.txt

install-termux:
	bash scripts/bootstrap_termux.sh

install-ubuntu:
	bash scripts/bootstrap_ubuntu.sh

test-syntax:
	python3 -m compileall src run.py

run:
	@echo "Usage: make run VIDEO=/path/to/source.mp4"
	@test -n "$(VIDEO)" || (echo "VIDEO= required"; exit 1)
	python3 run.py "$(VIDEO)"

clean:
	rm -rf output/frames output/keyframes output/analysis \
	       output/storyboard output/prompts output/reports \
	       output/logs output/cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

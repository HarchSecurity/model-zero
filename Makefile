
.PHONY: install lint test train eval-leak

install:
	pip install -e ".[training]"

lint:
	ruff check .

test:
	pytest -q

train:
	python training/train_qlora.py --config configs/zero_v01_qlora.yaml

eval-leak:
	python evals/leak_suite.py --threshold 0.0

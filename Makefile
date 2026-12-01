.PHONY: dev test generate browser
dev:
	pnpm --dir client run dev
test:
	uv run --project server python -m unittest discover -s contract-tests -v
generate:
	python protocol/generate.py
browser:
	playwright-cli open http://127.0.0.1:8000 --browser=chrome
	playwright-cli resize 1100 1120
	playwright-cli run-code --filename=contract-tests/browser.cjs
	playwright-cli screenshot --filename=docs/evidence/phase0/fake-turn.png
	playwright-cli close

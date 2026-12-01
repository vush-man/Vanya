.PHONY: dev test generate browser
dev:
	pnpm --dir client run dev
test:
	python -m unittest discover -s contract-tests -v
generate:
	python protocol/generate.py
browser:
	playwright-cli open http://127.0.0.1:8000 --browser=chrome
	playwright-cli resize 1100 1120
	playwright-cli run-code --filename=contract-tests/browser.cjs
	playwright-cli screenshot --filename=docs/evidence/phase1/chat.png
	playwright-cli close

.PHONY: avatar-test
avatar-test:
	playwright-cli open http://127.0.0.1:8000 --browser=chrome
	playwright-cli run-code --filename=contract-tests/avatar-browser.cjs
	playwright-cli close

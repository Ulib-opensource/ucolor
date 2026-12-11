.PHONY: test lint check

PHP_CMD ?= php

lint:
	@$(PHP_CMD) -l autoload.php
	@find src tests -name '*.php' -exec $(PHP_CMD) -l {} \;

test:
	$(PHP_CMD) tests/run.php

check: lint test

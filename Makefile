TESTS ?=

.PHONY: test up down build

test:
	docker compose run --rm --build tests pytest $(TESTS)

up:
	docker compose up --build app

down:
	docker compose down -v

build:
	docker compose build

.PHONY: dev build up down logs test clean

dev:
	docker compose up --build

build:
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

test:
	python3 -m compileall backend/app

clean:
	rm -rf data/jobs/*


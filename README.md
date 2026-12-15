# Сэндбокс для запуска Python-кода ИИ-агентов

Сервис нужен для запуска Python-скриптов, которые генерируют ИИ-агенты. Агент отправляет код через API и получает вывод, статус и ID запуска. Каждый скрипт выполняется в отдельном контейнере Docker с ограничениями по времени и памяти.

Дмитрий Шабшай. Проект выполняю самостоятельно. Отвечаю за все требования, задачи и риски проекта.

В репозитории есть код сервиса, документация, тесты, настройки CI/CD и инструкция по запуску.

## КТ-1

Первый сценарий показывает, как остановить зациклившуюся программу и запустить исправленный код. Во втором сценарии программа завершается с ошибкой Python. В обоих случаях разработчик может сверить ответ сервиса с записью в журнале.

- [Отчёт КТ-1](KT1.pdf)
- [Паспорт проекта и бизнес-требования](docs/product/brief.md)
- [User Story Map](docs/requirements/usm.md)
- [Карта в формате SVG](docs/requirements/usm.svg)
- [User Stories и критерии приёмки](docs/requirements/stories.md)
- [Нефункциональные требования](docs/requirements/nfr.md)
- [План работ](docs/plan/backlog.md)

## КТ-2

Можно выбрать профиль с лимитами времени и памяти, запустить программу и найти результат в журнале по ID.

- [Отчёт КТ-2](KT2.pdf)
- [Схемы сервисов](docs/architecture/architecture.md)
- [ADR-001. Устройство API](docs/adr/ADR-001.md)
- [ADR-002. Хранение журнала](docs/adr/ADR-002.md)
- [ADR-003. Запуск в контейнере](docs/adr/ADR-003.md)
- [Описание API и примеры](docs/api/contract.md)
- [OpenAPI](api/openapi.json)
- [Скрипт демонстрации двух сценариев](api/demo.py)
- [Связь требований с тестами](docs/requirements/traceability.md)
- [Результаты тестов, покрытие и план поставки](docs/quality/baseline.md)
- [Изменения после КТ-1](CHANGELOG.md)

## КТ-3

Пока один скрипт выполняется, второй запрос получает HTTP 429. Если программа превышает лимит памяти, сервис возвращает `memory_limit` и снова принимает запросы.

- [Отчёт КТ-3](KT3.pdf)
- [Программа и методика испытаний](docs/acceptance/psi.md)
- [Результаты проверок и поставки](docs/quality/report.md)
- [Клиент для приёмки](api/acceptance.py)

Подключение агента пока не входит в MVP. Для проверки клиент отправляет готовые скрипты.

### Непрерывная интеграция

После успешных тестов GitHub Actions передаёт два образа на отдельную временную машину. Там проверяются контрольные суммы и запускаются сценарии приёмки. Для повторного прогона откройте Actions → AgentBox → Run workflow.

[Конфигурация](.github/workflows/ci.yml) · [Прогоны GitHub Actions](https://github.com/whyals/agentbox/actions/workflows/ci.yml)

### Локальный запуск

- **ОС:** Linux или macOS
- **Зависимости:** Python 3.11–3.12, Docker Engine с поддержкой Linux-контейнеров и Docker Compose v2
- **Свободный порт:** `18084`
- **Тестовый стенд:** 4 ядра CPU и 6 ГБ оперативной памяти

Запускайте сервис на изолированном учебном стенде с доверенными примерами. API управляет Docker через привилегированный сокет. Не публикуйте его в интернете и не передавайте сокет контейнеру с пользовательской программой.

Из корня проекта один раз создайте локальный ключ. Команда сохраняет существующий .env.

```sh
test -f .env || (umask 077; python3 -c 'import secrets; print("API_KEY="+secrets.token_hex(24))' > .env)
```

Сборка и запуск выполняются одной командой. Если Compose установлен отдельно, используйте `docker-compose` вместо `docker compose` во всех командах.

```sh
docker compose --profile build build runner api && docker compose up -d --wait api
```

Проверить сервис и посмотреть журнал можно так.

```sh
curl -sS http://127.0.0.1:18084/health
python3 api/demo.py
docker compose exec -T api cat /data/audit.jsonl
```

Клиент прочитает ключ из .env. Первый цикл завершится по тайм-ауту, исправленная программа выведет 0, а деление на ноль вернёт ошибку Python. Последний запрос проверяет превышение лимита профиля и должен получить HTTP 422. У трёх запусков будут разные ID. Найдите их в журнале.

Остановка с сохранением тома журнала — `docker compose down`.

### Тесты

Нужны работающий Docker, предварительно собранный образ исполнителя и Python на хосте. Тесты создают временные журналы и не используют рабочий ключ.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff format --check src tests api bootstrap.py docs/architecture
ruff check src tests api bootstrap.py docs/architecture
mypy
python -m pytest -q --cov=src --cov-report=term-missing
```

## Контрольные точки

| КТ | Тег | SHA | Материалы |
|---|---|---|---|
| КТ-1 | [`cp1`](https://github.com/whyals/agentbox/tree/cp1) | [`09cdd4c`](https://github.com/whyals/agentbox/commit/09cdd4c0d505d4117922ecc1ed795abf4d9316e9) | [Требования и сценарии](#кт-1) · [Самопроверка](https://github.com/whyals/agentbox/pull/1) |
| КТ-2 | [`cp2`](https://github.com/whyals/agentbox/tree/cp2) | [`d053acf`](https://github.com/whyals/agentbox/commit/d053acf1773879688912ad2f96d9d65ee943a4d6) | [Архитектура и API](#кт-2) · [CI](https://github.com/whyals/agentbox/actions/runs/49440597760) · [Самопроверка](https://github.com/whyals/agentbox/pull/2) |
| КТ-3 | `cp3` | — | [Тесты и автоматическая поставка](#кт-3) |
| КТ-4 | — | — | — |

ИИ помогал проектировать сервис, писать и дорабатывать модули API и запуска кода в Docker, готовить тесты, проверять результаты, оформлять и форматировать отчёты.

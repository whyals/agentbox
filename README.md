# Сэндбокс для запуска Python-кода ИИ-агентов

ИИ-агент отправляет Python-скрипт через API. Сервис запускает его в отдельном контейнере Docker без доступа к рабочим папкам разработчика. Если скрипт зациклится, агент получит `timeout` и сможет отправить исправленный код. Обе попытки можно найти в журнале по ID.

Автор проекта — Дмитрий Шабшай.

## Вклад в проект

| Артефакт | Ответственность | Проверка | Вклад |
|---|---|---|---|
| [Требования](docs/requirements/stories.md) | Сценарии MVP | [Критерии приёмки](docs/requirements/traceability.md) | Выбор профилей и правил обработки ошибок |
| [Сервис](src/) | API, контейнеры и журнал | [Тесты](tests/) | Ограничение времени и памяти, сохранение результатов |
| [CI/CD](.github/workflows/ci.yml) | Сборка и развёртывание | [Результаты проверки](docs/acceptance/psi.md) | Проверки API, восстановления и отката |
| [Документация](docs/) | Инструкции и демонстрация | [Журнал проверок](docs/quality/rc/deploy.txt) | Сценарий запуска и сверка результатов |

## КТ-1

В первом сценарии агент исправляет зависший цикл, во втором получает ошибку деления на ноль. Для обоих сценариев определены ожидаемые ответы API и записи в журнале.

- [Отчёт КТ-1](KT1.pdf)
- [Паспорт проекта и бизнес-требования](docs/product/brief.md)
- [User Story Map](docs/requirements/usm.md)
- [Карта в формате SVG](docs/requirements/usm.svg)
- [User Stories и критерии приёмки](docs/requirements/stories.md)
- [Связь целей, историй и проверок](docs/requirements/stories.md#связь-целей-историй-и-проверок)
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
- [ПСИ](https://github.com/whyals/agentbox/blob/cp3/docs/acceptance/psi.md)
- [Отчёт о качестве](https://github.com/whyals/agentbox/blob/cp3/docs/quality/report.md)
- [Скрипт проверки API](api/acceptance.py)

Подключение агента пока не входит в MVP. Для проверки клиент отправляет готовые скрипты.

## КТ-4

В версии 0.4.0 проверены резервное копирование журнала, восстановление данных в пустом томе и откат на версию 0.3.0. После восстановления все 26 записей совпали с исходными.

- [Отчёт КТ-4](KT4.pdf)
- [ПСИ и результаты проверки](docs/acceptance/psi.md)
- [Отчёт о качестве](docs/quality/report.md)
- [Runbook](docs/operations/runbook.md)
- [Презентация](docs/defense/pitch.pdf)
- [Сценарий демонстрации](docs/defense/demo.md)

## CI/CD

После успешных тестов GitHub Actions передаёт два образа на отдельную временную машину. Там проверяются контрольные суммы, сценарии приёмки и восстановление журнала. Для повторного запуска откройте Actions → AgentBox → Run workflow.

[Конфигурация](.github/workflows/ci.yml) · [Прогоны GitHub Actions](https://github.com/whyals/agentbox/actions/workflows/ci.yml)

## Локальный запуск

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

## Тесты

Нужны работающий Docker, предварительно собранный образ для запуска кода и Python на хосте. Тесты создают временные журналы и не используют рабочий ключ.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff format --check src tests api bootstrap.py docs/architecture
ruff check src tests api bootstrap.py docs/architecture
mypy
python -m pytest -q --cov --cov-report=term-missing --cov-fail-under=70
python -m coverage report --include='src/service.py,src/domain.py' --fail-under=80
```

## Контрольные точки

| КТ | Тег | SHA | Материалы |
|---|---|---|---|
| КТ-1 | [`cp1-r2`](https://github.com/whyals/agentbox/tree/cp1-r2) | [`eaa866b`](https://github.com/whyals/agentbox/commit/eaa866bf058132b63133a4d081697eece52651b3) | [Отчёт](KT1.pdf) · [Требования и сценарии](#кт-1) |
| КТ-2 | [`cp2`](https://github.com/whyals/agentbox/tree/cp2) | [`d053acf`](https://github.com/whyals/agentbox/commit/d053acf1773879688912ad2f96d9d65ee943a4d6) | [Архитектура и API](#кт-2) · [CI](https://github.com/whyals/agentbox/actions/runs/49440597760) |
| КТ-3 | [`cp3`](https://github.com/whyals/agentbox/tree/cp3) | [`2dac89e`](https://github.com/whyals/agentbox/commit/2dac89ed3941c4ab6986e3d63e449dcec8ce79c3) | [MVP и CI/CD](#кт-3) · [CI](https://github.com/whyals/agentbox/actions/runs/49465409585) |
| КТ-4 | [`cp4`](https://github.com/whyals/agentbox/tree/cp4) | [`be438bb`](https://github.com/whyals/agentbox/commit/be438bb52730f8ceef16c974284b48387f12a850) | [Версия 0.4.0](#кт-4) · [CI](https://github.com/whyals/agentbox/actions/runs/49569940457) |

При разработке проекта использовался ИИ для помощи в проектировании, реализации отдельных модулей, тестировании и подготовке документации.

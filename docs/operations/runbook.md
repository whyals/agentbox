# Runbook

КТ-4 · 0.4.0 · [Результаты проверки](../quality/rc/deploy.txt)

## Требования к окружению

Один процесс API принимает запросы на 127.0.0.1. Для каждого скрипта Docker создаёт отдельный контейнер. Только API получает сокет Docker. Доступ к нему даёт широкие права на машине, поэтому запускайте сервис на отдельной машине и используйте только доверенные учебные примеры. Не открывайте порт во внешнюю сеть.

Используйте Linux или macOS, Python 3.11–3.12 и Docker с Compose v2. Для тестирования использовались 4 ядра и 6 ГБ оперативной памяти. При отдельной установке Compose замените `docker compose` на `docker-compose`. Все команды выполняйте из корня проекта в одном терминале.

## Установка и запуск

Создайте ключ по [README](../../README.md#локальный-запуск). Храните его только в локальном .env с правами 600. Для смены ключа замените значение API_KEY, обновите его у клиента и пересоздайте API. Не прикладывайте .env и полный вывод docker inspect к отчёту.

```sh
export API_PORT=18084
export API_IMAGE=agentbox-api:0.4.0 RUNNER_IMAGE=agentbox-runner:0.4.0
docker compose --profile build build runner api
docker compose up -d --wait --no-build api
curl -fsS "http://127.0.0.1:$API_PORT/health"
python3 api/demo.py
```

Ожидаются HTTP 200 и три разных ID со статусами `timeout`, `ok`, `error`. Последний запрос с недопустимым лимитом получает 422. Остановка с сохранением данных выполняется командой `docker compose down`. Для запуска уже собранной версии повторите команду up.

## Логи и диагностика

```sh
docker compose ps
docker compose logs --tail 30 api
docker compose exec -T api tail -5 /data/audit.jsonl
docker compose exec -T api python -c 'import json,collections; r=[json.loads(s) for s in open("/data/audit.jsonl")]; print(len(r),collections.Counter(x["status"] for x in r),max((x["duration_ms"] for x in r),default=0))'
```

Последняя команда выводит число запусков, количество запусков по статусам и максимальную длительность в миллисекундах. Сопоставьте ID из ответа со строкой JSON. Отклонённые запросы видны в HTTP-логах, в журнал запусков они не попадают.

1. Если /health отвечает 503, проверьте `docker info`, затем `docker compose exec -T api docker version`. Убедитесь, что Docker запущен и сокет подключён к API. После исправления повторите up и проверку готовности. Не расширяйте права на сокет для всех пользователей.
2. Если запуск получил `timeout`, найдите ID в журнале, проверьте профиль и условие выхода из цикла. Исправьте код и повторите запрос. Для `strict` предел составляет 3 с и 128 МБ, для `standard` 10 с и 256 МБ. Общие лимиты составляют 0,5 ядра, 16 процессов и потоков суммарно и 16 384 байта вывода. Внешняя сеть отключена.
3. Если при рабочем /health запуск получает 503, проверьте свободное место через `docker compose exec -T api df -h /data` и права на том. Сначала сохраните журнал. Запрос мог выполниться до отказа записи. При 429 дождитесь завершения активного запуска.

## Резервное копирование

Остановите отправку запросов и дождитесь последнего ответа. Сохраните копию вне каталога проекта и перенесите её на отдельный носитель.

```sh
umask 077
backup=$(mktemp -d)
docker compose stop api
docker compose run --rm --no-deps -T --entrypoint cat api /data/audit.jsonl > "$backup/audit.jsonl" &&
  shasum -a 256 "$backup/audit.jsonl"
docker compose up -d --wait --no-build api
```

## Восстановление данных

Проверьте хеш копии и укажите её каталог в переменной backup. Сохраните исходный том. В новом проекте команда остановится, если журнал уже существует.

```sh
(
  set -e
  export COMPOSE_PROJECT_NAME="restore-$$" API_PORT=18975
  docker compose run --rm --no-deps -T --entrypoint sh api -c 'test ! -e /data/audit.jsonl && cat > /data/audit.jsonl' < "$backup/audit.jsonl"
  docker compose up -d --wait --no-build api
  docker compose exec -T api cat /data/audit.jsonl > "$backup/readback"
  cmp "$backup/audit.jsonl" "$backup/readback"
  python3 api/demo.py
  docker compose down
)
```

Если cmp ничего не вывел и вернул код 0, файлы совпали. При потере исходного тома записи после создания копии придётся считать утраченными. Не удаляйте прежний том, пока не сверите журнал.

## Откат версии

Для возврата с 0.4.0 на 0.3.0 сохраните оба образа предыдущей версии и сделайте копию журнала. Если проверка после обновления не прошла, остановите приём запросов. Выполняйте команды в том же проекте Compose. Для этого перехода формат JSONL не менялся, миграций нет.

Если предыдущих образов нет, соберите их из тега в клоне репозитория. Убедитесь, что для API задан ключ.

```sh
(
  set -e
  previous=$(mktemp -d)
  git archive cp3 | tar -xf - -C "$previous"
  cd "$previous"
  export API_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  export API_IMAGE=agentbox-api:cp3-2dac89e RUNNER_IMAGE=agentbox-runner:cp3-2dac89e
  docker compose --profile build build runner api
)
```

Переключите сервис на предыдущие образы, сохранив текущий том журнала.

```sh
(
  set -e
  export API_IMAGE=agentbox-api:cp3-2dac89e RUNNER_IMAGE=agentbox-runner:cp3-2dac89e
  docker image inspect "$API_IMAGE" "$RUNNER_IMAGE" --format '{{.Id}}'
  docker compose up -d --no-build --pull never --wait api
  curl -fsS "http://127.0.0.1:$API_PORT/health"
  docker compose exec -T api tail -3 /data/audit.jsonl
  python3 api/demo.py
)
```

Сверьте ID последних записей до запуска демо. Если старая версия тоже не отвечает, проверьте Docker и том журнала, прежде чем снова открывать доступ к сервису. Для возврата к 0.4.0 повторите up с переменными из раздела установки. [Результаты проверки](../acceptance/psi.md).


## CI/CD

Для версии 0.4.0 [сценарий CI/CD](../../.github/workflows/ci.yml) передаёт архивы образов между заданиями, сверяет контрольные суммы и загружает образы в реестр на временной машине. После приёмки на той же машине выполняется проверка восстановления журнала в пустой том. Результаты сохраняются в артефакте acceptance.

Если развёртывание в `main` не проходит, GitHub Actions собирает версию из тега `cp3` и запускает скрипт демонстрации. Даже при успешном откате исходная проверка сохраняет статус ошибки. В локальных испытаниях использовались образы из коммита `2dac89e`. После проверки GitHub удаляет временную машину. Для демонстрации сервис нужно запустить отдельно.

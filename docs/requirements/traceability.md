# Связь требований с реализацией

КТ-2 · 0.2.0 · [User Stories](stories.md) · [НФТ](nfr.md) · [Схемы](../architecture/architecture.md) · [Тесты](../../tests/test_service.py) · [Модульные тесты](../../tests/test_rules.py) · [Прогоны CI](../../README.md#непрерывная-интеграция) · [JUnit](../quality/junit.xml)

PASS означает успешную локальную проверку. Для частичных проверок указано, что осталось. PLAN означает запланированную проверку. Номера AT обозначают будущие сценарии приёмки.

| История и цель | Критерий | Компонент | Проверка | Статус |
|---|---|---|---|---|
| US-001 · BR-001 · AT-001 | AC-001 | GET /v1/profiles | test_profiles, test_limits | PASS |
| US-001 · BR-001 · AT-001 | AC-002 | API, X-API-Key | test_key_matrix, test_auth_precedes_body_validation | PASS |
| US-002 · BR-002 · AT-002 | AC-003 | POST /v1/execute, runner | test_repeat_after_timeout, D-05 | PASS, [повторный прогон](../quality/restart.txt) |
| US-002 · BR-002 · AT-002 | AC-004 | service.slot | test_busy | Частично. Проверить два одновременных запроса и отсутствие записи |
| US-003 · BR-002 · AT-003 | AC-005 | service.run, D-04 | test_repeat_after_timeout | PASS |
| US-003 · BR-002 · AT-003 | AC-006 | runner.execute | test_audit | PASS |
| US-003 · BR-001 · AT-003 | AC-009 | domain.Script | test_validation | PASS |
| US-004 · BR-003 · AT-004 | AC-007 | service.record | test_audit, повторное чтение тома | PASS, [сверка](../quality/restart.txt) |
| US-004 · BR-003 · AT-004 | AC-008 | service.record | test_log_failure, test_partial_write_keeps_previous_records | PASS для ошибки записи и неполной записи |

| НФТ | Компонент и схема | Метод или свидетельство | Статус |
|---|---|---|---|
| NFR-001 | API, D-01 | test_key_matrix, test_auth_precedes_body_validation | PASS |
| NFR-002 | Профили, D-05 | test_timeout_policy, test_timeout_boundaries, test_short_timeout_preserves_other_limits, [HTTP](../quality/responses.txt) | PASS |
| NFR-003 | [runner.collect](../../src/runner.py), [D-02](../architecture/D-02.svg) | test_output | PASS |
| NFR-004 | Временные файлы, D-03 | test_isolation | Частично. Проверить подключения каталогов |
| NFR-005 | Docker, D-03 | test_limits | Частично. Проверить реальные лимиты контейнера и memory_limit |
| NFR-006 | Журнал, D-06 | test_audit и три ID из HTTP-прогона | PASS |
| NFR-007 | Блокировка, D-02 | test_busy | Частично. Нужен конкурентный прогон |
| NFR-008 | Очистка, D-05 | test_repeat_after_timeout | PASS, [проверка очистки](../quality/restart.txt) |
| NFR-009 | Изоляция, D-03 | test_environment в обоих профилях | PASS |
| NFR-010 | Ответ API, D-04 | Прогрев и 20 запусков, не менее 19 успешных за 5 с каждый | PLAN |
| NFR-011 | Готовность, D-03 | test_profiles, test_health_down | Частично. Недоступность Docker имитируется |
| NFR-012 | [CI](../../.github/workflows/ci.yml), [ADR-001](../adr/ADR-001.md) | [Локальное тестирование](../quality/baseline.md) и [покрытие](../quality/coverage.xml) | PASS локально · [GitHub Actions](../../README.md#непрерывная-интеграция) |
| NFR-013 | Том audit, D-06 | [Сравнение файла до и после перезапуска](../quality/restart.txt) | PASS |
| NFR-014 | Compose, D-03 | Две установки из чистой копии с проверкой print(0) | PLAN |

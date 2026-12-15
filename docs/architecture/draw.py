from html import escape
from pathlib import Path

root = Path(__file__).parent
ink = "#17232a"
muted = "#455861"
lines: list[str] = []


def text(x, y, value, size=18, bold=False, left=False):
    anchor = "start" if left else "middle"
    color = ink if bold else muted
    weight = 700 if bold else 400
    lines.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(value)}</text>'
    )


def box(x, y, w, name, detail):
    lines.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="80" rx="8" fill="#eff3f5" stroke="#bcc9cf"/>'
    )
    text(x + w / 2, y + 32, name, 19, True)
    text(x + w / 2, y + 58, detail, 16)


def arrow(x, y, end, label):
    sign = 1 if end > x else -1
    lines.append(
        f'<path d="M{x} {y} H{end} m{-sign * 9} -5 l{sign * 9} 5 l{-sign * 9} 5" stroke="#455861" stroke-width="2" fill="none"/>'
    )
    text((x + end) / 2, y - 10, label, 16)


def start(i, title, refs):
    lines.clear()
    lines.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="510" viewBox="0 0 1160 510" font-family="Arial, sans-serif"><rect width="1160" height="510" fill="white"/>'
    )
    text(32, 46, f"D-0{i}   /   {title}", 27, True, True)
    text(32, 80, f"КТ-3   ·   0.3.0   ·   15.12.2026   ·   {refs}", 17, False, True)


def finish(i, footer):
    text(32, 481, "Легенда. " + footer, 16, False, True)
    lines.append("</svg>")
    (root / f"D-0{i}.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def boundary(x, y, w, h, label):
    lines.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" stroke="#718691" stroke-width="1.5" stroke-dasharray="7 5" fill="#ffffff"/>'
    )
    text(x + 16, y + 26, label, 17, True, True)


def down(x, y, end, label):
    lines.append(
        f'<path d="M{x} {y} V{end} m-5 -9 l5 9 l5 -9" fill="none" stroke="#455861" stroke-width="2"/>'
    )
    text(x + 12, (y + end) / 2 + 5, label, 16, False, True)


def context():
    start(1, "Контекст сервиса", "ADR-001, 003 · NFR-001, 006, 007")
    boundary(408, 109, 348, 335, "Граница проекта")
    box(28, 162, 210, "Разработчик", "Выбирает профиль")
    box(28, 345, 210, "Агент или скрипт", "Передаёт программу")
    down(133, 242, 345, "Профиль")
    box(434, 172, 296, "AgentBox", "API и управление запуском")
    box(434, 345, 296, "Локальный журнал", "Поиск по ID разработчиком")
    arrow(238, 207, 434, "GET /v1/profiles")
    lines.append(
        '<path d="M238 396 H380 V233 H434 m-9 -5 l9 5 l-9 5" stroke="#455861" fill="none" stroke-width="2"/>'
    )
    text(307, 329, "POST /v1/execute", 16)
    down(582, 252, 345, "Результат")
    box(935, 172, 202, "Docker Engine", "Внешняя среда")
    arrow(730, 217, 935, "Docker CLI")
    finish(
        1,
        "Пунктир отделяет сервис от клиента и Docker. В ответ на запуск агент получает ID, статус и вывод.",
    )


def components():
    start(2, "Компоненты и границы доверия", "ADR-001–003 · NFR-001–003, 005–009")
    boundary(229, 113, 671, 320, "Доверенная зона API")
    box(24, 178, 132, "Клиент", "Код и ключ")
    box(241, 178, 172, "api.py", "Проверка ключа")
    box(483, 178, 172, "service.py", "Лимит и блокировка")
    box(715, 178, 172, "runner.py", "Docker CLI")
    text(801, 291, "NFR-003", 16, True)
    text(801, 316, "Вывод до 16 384 байт", 16)
    arrow(156, 224, 241, "HTTP")
    arrow(413, 224, 483, "Script")
    arrow(655, 224, 715, "Код")
    box(241, 334, 172, "domain.py", "Модели и лимиты")
    box(483, 334, 172, "Журнал", "audit.jsonl")
    down(327, 258, 334, "Проверка полей")
    down(569, 258, 334, "Запись итога")
    box(951, 178, 187, "Docker Engine", "Создание среды")
    arrow(887, 224, 951, "CLI")
    down(1044, 258, 334, "Старт")
    box(951, 334, 187, "Исполнитель", "Изолированный код")
    finish(
        2,
        "Стрелки показывают вызовы. Исполнитель не получает ключ, доступ к журналу или сокету Docker.",
    )


def deployment():
    start(3, "Развёртывание на учебном стенде", "ADR-003 · NFR-004, 005, 009, 011, 013, 014")
    boundary(237, 105, 898, 342, "Linux ВМ · Docker Engine · 4 CPU и 6 ГБ памяти")
    box(22, 169, 193, "Клиент на хосте", "127.0.0.1:18084")
    box(354, 169, 301, "agentbox-api:0.3.0", "FastAPI · порт 8080")
    arrow(215, 218, 354, "HTTP")
    box(835, 169, 275, "agentbox-runner:0.3.0", "UID 65534 · сеть отключена")
    arrow(655, 218, 835, "Docker CLI *")
    box(354, 339, 301, "Том audit", "/data/audit.jsonl")
    down(504, 249, 339, "Запись")
    box(835, 339, 275, "Временный каталог", "tmpfs · /tmp/main.py")
    down(972, 249, 339, "Файл")
    text(295, 285, "API_KEY из среды", 15, False, True)
    text(295, 309, "GET /health", 15, False, True)
    text(658, 285, "0,5 ядра · 16 процессов", 15, False, True)
    text(658, 309, "128 или 256 МБ", 15, False, True)
    finish(
        3,
        "Звёздочка обозначает сокет Docker. Он доступен только API. Стрелки показывают связи на стенде.",
    )


def data():
    start(6, "Запись журнала", "ADR-002 · NFR-006, 013")
    boundary(50, 108, 1060, 335, "audit.jsonl   /   Одна строка JSON на завершённый запуск")
    for j, row in enumerate(
        [
            ("Поле", "Тип", "Ограничение"),
            ("id", "UUID v4 · строка", "Уникальный ID попытки, создаётся сервисом"),
            ("timestamp", "Строка ISO 8601", "Время записи в UTC"),
            ("profile", "Строка", "strict или standard"),
            ("status", "Строка", "Один из шести статусов контракта API"),
            ("duration_ms", "Целое число", "Не меньше 0, включает очистку контейнера"),
        ]
    ):
        y = 150 + 46 * j
        lines.append(
            f'<rect x="68" y="{y}" width="1024" height="46" fill="{("#e3eaee" if j == 0 else "#f5f7f8" if j % 2 else "#ffffff")}"/>'
        )
        for x, t in zip((86, 313, 600), row, strict=True):
            text(x, y + 30, t, 18, j == 0, True)
    finish(
        6,
        "Каждая строка описывает одно обязательное поле. Код, ключ и вывод программы не сохраняются.",
    )


context()
components()
deployment()

for i, title, refs, actions, note in [
    (
        4,
        "Успешное выполнение",
        "ADR-001, 002, 003 · NFR-004, 006, 010",
        [
            (0, 1, "POST /v1/execute · print(0)"),
            (1, 2, "Создать контейнер и запустить файл"),
            (2, 1, "Вывод 0 · удалить контейнер"),
            (1, 3, "Записать ID, профиль, время, длительность и статус"),
            (1, 0, "HTTP 200 · ok · ID · вывод 0"),
        ],
        "Стрелки читаются сверху вниз. Ответ приходит после удаления контейнера и записи результата.",
    ),
    (
        5,
        "Тайм-аут и повторная попытка",
        "ADR-002, 003 · NFR-002, 007, 008",
        [
            (0, 1, "Цикл без выхода · strict"),
            (1, 2, "Запустить с лимитом 3 секунды"),
            (1, 2, "По тайм-ауту удалить контейнер"),
            (1, 3, "Сохранить ID и статус timeout"),
            (1, 0, "HTTP 200 · timeout · ID"),
        ],
        "Стрелки показывают порядок действий. Исправленная программа запускается по D-04 с новым ID.",
    ),
]:
    start(i, title, refs)
    for x, label in zip(
        [120, 425, 735, 1040], ["Клиент", "Сервис", "Docker", "Журнал"], strict=True
    ):
        text(x, 134, label, 19, True)
        lines.append(f'<path d="M{x} 150 V440" stroke="#abb8be" stroke-dasharray="5 5"/>')
    for j, (a, b, label) in enumerate(actions):
        arrow(120 + 305 * a, 191 + 57 * j, 120 + 305 * b, label)
    finish(i, note)
data()

# Тарошки

Небольшой асинхронный сайт на FastAPI для знакомства с колодой и вытягивания одной
случайной карты. Интерфейс состоит ровно из трёх статических HTML-страниц:

- `/` — стартовый выбор;
- `/library` — библиотека из 22 старших и 16 придворных арканов;
- `/reading` — гадание на одну карту без истории и перевёрнутых значений.

Дизайн воспроизведён исключительно по локальным PNG-экспортам. Пользовательские страницы
написаны на обычных HTML, CSS и JavaScript, без шаблонизатора и frontend-фреймворка.

## Локальный запуск с Poetry

Требуется Python 3.12–3.14 и Poetry 2.x.

```bash
poetry install
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Откройте `http://localhost:8000`.

## Docker Compose

```bash
docker compose build
docker compose up
```

Каталог `./media` подключается в контейнер как `/app/media`. Runtime-образ устанавливает
только основную группу зависимостей и не содержит Pillow.

## Развёртывание на сервере

Production-конфигурация рассчитана на `hellomrfisher112.store`: Nginx завершает TLS на
443 порту и проксирует запросы в контейнер, который слушает только `127.0.0.1:8000`.
Конфигурация Nginx находится в `deploy/nginx-taroshki.conf`.

```bash
docker compose up -d --build
curl -fsS http://127.0.0.1:8000/api/health
```

Сертификат выпускается и продлевается Certbot для этого домена; для другого домена
измените `server_name` и пути к сертификату, затем выпустите сертификат до включения
HTTPS-конфигурации.

## Переменные окружения

Пример находится в `.env.example`.

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `APP_ENV` | `development` | Название окружения |
| `APP_HOST` | `0.0.0.0` | Хост локального запуска |
| `APP_PORT` | `8000` | Порт приложения / проброс Compose |
| `APP_MEDIA_DIR` | `<project>/media` | Каталог готовых медиафайлов |

## Структура

```text
app/
  data/cards.json          # валидируемая колода из 38 записей
  static/                  # ровно три HTML-страницы, общие CSS и JS
  services/cards.py        # единственная загрузка JSON и случайный выбор
  config.py
  models.py
  main.py
media/
  cards/                   # WebP 1100×1885 для сетки и модального окна
  ui/                      # стартовые иллюстрации, текстура и рубашка карт
  fonts/                   # место для лицензированных WOFF2
scripts/convert_cards.py   # воспроизводимая подготовка изображений
scripts/sync_descriptions.py # dev-синхронизация авторских текстов
tests/
```

Локальные PNG-экспорты Figma и промежуточные `media/source/` не входят в git: они
дублируют runtime-медиа и не требуются для запуска или развёртывания сайта.

`cards.json` асинхронно читается ровно один раз в lifespan. Pydantic проверяет размер и
полноту колоды, уникальность, номера, ранги, масти и безопасность путей. После загрузки
список и индексы хранятся в `app.state`; повторного чтения файла в API нет.

## API

- `GET /api/health`;
- `GET /api/cards`;
- `GET /api/cards?category=major`;
- `GET /api/cards?category=court`;
- `GET /api/cards/random`;
- `GET /api/cards/random?exclude_id=<id>`.

Страница гадания хранит последний id в `sessionStorage` и передаёт его как `exclude_id`,
поэтому в пределах вкладки одна и та же карта не выпадает дважды подряд.

## Авторские описания

`description.txt` — единственный источник авторских трактовок для всех 38 карт. Перед
изменением этого файла или колоды выполните:

```bash
poetry run python scripts/sync_descriptions.py
```

Скрипт нормализует только пробелы и переводы строк, сопоставляет блоки по названию и
проверяет строгое соответствие 38 → 38. Он учитывает `ё`/`е`, регистр и пробелы, а
также варианты `Жрица` → `Верховная Жрица`, `Справедливость` → `Правосудие` и
`Влюбленные` → `Влюблённые`. При неизвестном, повторном или отсутствующем названии,
либо при неполных секциях, он завершится ошибкой. В runtime этот скрипт не используется.

`short_description` содержит секцию «Для предсказания» и показывается в гадании.
`full_description` содержит «Для галереи», абзац о птице и «Совет карты»; библиотека
сохраняет абзацы в модальном окне.

## Подготовка изображений

Изображения есть у всех 38 карт: у 16 придворных исходники находятся в
`figma-export/arc/`, у 22 старших — в `figma-export/high_arc/`. Скрипт не изменяет
оригиналы: он копирует их в `media/source/png/` под безопасным slug-именем, проверяет
допустимые близкие к карточному формату размеры и создаёт WebP 1100×1885. При небольших
различиях соотношений сторон используется центрированное приведение без растяжения.
Pillow находится только в dev-группе Poetry.

```bash
poetry run python scripts/convert_cards.py
```

Тот же скрипт берёт из локального чистого экспорта `figma-export/1.png` нейтральный
фрагмент бумажной текстуры, а из `figma-export/попка 1.png` создаёт WebP-рубашку
1100×1885. Проверенные прозрачные производные стартовых иллюстраций хранятся в
`media/source/ui/` и приводятся к размерам 400×450 и 415×475. Оригинальные экспорты
при этом не изменяются.

### Соответствие имён исходников

Каждая безопасная PNG-копия и WebP получают slug карты. Для придворных карт:

| Локальный исходник | Безопасное имя PNG / основа имени WebP |
| --- | --- |
| `Паж Кубков 1.png` | `cups-page.png` |
| `Рыцарь кубков 1.png` | `cups-knight.png` |
| `Королева кубков 1.png` | `cups-queen.png` |
| `король кубков 1.png` | `cups-king.png` |
| `Паж жезлов 1.png` | `wands-page.png` |
| `рыцарь жезлов 1.png` | `wands-knight.png` |
| `королева жезлов 1.png` | `wands-queen.png` |
| `Король жезлов_ 1.png` | `wands-king.png` |
| `Паж_мечей 1.png` | `swords-page.png` |
| `рыцарьмечей 1.png` | `swords-knight.png` |
| `королевамечей 1.png` | `swords-queen.png` |
| `король мечей 1.png` | `swords-king.png` |
| `паж_монет 1.png` | `pentacles-page.png` |
| `рыцарь монет 1.png` | `pentacles-knight.png` |
| `королева монет 1.png` | `pentacles-queen.png` |
| `король монет 1.png` | `pentacles-king.png` |

Для старших арканов:

| Локальный исходник | Безопасное имя PNG / основа имени WebP |
| --- | --- |
| `шут.png` | `fool.png` |
| `маг.png` | `magician.png` |
| `жрица.png` | `high-priestess.png` |
| `императрица.png` | `empress.png` |
| `император.png` | `emperor.png` |
| `иерофант.png` | `hierophant.png` |
| `влюбленные.png` | `lovers.png` |
| `колесница.png` | `chariot.png` |
| `сила.png` | `strength.png` |
| `отшельник.png` | `hermit.png` |
| `колесо_фортуны.png` | `wheel-of-fortune.png` |
| `справедливаость.png` | `justice.png` |
| `повешенный.png` | `hanged-man.png` |
| `смерть.png` | `death.png` |
| `умеренность.png` | `temperance.png` |
| `дьявол.png` | `devil.png` |
| `башня.png` | `tower.png` |
| `звезда.png` | `star.png` |
| `луна.png` | `moon.png` |
| `солнце.png` | `sun.png` |
| `суд.png` | `judgement.png` |
| `мир.png` | `world.png` |

Для каждой PNG-копии создаётся одноимённый `.webp` в `media/cards/`.

## Шрифты

В проект не включаются шрифты с неясной лицензией. CSS содержит корректные системные
fallback-цепочки и зарезервированные семейства. При наличии лицензированных файлов
положите их в `media/fonts/`:

| Файл | `font-weight` | Использование |
| --- | --- | --- |
| `Kom-post.woff2` | `400` | Заголовки и декоративные акценты |
| `futurabkbtrusbyme_book.otf` | `400` | Основной текст, навигация и элементы управления (`FuturaBook`) |

FuturaBook подключён локально. Для Kom-post CSS использует системный fallback, пока
лицензированный `Kom-post.woff2` не будет добавлен в `media/fonts/`.

## Проверки

```bash
poetry check
poetry run ruff check .
poetry run mypy app tests
poetry run pytest
docker compose config
docker compose build
```

Минимальный smoke test после запуска:

```bash
curl -i http://localhost:8000/
curl -i http://localhost:8000/library
curl -i http://localhost:8000/reading
curl -i http://localhost:8000/api/health
curl -i http://localhost:8000/api/cards
curl -i 'http://localhost:8000/api/cards?category=major'
curl -i 'http://localhost:8000/api/cards?category=court'
curl -i http://localhost:8000/api/cards/random
curl -i 'http://localhost:8000/api/cards/random?exclude_id=major-00'
```

Тесты также проверяют HTML/CSS/JavaScript-маршруты и доступность WebP через media route.

## Внешние ограничения

- Лицензированный WOFF2 Kom-post может отсутствовать.
- Отдельного законченного дизайна страницы гадания нет; она консервативно собрана из
  цветов, текстуры, рамок, карточных пропорций и кнопок библиотеки.
- Стартовые иллюстрации и бумажная текстура доступны внутри локального растрового
  экспорта и поэтому воспроизводимо извлекаются скриптом.

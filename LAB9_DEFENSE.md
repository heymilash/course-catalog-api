# Lab 9 — короткая инструкция для защиты

Начни так: «В девятой работе я добавила пользователей, вход по паролю и JWT,
роли и проверку владельца. REST и GraphQL используют одну базу пользователей.
На frontend токен хранится в httpOnly cookie, а аккаунт проверяется через API».

## 1. Запуск на этом компьютере

Backend — папка `course-catalog-api`, база `course_catalog_lab9`, PostgreSQL 5437.
Lab 6–8 сохранены отдельно; их базу не пересоздавай для этой работы.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-Lab9.ps1
```

Если http://localhost:8009/docs уже открывается, второй сервер не запускай.
Frontend — в другом терминале, папка `course-catalog`:

```powershell
npm run dev
```

Сайт: http://localhost:3000/login. В `.env.local` frontend уже указан API 8009.
Если сервер уже работает на 3000, открывай его. Публичные учебные аккаунты:

| Кто | E-mail | Пароль |
|---|---|---|
| Администратор | admin@example.com | admin-demo-password |
| Айгерим, студент 1 | aigerim@example.com | aigerim-demo-pass |
| Данияр, студент 2 | daniyar@example.com | daniyar-demo-pass |
| Асель, студент 3 | asel@example.com | asel-demo-password |

## 2. Показ по порядку критериев

Второй терминал backend; команды ниже используют именно порт 8009.

| Шаг | Что открыть / выполнить | Что сказать |
|---|---|---|
| 1. Пользователи | `models.py`: User; `alembic/versions/0003_create_users.py`; `seed_users.py`; `python check_users.py` | «Четыре пользователя, пароль хранится как Argon2id-хеш. Роль ограничена CHECK. Удаление профиля обнуляет student_id пользователя». Результат 4/4. |
| 2. Вход и токен | `security.py`, `auth.py`; `python try_auth.py --base-url http://localhost:8009`; `python try_tokens.py --base-url http://localhost:8009` | «JWT подписан HS256, действует 15 минут. Проверяю подпись, срок, issuer и обязательные поля. Неизвестный e-mail и неверный пароль получают одинаковый ответ, DUMMY_HASH выполняет дорогую проверку в обоих случаях». 6/6 и 9/9. |
| 3. REST | Swagger → Authorize; затем GET /me и GET /enrollments. `python try_access.py --base-url http://localhost:8009`; `python try_errors.py --base-url http://localhost:8009` | «Без входа 401, студенту список всех записей запрещён — 403, админу разрешён — 200. Студент может записать только себя». 14/14 и 5/5. |
| 4. GraphQL | /graphql, `graphql_api.py`: Context и три permission-класса; команды ниже | «Текущий пользователь находится в контексте. me требует вход, students — администратора. email защищён на поле типа Student при любом пути обращения». 9/9, старые тесты 8/8, SQL 4 и 4. |
| 5. Frontend | /login → неверный пароль → правильный → /account → Log out; DevTools → Application → Cookies → localhost | «Cookie HttpOnly, Secure, SameSite=Lax, срок 900 секунд. Proxy проверяет наличие, DAL проверяет подлинность через /me. Logout удаляет cookie». |
| 6. Открытые места | `python scan_routes.py --base-url http://localhost:8009`; `python scan_graphql.py --base-url http://localhost:8009`; README → Open spots | «Сканеры нашли 8 REST и 8 GraphQL открытых мест. В задании их требуется описать и пока оставить открытыми». |
| 7. Эксперименты | README → Threat table, Experiment log, Decisions; `experiments/lab9` | «Восемь опытов выполнены, временные ослабления защиты возвращены обратно. Здесь наблюдения, причины и исправления». |
| 8. Репозиторий | GitHub, README → How to run; `python -m alembic current`; `python -m alembic check` | «Проверен запуск с пустой базы: три миграции, seed.sql, затем seed_users.py. Текущая ревизия 0003, новых изменений нет». |

```powershell
python try_graphql_access.py --base-url http://localhost:8009
python try_graphql.py --base-url http://localhost:8009
python try_n_plus_1.py --base-url http://localhost:8009
```

В Swagger **Authorize**: username = e-mail, password = пароль; остальные поля не нужны.
Для GraphiQL получи access_token через POST /auth/login и вставь только локально
в нижний редактор Headers:

```json
{"Authorization":"Bearer <access_token>"}
```

Проверка под Айгерим:

```graphql
{
  me { email role }
  student(id: "2") { name email }
}
```

Будут её данные me и имя Данияра, но email Данияра = null и ошибка с путём
student/email. Это ожидаемый отказ. Удали заголовок — me запрещён.
Поставь неверный токен — HTTP 401 ещё до выполнения GraphQL.
Не показывай целый токен или SECRET_KEY на скриншотах.

## 3. Самое важное для ответов

- **401** — нет подходящей аутентификации; **403** — вошла, но нет права;
  **200** — успешное чтение; **201** — объект создан. GraphQL может вернуть
  HTTP 200 вместе с `errors`: смотри тело ответа.
- **User и Student разные сущности.** У Айгерим user id = 2, student id = 1.
  В JWT sub хранится user id, проверка владельца сравнивает student_id.
- **JWT подписан, а не зашифрован.** Payload читается без ключа; подделать
  действительную подпись без ключа нельзя. Пароль и роль в токен не кладём.
- **Роль берём из БД каждый запрос.** Изменилась роль — старый токен сразу
  получает новые права. Цена — один SELECT пользователя.
- **email nullable.** При запрете остаётся имя, email становится null. С `String!`
  ошибка распространялась бы вверх и уничтожала разрешённую часть ответа.
- **Proxy не заменяет DAL.** Любая выдуманная cookie проходит проверку наличия,
  но не проходит /me. Временный опыт без DAL подтвердил это.
- **Logout не отзывает JWT.** Удаляет cookie браузера. Скопированный токен ещё
  действует до exp; варианты улучшения — token_version или хранилище сессий.
- **Ограничителя попыток входа пока нет.** Предложение — общий Redis-счётчик
  с TTL и лимитами по IP/аккаунту, чтобы несколько серверов делили один лимит.
- **Опциональные бонусы Lab 9 не выполнены.** По условию они должны быть только
  в отдельной ветке lab9-extras; сдаваемая main содержит обязательную часть.

## 4. Короткая ручная проверка браузера

HTTP-проверки реальных Server Actions, cookie и редиректов уже выполнены.
Визуально проверить DevTools через подключение браузера не удалось; сделай этот
показ перед защитой:

1. Открой /login. Неверный пароль → общее сообщение, e-mail остаётся, пароль пуст.
2. Войди Айгерим → /account показывает её e-mail и student.
3. DevTools через Ctrl+Shift+I → Application → Cookies → localhost:3000 → session.
   Покажи HttpOnly, Secure, SameSite=Lax и время истечения через 15 минут.
4. Console: `document.cookie`. В результате не должно быть **session**;
   отдельная cookie языка может остаться.
5. В Application измени значение session на `made-up`, обнови /account — /login.
6. Войди снова, нажми Log out — cookie session удалена, /account отправляет на вход.

Серверные запросы frontend к API не обязаны появляться в браузерном Fetch/XHR:
они выполняются на сервере Next.js. На клиенте видны документ и Server Action.

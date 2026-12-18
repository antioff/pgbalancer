# pgbalancer: gear-репозиторий для ALT Linux p11 (AfLinux)

pgbalancer (github.com/pgElephant/pgBalancer): пул соединений и балансировщик
нагрузки PostgreSQL, форк pgpool-II с REST API, MQTT и утилитой `bctl`.
Из одного репозитория собираются пакеты под четыре сервера PostgreSQL:

| Вариант (`.gear/variants`) | Пакет | Сервер |
|---|---|---|
| `postgresql17` | `postgresql17-pgbalancer` | PostgreSQL 17 из p11 |
| `postgresql18` | `postgresql18-pgbalancer` | PostgreSQL 18 из p11 |
| `postgresql18-1C` | `postgresql18-1C-pgbalancer` | PostgreSQL 18 для 1С из p11 (postgresql18-1C) |
| `postgrespro-1c-18` | `postgrespro-1c-18-pgbalancer` | Postgres Pro 1C 18 (repo.postgrespro.ru) |

## Что внутри

| Путь | Что это |
|---|---|
| `pgbalancer.spec` | spec; `@pgver@` подставляет gear (specsubst) из тега варианта |
| `pgBalancer/` | исходники апстрима (ветка `upstream`, тег `v<версия>`) с нашими правками в `main` (идут в патч) |
| `.gear/rules` | tar из тега `v@version@`, патч между ним и `main`, specsubst `pgver` |
| `.gear/variants` | варианты сборки для `build-gear.sh` |
| `.gear/tags/list` | сохранённые теги апстрима (`gear-store-tags`) |
| `update-sources.sh` | обновление из апстрима (`-c`: ещё коммит, сборка и выкладка) |
| `pgpro_repo.sh` | подключает репозиторий Postgres Pro 1C 18 на целевой системе (запуск от root) |

Наши правки апстрима (в патче): `bctl/bctl.c` (приведение типа
`CURLOPT_WRITEFUNCTION`), `configure.ac` (сборка `bctl/Makefile`).
В spec: `-D_FORTIFY_SOURCE=3` вместо 2 в `bctl` (как в optflags p11),
LTO выключено (в апстриме `pcp_worker_wakeup_request` объявлена в
`recovery.c` переменной, а в `pcp_stubs.c` функцией), сборка в один поток
(генерируемый парсер), `Conflicts: <pgver>-pgpool-II` (те же `pg_md5`,
`pg_enc`, `pgproto`, `wd_cli`, `watchdog_setup`).

## Сборка и выкладка

```bash
~/claude-desktop/git/RPM/build-gear.sh pgbalancer
VARIANTS="postgresql18" ~/claude-desktop/git/RPM/build-gear.sh pgbalancer   # только один вариант
```

Для каждого варианта `build-gear.sh` ставит на HEAD тег
`<вариант>-<Version>-<Release>` (`gear-create-tag -s pgver=...`), собирает
его в hasher `~/hasher_p11` и кладёт rpm в
`~/claude-desktop/repo/x86_64/RPMS.aflinux`, src.rpm в
`~/claude-desktop/repo/srpm`. Вариант Postgres Pro собирается с
`~/apt/apt.conf.p11-pgpro.x86_64` (p11 + repo.postgrespro.ru/1c/1c-18). Если
тег варианта уже стоит на другом коммите, поднимите `Release`.

Вручную один вариант:

```bash
cd ~/claude-desktop/git/RPM/pgbalancer
gear-create-tag -n postgresql18-1.0.0-alt2 -s pgver=postgresql18
gear -t postgresql18-1.0.0-alt2 --hasher -- hsh --apt-config=$HOME/apt/apt.conf.p11.x86_64 --no-sisyphus-check ~/hasher_p11
```

## Обновление

Версии: `Version` = версия апстрима, `Release: alt<N>`; новая версия
апстрима: N = 1, правка только spec или патча: N+1 и запись в `%changelog`.

### Скриптом

```bash
cd ~/claude-desktop/git/RPM/pgbalancer
./update-sources.sh            # самый новый тег v* апстрима
./update-sources.sh -r v1.1.0  # конкретный тег (или ветка)
./update-sources.sh -c         # то же + gear-commit, сборка всех вариантов и выкладка
```

### Вручную

1. `git switch upstream`, заменить `pgBalancer/` деревом нового тега
   апстрима (без `.git`), `git commit`, `git tag v<версия>`.
2. `git switch main && git merge upstream`, разрешить конфликты с нашими
   правками, `gear-store-tags -ac`.
3. В spec `Version`, `Release: alt1`, `add_changelog -e "- <версия>" pgbalancer.spec`.
4. `gear-commit`, `../build-gear.sh pgbalancer`.

Новый сервер PostgreSQL (например postgresql19): строка в `.gear/variants`,
для Postgres Pro ещё apt.conf с его репозиторием в `~/apt`.

## Что встроено и почему

- `src/rest_api/mongoose.c`: встроенный HTTP-сервер Mongoose, в p11 нет
  системной библиотеки mongoose; остаётся.
- `src/parser`: парсер SQL из PostgreSQL, как в pgpool-II, отдельно не
  поставляется; остаётся.
- json-c, libcurl, paho-mqtt, OpenSSL, PAM, LDAP, libpq: системные.

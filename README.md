# pgbalancer: gear-репозиторий для ALT Linux p11 (AltLinux)

pgbalancer (github.com/pgElephant/pgBalancer): пул соединений и балансировщик
нагрузки PostgreSQL, форк pgpool-II с REST API, MQTT и утилитой `bctl`.
Из одного репозитория собираются пакеты под четыре сервера PostgreSQL:

| Вариант (`.gear/variants`) | Пакет | Сервер |
|---|---|---|
| `postgresql17` | `postgresql17-pgbalancer` | PostgreSQL 17 из p11 |
| `postgresql18` | `postgresql18-pgbalancer` | PostgreSQL 18 из p11 |
| `postgresql18-1C` | `postgresql18-1C-pgbalancer` | PostgreSQL 18 для 1С из p11 (postgresql18-1C) |
| `postgrespro-1c-18` | `postgrespro-1c-18-pgbalancer` | Postgres Pro 1C 18 (repo.postgrespro.ru) |

## Описание программы

### Что это и для чего

pgbalancer это молодой форк pgpool-II: пул соединений и распределение запросов
между серверами PostgreSQL. Отличия от pgpool-II: утилита `bctl` и REST API
вместо команд `pcp_*`.

**Перед рабочим применением учтите состояние версии 1.0.0** (проверено по
исходному коду):

- REST API слушает порт 8080 на всех адресах, порт в коде задан жёстко, проверка
  входа выключена. **Закройте 8080 межсетевым экраном**: через него можно
  остановить программу;
- из команд `bctl` по-настоящему работают `status`, `nodes` и `stop`. Остальные
  (`reload`, `logrotate`, `nodes-attach`, `nodes-detach`, `nodes-recovery`,
  `nodes-promote`, `watchdog-*`, `cache`, `processes`, `health`) возвращают
  готовый текст и ничего не делают;
- параметров `rest_api_*`, `ai_*`, `mqtt_*` из описания автора в разборе
  настроек нет.

Для работы под нагрузкой надёжнее pgpool-II (`pgpool-II-postgrespro`).

### Установка

От root, пакет под свой сервер PostgreSQL:

```bash
apt-get update && apt-get install postgresql18-pgbalancer
```

Вместе с pgpool-II для того же сервера пакет не ставится.

### Настройка

В `/etc/pgbalancer` лежат только образцы. Сделать из них рабочие файлы (от root):

```bash
cd /etc/pgbalancer
cp pgbalancer.conf.sample pgbalancer.conf
cp pool_hba.conf.sample pool_hba.conf
```

Главное в `pgbalancer.conf`:

| Параметр | По умолчанию | Что задаёт |
|---|---|---|
| `listen_addresses` | `localhost` | где слушать |
| `port` | 9999 | порт для приложений |
| `backend_hostname0`, `backend_port0`, `backend_weight0` | нет | первый сервер; второй с цифрой 1 |
| `num_init_children` | 32 | сколько клиентов одновременно |
| `load_balance_mode` | `on` | делить чтение между серверами |
| `sr_check_user` | пусто | пользователь для проверки репликации |
| `health_check_period` | 0 | проверка серверов, секунды; 0 выключена |
| `pid_file_name` | `/var/run/pgbalancer/pgbalancer.pid` | файл PID |

Службы systemd в пакете нет, а каталог `/var/run/pgbalancer` после перезагрузки
пропадает. Чтобы он создавался сам, добавьте (от root):

```bash
echo 'd /run/pgbalancer 0750 pgbalancer pgbalancer -' > /etc/tmpfiles.d/pgbalancer.conf
systemd-tmpfiles --create /etc/tmpfiles.d/pgbalancer.conf
```

### Как пользоваться

Запуск на переднем плане от пользователя `pgbalancer` (от root):

```bash
runuser -u pgbalancer -- pgbalancer -n -f /etc/pgbalancer/pgbalancer.conf -a /etc/pgbalancer/pool_hba.conf
```

Приложение подключают к порту 9999. Настройки перечитывают командой
`pgbalancer reload`, а не `bctl reload`.

### Примеры

Своя служба, файл `/etc/systemd/system/pgbalancer.service`:

```ini
[Unit]
Description=pgbalancer
After=network.target

[Service]
User=pgbalancer
RuntimeDirectory=pgbalancer
ExecStart=/usr/bin/pgbalancer -n -f /etc/pgbalancer/pgbalancer.conf -a /etc/pgbalancer/pool_hba.conf
ExecReload=/usr/bin/pgbalancer -f /etc/pgbalancer/pgbalancer.conf reload

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload && systemctl enable --now pgbalancer
```

Проверить, что запросы проходят:

```bash
psql -h localhost -p 9999 -U postgres -c 'SELECT inet_server_addr()'
```

### Быстрые команды

| Задача | Команда |
|---|---|
| состояние | `bctl status` |
| серверы таблицей | `bctl -t nodes` |
| то же в JSON | `bctl -j nodes` |
| перечитать настройки (от root) | `runuser -u pgbalancer -- pgbalancer -f /etc/pgbalancer/pgbalancer.conf reload` |
| остановить (от root) | `runuser -u pgbalancer -- pgbalancer -f /etc/pgbalancer/pgbalancer.conf -m fast stop` |
| открыт ли порт API | `ss -ltnp \| grep 8080` |

### Что проверено

Файлы, параметры по умолчанию и ключи сверены с пакетом, поведение REST API с
исходным кодом. Служба из примера и работа с настоящими серверами не
проверялись.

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
~/aflinux/git/RPM/build-gear.sh pgbalancer
VARIANTS="postgresql18" ~/aflinux/git/RPM/build-gear.sh pgbalancer   # только один вариант
```

Для каждого варианта `build-gear.sh` ставит на HEAD тег
`<вариант>-<Version>-<Release>` (`gear-create-tag -s pgver=...`), собирает
его в hasher `~/hasher_p11` и кладёт rpm в
`~/aflinux/repo/x86_64/RPMS.aflinux`, src.rpm в
`~/aflinux/repo/srpm`. Вариант Postgres Pro собирается с
`~/apt/apt.conf.p11-pgpro.x86_64` (p11 + repo.postgrespro.ru/1c/1c-18). Если
тег варианта уже стоит на другом коммите, поднимите `Release`.

Вручную один вариант:

```bash
cd ~/aflinux/git/RPM/pgbalancer
gear-create-tag -n postgresql18-1.0.0-alt2 -s pgver=postgresql18
gear -t postgresql18-1.0.0-alt2 --hasher -- hsh --apt-config=$HOME/apt/apt.conf.p11.x86_64 --no-sisyphus-check ~/hasher_p11
```

## Обновление

Версии: `Version` = версия апстрима, `Release: alt<N>`; новая версия
апстрима: N = 1, правка только spec или патча: N+1 и запись в `%changelog`.

### Скриптом

```bash
cd ~/aflinux/git/RPM/pgbalancer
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

# Скрипт развертывания TRON Lite Full Node

## Описание

Этот скрипт предназначен для автоматического развертывания облегченной полной ноды TRON на серверах Ubuntu/Debian. Скрипт выполняет следующие операции:

1. Установка необходимых зависимостей
2. Настройка Java 8 в качестве основной версии
3. Клонирование и сборка репозитория java-tron
4. Автоматический поиск и загрузка последнего доступного архива базы данных для быстрого старта
5. Создание всех конфигурационных файлов
6. Настройка автозапуска через systemd
7. Запуск ноды

## Требования

- Ubuntu 20.04/22.04 или Debian 10/11
- Минимум 32 ГБ ОЗУ (рекомендуется 64 ГБ, идеально 128 ГБ)
- Минимум 500 ГБ дискового пространства (рекомендуется SSD, лучше NVMe)
- Права root для установки

## Установка

### Вариант 1: Прямая установка из GitHub

```bash
# Клонирование репозитория
git clone https://github.com/Netts-official/lite_Tron_Node.git
cd lite_Tron_Node

# Делаем скрипт исполняемым
chmod +x install_tron_node.py

# Запускаем скрипт с правами root
sudo nohup python3 install_tron_node.py > /home/lite_Tron_Node/tron-install.log 2>&1 &
или
sudo python3 install_tron_node.py
```

### Проверка логов
```bash
tail -f /home/lite_Tron_Node/tron-install.log
```

### Проверка скрипта
```bash
ps aux | grep python
```

### Вариант 2: Загрузка и запуск скрипта напрямую

```bash
# Загрузка скрипта
wget https://raw.githubusercontent.com/Netts-official/lite_Tron_Node/main/install_tron_node.py

# Делаем скрипт исполняемым
chmod +x install_tron_node.py

# Запускаем скрипт с правами root
sudo python3 install_tron_node.py
```

## Команды управления нодой

### Проверка статуса ноды
```bash
systemctl status tron-node
```

### Запуск ноды
```bash
systemctl start tron-node
```

### Остановка ноды
```bash
systemctl stop tron-node
```

### Перезапуск ноды
```bash
systemctl restart tron-node
```

### Включение автозапуска
```bash
systemctl enable tron-node
```

### Проверка запущенных процессов
```bash
ps aux | grep [F]ullNode
```

### Проверка информации о ноде
```bash
curl http://127.0.0.1:8090/wallet/getnodeinfo
```

### Проверка текущего блока
```bash
curl http://127.0.0.1:8090/wallet/getnowblock

curl -s http://127.0.0.1:8090/wallet/getnodeinfo | grep -o '"block":"[^"]*"' | grep -o 'Num:[0-9]*'
```

## Как проверить стоимость Energy и Bandwidth в TRON

Когда нода синхронизирована, проверьте ставки через локальный HTTP API.
[Скрипт](examples/resource_fees.py) использует только стандартную библиотеку Python 3.10+.
Запустите из корня проекта без прав администратора.

```bash
python3 examples/resource_fees.py --energy-deficit 65000
```

Запрос идёт на `127.0.0.1:8090/wallet/getchainparameters`. Открывать порт в интернет не нужно.
Параметр `--energy-deficit` задаёт недостающую Energy после учёта доступных ресурсов отправителя.
Без него скрипт покажет только ставки. Ключи и адреса для проверки не нужны.

| Поле | Значение |
| --- | --- |
| `getEnergyFee` | Цена недостающей единицы Energy в SUN |
| `getTransactionFee` | Ставка за единицу Bandwidth в SUN, если сеть списывает TRX |

Для проверки без ноды используйте сокращённый пример ответа от 17 декабря 2026 года (UTC).

```bash
python3 examples/resource_fees.py --file examples/chain_parameters.json --energy-deficit 65000
python3 -B -m unittest discover -s examples -v
```

В этом примере 65 000 × 100 SUN даёт 6,5 TRX за Energy. Это условный дефицит.
Ставки могут меняться. Расходы на Bandwidth, активацию и другие сборы сюда не входят.
В обычном переводе USDT TRC-20, если ни одна применимая квота Bandwidth не покрывает транзакцию
целиком, сеть может списать TRX за полный объём Bandwidth.

[Параметры сети TRON](https://developers.tron.network/reference/wallet-getchainparameters) ·
[Правила списания](https://developers.tron.network/docs/paying-for-resources) ·
[Оценка расхода Energy для USDT в Netts](https://netts.io/tools/converter/?lang=ru)

## Мониторинг и логи

### Просмотр логов ноды
```bash
journalctl -u tron-node -f
```

### Просмотр последних 100 строк логов
```bash
journalctl -u tron-node -n 100
```

### Просмотр логов за последний час
```bash
journalctl -u tron-node --since "1 hour ago"
```

## Устранение неполадок

### Проблемы с версией Java

Если у вас возникли проблемы с версией Java, вы можете вручную настроить Java 8:

```bash
sudo update-alternatives --config java
# Выберите опцию с java-8-openjdk

sudo update-alternatives --config javac
# Выберите опцию с java-8-openjdk
```

### Проблемы с компиляцией Java-tron

Если вы столкнулись с ошибками во время компиляции, связанными с отсутствием класса `javax.annotation.Generated`, добавьте следующую зависимость в файл `build.gradle`:

```
dependencies {
    implementation 'javax.annotation:javax.annotation-api:1.3.2'
}
```

### Проблемы с загрузкой архива базы данных

Если скрипт не может автоматически найти или загрузить последний архив базы данных, вы можете:

1. Вручную проверить доступные резервные копии:
```bash
curl -s http://34.86.86.229/ | grep -o 'backup[0-9]\{8\}'
```

2. Загрузить архив вручную, используя последнюю доступную резервную копию (замените XXXXXXXX фактической датой):
```bash
wget http://34.86.86.229/backupXXXXXXXX/LiteFullNode_output-directory.tgz -O /tmp/LiteFullNode_output-directory.tgz
mkdir -p /home/java-tron/output-directory
tar -xzf /tmp/LiteFullNode_output-directory.tgz -C /home/java-tron/output-directory
```

## Обновление ноды

Для обновления ноды до последней версии:

```bash
cd /home/java-tron
git pull
./gradlew clean build -x test
systemctl restart tron-node
```

## Дополнительная информация

- Конфигурационный файл: `/home/java-tron/last-conf.conf`
- Скрипт запуска: `/home/java-tron/last-node-start.sh`
- Директория данных: `/home/java-tron/output-directory`
- Systemd сервис: `/etc/systemd/system/tron-node.service`

## Полезные ссылки

- [Официальная документация TRON](https://developers.tron.network/)
- [GitHub репозиторий Java-tron](https://github.com/tronprotocol/java-tron)
- [TRON Explorer](https://tronscan.org/)# lite_Tron_Node
Установка LiteFullNode

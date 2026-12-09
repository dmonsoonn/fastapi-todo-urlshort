# ToDo API и Short URL

## Локальный запуск

Установить зависимости из корня проекта.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r todo_app/requirements.txt -r shorturl_app/requirements.txt
```

Запустить каждый сервис в отдельном терминале из корня проекта.

```sh
(cd todo_app && ../.venv/bin/python -m uvicorn main:app --port 8000)
(cd shorturl_app && ../.venv/bin/python -m uvicorn main:app --port 8001)
```

## Запуск через Docker

Выполнить команды из корня проекта.

```sh
docker build -t todo-service:local todo_app/
docker build -t shorturl-service:local shorturl_app/

docker volume create todo_data
docker volume create shorturl_data

docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data todo-service:local
docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data shorturl-service:local
```

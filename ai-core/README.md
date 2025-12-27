# ai-core

Минимальный FastAPI-сервис, который проксирует запросы в vLLM и добавляет системный промпт ORYND.

## Запуск локально
1. Убедись, что в `.env` или переменных окружения определены `MODEL_ID`, `HF_TOKEN` (если нужна приватная модель), `AI_BASE_URL`.
2. Подними стек: `make up`.
3. Проверь готовность: `curl http://localhost:8080/health` и `curl http://localhost:8001/health`.
4. Вызови инференс: `curl -X POST http://localhost:8080/v1/complete -H 'Content-Type: application/json' -d '{"prompt":"Привет","max_tokens":64,"temperature":0.2}'`.

## Переменные окружения
- `MODEL_ID` — `meta-llama/Meta-Llama-3.1-8B-Instruct` или `Qwen2.5-7B-Instruct`.
- `VLLM_PORT` — порт внутри compose (по умолчанию 8001).
- `AI_CORE_PORT` — наружный порт ai-core (по умолчанию 8080).
- `SYSTEM_PROMPT` — системная подсказка, которую ai-core добавляет перед проксированием в vLLM (дефолт: “You are ORYND assistant...”).
- `AI_BASE_URL` — адрес ai-core для бекенда (`http://ai-core:8080` в Railway).
- `HF_TOKEN` — опционально, если модель требует авторизации.

## Railway / SageMaker
- В Railway бэку нужна переменная `AI_BASE_URL` (указывает на ai-core).
- `MODEL_ID`, `SYSTEM_PROMPT`, `HF_TOKEN` пробрасываются как service variables в Compose-плагине Railway.
- Для SageMaker достаточно заменить `MODEL_ID` либо перенаправить `VLLM_BASE_URL` на Managed Endpoint.

## Планы на завтра
- Перенести Llama/Qwen на GPU-инстанс или SageMaker.
- Добавить учёт токенов (1:1 с использованием модели) и отобразить их в /users и /account.

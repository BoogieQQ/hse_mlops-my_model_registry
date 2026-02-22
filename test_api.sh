#!/bin/bash

HOST="http://localhost:8003"

echo "1. Создаем модель"
MODEL_RESPONSE=$(curl -s -X POST "$HOST/api/v1/models" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test_model",
    "description": "Тестовая модель",
    "task": "classification",
    "owner": "tester"
  }')

MODEL_ID=$(echo $MODEL_RESPONSE | grep -o '"id":"[^"]*' | sed 's/"id":"//')
echo "Модель создана: $MODEL_ID"

echo -e "\n2. Создаем тестовый файл"
echo "test model" > /tmp/test_model.bin
echo "test model bew" > /tmp/test_model_new.bin

echo -e "\n3. Загружаем версию"
curl -X POST "$HOST/api/v1/models/$MODEL_ID/versions" \
  -F "file=@/tmp/test_model.bin" \
  -F 'metadata={
    "version": "v0.0.1",
    "dataset": "test_dataset",
    "metrics": {"accuracy": 0.95},
    "framework": "sklearn",
    "config": {"param": "value"}
  };type=application/json'

curl -X POST "$HOST/api/v1/models/$MODEL_ID/versions" \
  -F "file=@/tmp/test_model_new.bin" \
  -F 'metadata={
    "version": "v0.0.2",
    "dataset": "test_dataset",
    "metrics": {"accuracy": 0.99},
    "framework": "sklearn",
    "config": {"param": "value"}
  };type=application/json'


echo -e "\n\n4. Получаем список моделей"
curl -s "$HOST/api/v1/models" | jq .

echo -e "\n5. Получаем версии"
curl -s "$HOST/api/v1/models/$MODEL_ID/versions" | jq .

rm /tmp/test_model.bin
rm /tmp/test_model_new.bin
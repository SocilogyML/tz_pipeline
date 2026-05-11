# tz_pipeline

`tz_pipeline` - внутренний Python-инструмент для анализа требований заказчика и подготовки матрицы соответствия между требованиями ТЗ и возможностями продукта.

Проект рассчитан на корпоративное использование: пресейл, аналитику, проектную работу и экспертную проверку результатов.

## Для чего нужен проект

Проект помогает:

- ускорить анализ технических заданий;
- уменьшить ручную работу при сопоставлении требований и документации продукта;
- сохранять reasoning и evidence для проверки выводов;
- формировать Excel-матрицу, которую можно обсуждать с коллегами;
- поддерживать два сценария работы: полный auto pipeline и практический manual pipeline.

## Сценарии работы

### Auto pipeline

Auto pipeline начинается с полного ТЗ:

1. документы кладутся в `data/input/tz` и `data/input/product_docs`;
2. документы парсятся в текст;
3. из ТЗ извлекаются требования;
4. требования очищаются и нормализуются;
5. по продуктовой документации строятся chunks и embeddings;
6. выполняются lexical retrieval, semantic retrieval, merge, rerank;
7. классификатор определяет coverage: `full`, `partial`, `none`;
8. сохраняются reasoning, evidence и Excel-матрица.

### Manual pipeline

Manual pipeline нужен для рабочего сценария, когда сотрудник сам выбирает требования:

1. сырой список требований кладётся в `data/input/manual_requirements`;
2. модель нормализует требования в формат `SECTION:` / `REQ:`;
3. parser формирует `manual_requirements_ready.json`;
4. дальше используется общий retrieval / rerank / coverage flow;
5. результат сохраняется отдельно в `data/output/manual_pipeline`.

Manual pipeline не должен менять результаты auto pipeline.

## Общая схема

```text
input documents / manual requirements
        |
        v
parsing / normalization
        |
        v
requirements_ready.json
        |
        v
product chunks + embeddings
        |
        v
lexical retrieval + semantic retrieval
        |
        v
merge + rerank
        |
        v
coverage classification
        |
        v
JSON results + Excel matrix
```

## Структура проекта

```text
tz_pipeline/
  main.py
  README.md
  requirements.txt
  environment.yml
  .env.example
  src/
    config/
    ingestion/
    extraction/
    retrieval/
    classification/
    export/
    manual_pipeline/
    utils/
  data/
    input/
      tz/
      product_docs/
      manual_requirements/
    parsed/
    chunks/
    index/
    output/
  logs/
  notebooks/
  tests/
```

`src/utils/paths.py` является центральным местом для путей проекта. Пути строятся относительно корня проекта через `Path(__file__)`, поэтому проект не должен зависеть от конкретного диска или локальной папки.

## Требования к окружению

Рекомендуемая версия Python: `3.11`.

Основные зависимости:

- `openai`
- `pydantic`
- `pydantic-settings`
- `pandas`
- `openpyxl`
- `pypdf`
- `python-docx`
- `requests`
- `tqdm`
- `orjson`
- `pytest`

Полный список находится в `requirements.txt` и `environment.yml`.

## Установка

Вариант через conda:

```powershell
conda env create -f environment.yml
conda activate tzpipe
```

Если окружение уже создано:

```powershell
conda activate tzpipe
pip install -r requirements.txt
```

На текущей машине проект запускался в окружении `tzpipe`, но путь к conda-окружению не должен быть зашит в код.

## Настройка `.env`

Создайте локальный файл `.env` на основе `.env.example`:

```powershell
Copy-Item .env.example .env
```

Заполните ключ:

```text
AITUNNEL_API_KEY=your_real_key_here
```

Файл `.env` содержит секреты и не должен попадать в Git.

Проверить доступность настроек можно так:

```powershell
python -m src.utils.env_check
```

## Основные команды

Парсинг входных документов:

```powershell
python main.py
```

Извлечение требований из полного ТЗ:

```powershell
python -m src.extraction.run_extract_requirements
python -m src.extraction.clean_requirements
```

Подготовка продуктовых chunks и embeddings:

```powershell
python -m src.retrieval.run_prepare_product_chunks
python -m src.retrieval.run_build_embeddings
```

Полный auto coverage batch:

```powershell
python -m src.classification.run_full_coverage_batch
python -m src.export.run_export_coverage_matrix
```

Manual pipeline:

```powershell
python -m src.manual_pipeline.run_manual_normalization
python -m src.manual_pipeline.run_manual_parse
python -m src.manual_pipeline.run_manual_full_coverage_batch
python -m src.manual_pipeline.run_manual_export
```

Preview export по уже обработанным manual-результатам без новых API-вызовов:

```powershell
python -m src.manual_pipeline.run_manual_preview_export
```

Важно: batch-команды могут делать много API-вызовов. Перед запуском проверьте лимиты и входные данные.

## Выходные артефакты

Auto pipeline формирует локальные файлы в `data/output`, например:

- `requirements_extracted_raw.json`
- `requirements_clean.json`
- `requirements_ready.json`
- `coverage_all_requirements.json`
- `coverage_export_ready.json`
- `coverage_matrix.xlsx`

Manual pipeline формирует локальные файлы в `data/output/manual_pipeline`, например:

- `manual_requirements_ready.json`
- `manual_coverage_all_requirements.json`
- `manual_coverage_export_ready.json`
- `manual_coverage_matrix.xlsx`
- `manual_coverage_preview.xlsx`

Эти артефакты являются рабочими результатами и не должны попадать в Git.

## Ограничения и важные замечания

- Качество результата зависит от качества входных документов, chunks, retrieval и evidence.
- `coverage=full` не означает юридически или коммерчески финальное подтверждение соответствия. Итоговую матрицу должен проверять эксперт.
- `partial` и `none` почти всегда требуют ручной проверки.
- Manual pipeline удобен для реальной работы, когда сотрудник заранее отбирает значимые требования.
- Auto pipeline полезен для первичного разбора полного ТЗ, но может давать шум при extraction.

## Безопасность

Нельзя коммитить:

- `.env` и любые файлы с реальными API-ключами;
- реальные ТЗ и продуктовые документы;
- клиентские или внутренние документы;
- parsed/chunks/index/output артефакты;
- логи;
- Excel-файлы с результатами анализа;
- временные Office lock-файлы.

В репозитории должны оставаться:

- код;
- безопасные конфигурационные шаблоны;
- документация;
- структура папок через `.gitkeep`;
- тесты и notebooks без чувствительных данных.

Если реальный ключ уже использовался в локальном проекте, перед публикацией репозитория рекомендуется ротировать ключ в AI Tunnel.

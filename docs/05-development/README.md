# Разработка и тестирование · Wialon MM · Моточасы и простои

[Все разделы](../README.md)

Проверьте parse_motohours на нулевой длительности и пустом поле. Для двух последовательных дат убедитесь, что конец одного периода совпадает с началом следующего.

### Проверка в Woodpecker

Для проверки документации запустите из корня чистой копии с Git, Bash и Python 3.10+ команду `woodpecker-cli exec --local --backend-engine local --pipeline-event manual docs/05-development/woodpecker.yml`. При обновлении исходников сверяйте также профильные тесты проекта. Проверка документов не обращается к сервисам.

[Валидатор](../05-development/check_docs.py) · [Конфигурация Woodpecker](../05-development/woodpecker.yml)

## Проверить по исходникам

- [app/report_parser.py](../../app/report_parser.py)

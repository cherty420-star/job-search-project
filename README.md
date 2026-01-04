# Курсовая работа: Поиск вакансий с подключением БД

## Описание проекта
Система для сбора и анализа вакансий с сайта hh.ru с использованием PostgreSQL.

## Функциональность
1. Сбор данных о компаниях и вакансиях через API HH.ru
2. Хранение данных в PostgreSQL
3. Анализ данных через класс DBManager
4. Интерактивное меню для работы с данными

## Структура проекта
Project3/
├── src/
│ ├── main.py # Точка входа
│ ├── config.py # Конфигурация
│ ├── database/
│ │ ├── db_manager.py # Класс DBManager
│ │ └── db_creator.py # Создание БД
│ ├── api/
│ │ ├── hh_api.py # Работа с API
│ │ └── companies.py # Список компаний
│ └── utils/ # Утилиты
├── requirements.txt # Зависимости
├── .gitignore # Игнорируемые файлы
└── README.md # Документация

## Установка и запуск
1. Установите PostgreSQL и создайте пользователя
2. Клонируйте репозиторий
3. Установите зависимости: `pip install -r requirements.txt`
4. Настройте `config.py` с данными БД
5. Запустите: `python src/main.py`

## Методы класса DBManager
1. `get_companies_and_vacancies_count()` - компании и количество вакансий
2. `get_all_vacancies()` - все вакансии с деталями
3. `get_avg_salary()` - средняя зарплата
4. `get_vacancies_with_higher_salary()` - вакансии с зарплатой выше средней
5. `get_vacancies_with_keyword()` - поиск по ключевому слову
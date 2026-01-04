import sys
import os

# 🔧 ФИКС ДЛЯ WINDOWS: устанавливаем правильную кодировку
if sys.platform == "win32":
    # Для Windows устанавливаем UTF-8
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    os.environ['PYTHONUTF8'] = '1'

import psycopg2
from tabulate import tabulate

POSTGRES_CONFIG = {
    "dbname": "hh_vacancies",
    "user": "postgres",
    "password": "120810",
    "host": "localhost",
    "port": "5432",
    "client_encoding": "UTF8"  # Явно указываем кодировку
}


class DatabaseConsole:
    """Консоль для работы с БД прямо из PyCharm - ИСПРАВЛЕННАЯ ВЕРСИЯ"""

    def __init__(self):
        self.config = POSTGRES_CONFIG  # Используем прямое подключение
        self.conn = None

    def connect(self):
        """Подключение к БД с обработкой ошибок кодировки"""
        try:
            print(f"Попытка подключения к PostgreSQL...")
            print(f"БД: {self.config['dbname']}")
            print(f"Пользователь: {self.config['user']}")
            print(f"Хост: {self.config['host']}:{self.config['port']}")

            # Пробуем подключиться
            self.conn = psycopg2.connect(**self.config)

            # Устанавливаем кодировку соединения
            self.conn.set_client_encoding('UTF8')

            print("✅ Подключение успешно!")
            return True

        except psycopg2.OperationalError as e:
            # Безопасный вывод ошибки (без русских символов)
            error_msg = str(e)
            safe_msg = error_msg.encode('ascii', 'replace').decode('ascii')
            print(f"❌ Ошибка подключения: {safe_msg}")

            # Диагностика
            print("\n🔍 ДИАГНОСТИКА:")
            print("1. Проверьте, запущен ли PostgreSQL 18")
            print("2. Откройте pgAdmin 4 и проверьте подключение")
            print("3. Убедитесь, что БД 'hh_vacancies' существует")
            print(f"4. Проверьте пароль (используется: {self.config['password'][:3]}***)")

            return False

        except Exception as e:
            # Любая другая ошибка
            error_msg = str(e)
            safe_msg = error_msg.encode('ascii', 'replace').decode('ascii')
            print(f"❌ Неизвестная ошибка: {safe_msg}")
            return False

    def execute_query(self, query):
        """Выполнение SQL запроса с безопасным выводом"""
        if not self.conn:
            print("Сначала подключитесь к БД!")
            return

        try:
            cur = self.conn.cursor()
            cur.execute(query)

            # Если это SELECT, показываем результаты
            if query.strip().upper().startswith("SELECT"):
                # Получаем названия колонок
                if cur.description:
                    columns = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()

                    # Безопасный вывод данных
                    if rows:
                        # Преобразуем все данные в строки для безопасного вывода
                        safe_rows = []
                        for row in rows:
                            safe_row = []
                            for item in row:
                                if item is None:
                                    safe_row.append("NULL")
                                elif isinstance(item, str):
                                    # Кодируем русские символы для безопасного вывода
                                    try:
                                        safe_row.append(item)
                                    except UnicodeEncodeError:
                                        safe_row.append(item.encode('utf-8', 'replace').decode('utf-8'))
                                else:
                                    safe_row.append(str(item))
                            safe_rows.append(safe_row)

                        # Выводим таблицу
                        print(tabulate(safe_rows, headers=columns, tablefmt="simple"))
                        print(f"\nНайдено строк: {len(rows)}")
                    else:
                        print("Нет данных")
                else:
                    # Для запросов без результатов (CREATE, INSERT и т.д.)
                    print("Запрос выполнен успешно")
            else:
                # Для INSERT/UPDATE/DELETE
                self.conn.commit()
                print(f"✅ Запрос выполнен. Затронуто строк: {cur.rowcount}")

            cur.close()

        except Exception as e:
            # Безопасный вывод ошибки
            error_msg = str(e)
            safe_msg = error_msg.encode('ascii', 'replace').decode('ascii')
            print(f"❌ Ошибка выполнения запроса: {safe_msg}")

    def show_tables(self):
        """Показать все таблицы"""
        print("\n📋 СПИСОК ТАБЛИЦ:")
        self.execute_query("""
            SELECT 
                table_name as "Таблица",
                (SELECT COUNT(*) FROM information_schema.columns 
                 WHERE table_name = t.table_name) as "Колонок"
            FROM information_schema.tables t
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)

    def show_table_structure(self, table_name):
        """Показать структуру таблицы"""
        print(f"\n📊 СТРУКТУРА ТАБЛИЦЫ '{table_name}':")
        self.execute_query(f"""
            SELECT 
                column_name as "Колонка",
                data_type as "Тип данных",
                is_nullable as "Может быть NULL",
                COALESCE(column_default, '-') as "Значение по умолчанию"
            FROM information_schema.columns
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position;
        """)

    def show_data_sample(self, table_name, limit=5):
        """Показать пример данных из таблицы"""
        print(f"\n📝 ПРИМЕР ДАННЫХ ИЗ '{table_name}' (первые {limit} строк):")
        self.execute_query(f"SELECT * FROM {table_name} LIMIT {limit};")

    def show_statistics(self):
        """Показать статистику БД"""
        print("\n📈 СТАТИСТИКА БАЗЫ ДАННЫХ:")

        queries = [
            ("Количество компаний", "SELECT COUNT(*) FROM employers"),
            ("Количество вакансий", "SELECT COUNT(*) FROM vacancies"),
            ("Вакансии с указанной зарплатой",
             "SELECT COUNT(*) FROM vacancies WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL"),
            ("Средняя минимальная зарплата",
             "SELECT ROUND(AVG(salary_from)) FROM vacancies WHERE salary_from IS NOT NULL"),
            ("Средняя максимальная зарплата",
             "SELECT ROUND(AVG(salary_to)) FROM vacancies WHERE salary_to IS NOT NULL"),
        ]

        for name, query in queries:
            try:
                cur = self.conn.cursor()
                cur.execute(query)
                result = cur.fetchone()[0]
                print(f"  {name}: {result or 0}")
                cur.close()
            except:
                print(f"  {name}: данные недоступны")

    def run_interactive(self):
        """Интерактивный режим"""
        print("=" * 60)
        print("КОНСОЛЬ УПРАВЛЕНИЯ БАЗОЙ ДАННЫХ")
        print("=" * 60)

        # Подключаемся к БД
        if not self.connect():
            print("\nНе удалось подключиться к БД.")
            print("Проверьте:")
            print("1. Запущен ли PostgreSQL 18?")
            print("2. Правильный ли пароль в файле db_console.py?")
            print("3. Существует ли БД 'hh_vacancies'?")
            input("\nНажмите Enter для выхода...")
            return

        commands = {
            '1': ("Показать все таблицы", self.show_tables),
            '2': ("Структура таблицы", lambda: self.show_table_structure(
                input("Введите имя таблицы: "))),
            '3': ("Пример данных из таблицы", lambda: self.show_data_sample(
                input("Введите имя таблицы: "))),
            '4': ("Статистика БД", self.show_statistics),
            '5': ("Выполнить SQL запрос", lambda: self.execute_query(
                input("Введите SQL запрос: "))),
            '6': ("Примеры запросов для курсовой", self.show_example_queries),
            '0': ("Выход", None)
        }

        while True:
            print("\n" + "-" * 50)
            print("МЕНЮ:")
            for key, (desc, _) in commands.items():
                print(f"{key}. {desc}")
            print("-" * 50)

            choice = input("\nВыберите действие: ").strip()

            if choice == '0':
                print("Завершение работы...")
                break

            elif choice in commands:
                _, func = commands[choice]
                if func:
                    try:
                        func()
                    except Exception as e:
                        error_msg = str(e)
                        safe_msg = error_msg.encode('ascii', 'replace').decode('ascii')
                        print(f"Ошибка: {safe_msg}")
                input("\nНажмите Enter чтобы продолжить...")
            else:
                print("Неверный выбор")

        # Закрываем соединение
        if self.conn:
            self.conn.close()
            print("Соединение с БД закрыто")

    def show_example_queries(self):
        """Показать примеры SQL запросов для курсовой"""
        print("\n" + "=" * 60)
        print("ПРИМЕРЫ SQL ЗАПРОСОВ ДЛЯ КУРСОВОЙ")
        print("=" * 60)

        examples = [
            ("1. Все компании и количество вакансий", """
                SELECT e.name, COUNT(v.id) as vacancies_count
                FROM employers e
                LEFT JOIN vacancies v ON e.employer_hh_id = v.employer_hh_id
                GROUP BY e.id, e.name
                ORDER BY vacancies_count DESC;
            """),
            ("2. Все вакансии с деталями", """
                SELECT e.name, v.title, v.salary_from, v.salary_to, v.url
                FROM vacancies v
                JOIN employers e ON v.employer_hh_id = e.employer_hh_id
                ORDER BY e.name, v.title;
            """),
            ("3. Средняя зарплата", """
                SELECT AVG(
                    CASE 
                        WHEN salary_from IS NOT NULL AND salary_to IS NOT NULL 
                            THEN (salary_from + salary_to) / 2.0
                        WHEN salary_from IS NOT NULL THEN salary_from
                        WHEN salary_to IS NOT NULL THEN salary_to
                        ELSE NULL
                    END
                ) as avg_salary
                FROM vacancies;
            """),
            ("4. Вакансии с зарплатой выше средней", """
                WITH avg_salary AS (
                    SELECT AVG(
                        CASE 
                            WHEN salary_from IS NOT NULL AND salary_to IS NOT NULL 
                                THEN (salary_from + salary_to) / 2.0
                            WHEN salary_from IS NOT NULL THEN salary_from
                            WHEN salary_to IS NOT NULL THEN salary_to
                            ELSE NULL
                        END
                    ) as avg_val FROM vacancies
                )
                SELECT e.name, v.title, v.salary_from, v.salary_to
                FROM vacancies v
                JOIN employers e ON v.employer_hh_id = e.employer_hh_id
                WHERE (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0)) / 2 > 
                      (SELECT avg_val FROM avg_salary)
                ORDER BY v.salary_from DESC;
            """),
            ("5. Поиск вакансий по ключевому слову 'Python'", """
                SELECT e.name, v.title, v.salary_from, v.salary_to
                FROM vacancies v
                JOIN employers e ON v.employer_hh_id = e.employer_hh_id
                WHERE v.title ILIKE '%python%' 
                   OR v.requirement ILIKE '%python%'
                ORDER BY e.name, v.title;
            """),
        ]

        for i, (title, query) in enumerate(examples):
            print(f"\n{title}:")
            print("-" * 40)
            print(query.strip())

            if input(f"\nВыполнить запрос {i + 1}? (y/n): ").lower() == 'y':
                print("\nРезультат:")
                self.execute_query(query)
                input("\nНажмите Enter чтобы продолжить...")

        print("\n" + "=" * 60)
        print("КОНЕЦ ПРИМЕРОВ")
        print("=" * 60)


def main():
    """Главная функция"""
    print("Запуск консоли управления БД...")
    print("Версия Python:", sys.version)
    print("Платформа:", sys.platform)

    console = DatabaseConsole()
    console.run_interactive()


if __name__ == "__main__":
    main()
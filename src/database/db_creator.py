import psycopg2
from typing import Dict, Optional


class DBCreator:
    """Класс для создания и заполнения базы данных"""

    def __init__(self, dbname: str, user: str, password: str, host: str = "localhost", port: str = "5432"):
        self.config = {
            'dbname': dbname,
            'user': user,
            'password': password,
            'host': host,
            'port': port
        }

    def create_database(self):
        """Создание базы данных"""
        try:
            # Подключаемся к postgres БД
            temp_config = self.config.copy()
            temp_config['dbname'] = 'postgres'

            conn = psycopg2.connect(**temp_config)
            conn.autocommit = True
            cur = conn.cursor()

            # Проверяем, существует ли БД
            cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{self.config['dbname']}'")
            exists = cur.fetchone()

            if not exists:
                cur.execute(f"CREATE DATABASE {self.config['dbname']}")
                print(f"✅ База данных '{self.config['dbname']}' создана")
            else:
                print(f"✅ База данных '{self.config['dbname']}' уже существует")

            cur.close()
            conn.close()

        except Exception as e:
            print(f"❌ Ошибка создания БД: {e}")
            raise

    def create_tables(self):
        """Создание таблиц"""
        try:
            conn = psycopg2.connect(**self.config)
            cur = conn.cursor()

            # Таблица компаний
            cur.execute("""
                CREATE TABLE IF NOT EXISTS employers (
                    id SERIAL PRIMARY KEY,
                    employer_hh_id INTEGER UNIQUE NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    type VARCHAR(100),
                    site_url VARCHAR(500),
                    description TEXT,
                    area_id INTEGER,
                    area_name VARCHAR(200),
                    open_vacancies INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Таблица вакансий
            cur.execute("""
                CREATE TABLE IF NOT EXISTS vacancies (
                    id SERIAL PRIMARY KEY,
                    vacancy_hh_id INTEGER UNIQUE NOT NULL,
                    employer_hh_id INTEGER REFERENCES employers(employer_hh_id),
                    title VARCHAR(500) NOT NULL,
                    salary_from INTEGER,
                    salary_to INTEGER,
                    currency VARCHAR(10),
                    url VARCHAR(500) NOT NULL,
                    published_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()
            print("✅ Таблицы созданы")

            cur.close()
            conn.close()

        except Exception as e:
            print(f"❌ Ошибка создания таблиц: {e}")
            raise

    def insert_employer(self, employer_data: Dict):
        """Вставка данных о компании"""
        query = """
            INSERT INTO employers (
                employer_hh_id, name, type, site_url, description, 
                area_id, area_name, open_vacancies
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (employer_hh_id) DO UPDATE SET
                name = EXCLUDED.name,
                open_vacancies = EXCLUDED.open_vacancies
        """

        try:
            conn = psycopg2.connect(**self.config)
            cur = conn.cursor()

            area = employer_data.get('area', {})

            cur.execute(query, (
                employer_data.get('id'),
                employer_data.get('name'),
                employer_data.get('type'),
                employer_data.get('site_url'),
                employer_data.get('description'),
                area.get('id'),
                area.get('name'),
                employer_data.get('open_vacancies', 0)
            ))

            conn.commit()
            cur.close()
            conn.close()

        except Exception as e:
            print(f"❌ Ошибка вставки компании: {e}")

    def insert_vacancy(self, vacancy_data: Dict):
        """Вставка данных о вакансии"""
        query = """
            INSERT INTO vacancies (
                vacancy_hh_id, employer_hh_id, title, 
                salary_from, salary_to, currency, url, published_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (vacancy_hh_id) DO UPDATE SET
                title = EXCLUDED.title,
                salary_from = EXCLUDED.salary_from,
                salary_to = EXCLUDED.salary_to
        """

        try:
            conn = psycopg2.connect(**self.config)
            cur = conn.cursor()

            # Получаем зарплату
            salary = vacancy_data.get('salary', {})

            # Получаем работодателя
            employer = vacancy_data.get('employer', {})

            cur.execute(query, (
                vacancy_data.get('id'),
                employer.get('id'),
                vacancy_data.get('name'),
                salary.get('from'),
                salary.get('to'),
                salary.get('currency'),
                vacancy_data.get('url'),
                vacancy_data.get('published_at')
            ))

            conn.commit()
            cur.close()
            conn.close()

        except Exception as e:
            print(f"❌ Ошибка вставки вакансии: {e}")
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any


class DBManager:
    """
    Класс для работы с базой данных PostgreSQL.
    Реализует все 5 методов, требуемых в курсовой работе.
    """

    def __init__(self, dbname: str, user: str, password: str, host: str = "localhost", port: str = "5432"):
        """
        Инициализация подключения к базе данных.
        """
        try:
            self.connection = psycopg2.connect(
                dbname=dbname,
                user=user,
                password=password,
                host=host,
                port=port
            )
            self.connection.autocommit = True
            print(f"✅ Подключение к БД '{dbname}' установлено")

        except psycopg2.OperationalError as e:
            error_msg = str(e)
            print("❌ Ошибка подключения к PostgreSQL!")
            print(f"   Сообщение: {error_msg}")
            raise

        except Exception as e:
            print(f"❌ Неизвестная ошибка при подключении: {type(e).__name__}")
            print(f"   Сообщение: {str(e)}")
            raise

    def get_companies_and_vacancies_count(self) -> List[Dict[str, Any]]:
        """
        Метод 1: Получает список всех компаний и количество вакансий у каждой компании.
        """
        query = """
            SELECT 
                e.name as company_name,
                COUNT(v.id) as vacancies_count
            FROM employers e
            LEFT JOIN vacancies v ON e.employer_hh_id = v.employer_hh_id
            GROUP BY e.id, e.name
            ORDER BY vacancies_count DESC;
        """

        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return result
        except Exception as e:
            print(f"❌ Ошибка в get_companies_and_vacancies_count: {e}")
            return []

    def get_all_vacancies(self) -> List[Dict[str, Any]]:
        """
        Метод 2: Получает список всех вакансий с указанием названия компании,
        названия вакансии и зарплаты и ссылки на вакансию.
        """
        query = """
            SELECT 
                e.name as company_name,
                v.title as vacancy_title,
                v.salary_from,
                v.salary_to,
                v.currency,
                v.url
            FROM vacancies v
            JOIN employers e ON v.employer_hh_id = e.employer_hh_id
            ORDER BY e.name, v.title;
        """

        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query)
                return cursor.fetchall()
        except Exception as e:
            print(f"❌ Ошибка в get_all_vacancies: {e}")
            return []

    def get_avg_salary(self) -> float:
        """
        Метод 3: Получает среднюю зарплата по вакансиям.
        """
        query = """
            SELECT 
                AVG(
                    CASE 
                        WHEN salary_from IS NOT NULL AND salary_to IS NOT NULL 
                            THEN (salary_from + salary_to) / 2.0
                        WHEN salary_from IS NOT NULL 
                            THEN salary_from
                        WHEN salary_to IS NOT NULL 
                            THEN salary_to
                        ELSE NULL
                    END
                ) as average_salary
            FROM vacancies
            WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL;
        """

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchone()
                return float(result[0]) if result[0] else 0.0
        except Exception as e:
            print(f"❌ Ошибка в get_avg_salary: {e}")
            return 0.0

    def get_vacancies_with_higher_salary(self) -> List[Dict[str, Any]]:
        """
        Метод 4: Получает список всех вакансий, у которых зарплата выше средней по всем вакансиям.
        """
        # Получаем среднюю зарплату
        avg_salary = self.get_avg_salary()

        if avg_salary == 0:
            print("⚠️  Нет данных о зарплате для расчета")
            return []

        query = """
            SELECT 
                e.name as company_name,
                v.title as vacancy_title,
                v.salary_from,
                v.salary_to,
                v.currency,
                v.url
            FROM vacancies v
            JOIN employers e ON v.employer_hh_id = e.employer_hh_id
            WHERE (
                CASE 
                    WHEN v.salary_from IS NOT NULL AND v.salary_to IS NOT NULL 
                        THEN (v.salary_from + v.salary_to) / 2.0
                    WHEN v.salary_from IS NOT NULL 
                        THEN v.salary_from
                    WHEN v.salary_to IS NOT NULL 
                        THEN v.salary_to
                    ELSE 0
                END
            ) > %s
            AND (v.salary_from IS NOT NULL OR v.salary_to IS NOT NULL)
            ORDER BY v.salary_from DESC;
        """

        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, (avg_salary,))
                return cursor.fetchall()
        except Exception as e:
            print(f"❌ Ошибка в get_vacancies_with_higher_salary: {e}")
            return []

    def get_vacancies_with_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """
        Метод 5: Получает список всех вакансий, в названии которых содержатся переданные слова.
        """
        query = """
            SELECT 
                e.name as company_name,
                v.title as vacancy_title,
                v.salary_from,
                v.salary_to,
                v.currency,
                v.url
            FROM vacancies v
            JOIN employers e ON v.employer_hh_id = e.employer_hh_id
            WHERE v.title ILIKE %s
            ORDER BY e.name, v.title;
        """

        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                search_pattern = f"%{keyword}%"
                cursor.execute(query, (search_pattern,))
                return cursor.fetchall()
        except Exception as e:
            print(f"❌ Ошибка в get_vacancies_with_keyword: {e}")
            return []

    def close(self):
        """Закрывает соединение с базой данных"""
        if self.connection:
            self.connection.close()
            print("✅ Соединение с БД закрыто")


# Простой тест
if __name__ == "__main__":
    try:
        db = DBManager(
            dbname="hh_vacancies",
            user="postgres",
            password="120810",
            host="localhost",
            port="5432"
        )

        print("Тестирование методов DBManager:")
        print(f"1. Средняя зарплата: {db.get_avg_salary():.0f} руб.")
        print(f"2. Компаний в БД: {len(db.get_companies_and_vacancies_count())}")
        print(f"3. Вакансий выше средней: {len(db.get_vacancies_with_higher_salary())}")

        db.close()

    except Exception as e:
        print(f"Ошибка: {e}")
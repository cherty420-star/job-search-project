"""
Модели данных для базы данных PostgreSQL.
Содержит SQL-запросы для создания таблиц и индексов.
"""

# SQL-запросы для создания таблиц
CREATE_EMPLOYERS_TABLE = """
CREATE TABLE IF NOT EXISTS employers (
    id SERIAL PRIMARY KEY,
    employer_hh_id INTEGER UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(100),
    site_url VARCHAR(500),
    description TEXT,
    branded_description TEXT,
    area_id INTEGER,
    area_name VARCHAR(200),
    open_vacancies INTEGER DEFAULT 0,
    trusted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_VACANCIES_TABLE = """
CREATE TABLE IF NOT EXISTS vacancies (
    id SERIAL PRIMARY KEY,
    vacancy_hh_id INTEGER UNIQUE NOT NULL,
    employer_hh_id INTEGER REFERENCES employers(employer_hh_id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    salary_from INTEGER,
    salary_to INTEGER,
    currency VARCHAR(10),
    gross BOOLEAN,
    area_id INTEGER,
    area_name VARCHAR(200),
    experience VARCHAR(100),
    employment VARCHAR(100),
    schedule VARCHAR(100),
    url VARCHAR(500) NOT NULL,
    alternate_url VARCHAR(500),
    published_at TIMESTAMP,
    created_at TIMESTAMP,
    requirement TEXT,
    responsibility TEXT,
    snippet_requirement TEXT,
    snippet_responsibility TEXT,
    archived BOOLEAN DEFAULT FALSE,
    response_letter_required BOOLEAN DEFAULT FALSE,
    has_test BOOLEAN DEFAULT FALSE,
    test_required BOOLEAN DEFAULT FALSE,
    created_at_db TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_employer FOREIGN KEY (employer_hh_id) 
        REFERENCES employers(employer_hh_id) ON DELETE CASCADE
);
"""

# SQL-запросы для создания индексов
CREATE_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_vacancies_employer ON vacancies(employer_hh_id);",
    "CREATE INDEX IF NOT EXISTS idx_vacancies_salary ON vacancies(salary_from, salary_to);",
    "CREATE INDEX IF NOT EXISTS idx_vacancies_title ON vacancies USING gin(to_tsvector('russian', title));",
    "CREATE INDEX IF NOT EXISTS idx_vacancies_published ON vacancies(published_at DESC);",
    "CREATE INDEX IF NOT EXISTS idx_employers_name ON employers(name);",
    "CREATE INDEX IF NOT EXISTS idx_vacancies_experience ON vacancies(experience);",
    "CREATE INDEX IF NOT EXISTS idx_vacancies_employment ON vacancies(employment);"
]

# SQL-запросы для проверки существования таблиц
CHECK_TABLES_EXIST = """
SELECT EXISTS (
    SELECT FROM information_schema.tables 
    WHERE table_name = %s
);
"""

# SQL-запрос для удаления таблиц (для тестирования)
DROP_TABLES = [
    "DROP TABLE IF EXISTS vacancies CASCADE;",
    "DROP TABLE IF EXISTS employers CASCADE;"
]

# SQL-запросы для получения статистики
GET_TABLE_STATS = """
SELECT 
    (SELECT COUNT(*) FROM employers) as employers_count,
    (SELECT COUNT(*) FROM vacancies) as vacancies_count,
    (SELECT COUNT(*) FROM vacancies WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL) as vacancies_with_salary,
    (SELECT AVG(salary_from) FROM vacancies WHERE salary_from IS NOT NULL) as avg_salary_from,
    (SELECT AVG(salary_to) FROM vacancies WHERE salary_to IS NOT NULL) as avg_salary_to
"""


class DatabaseModels:
    """Класс для управления моделями данных базы данных"""

    @staticmethod
    def get_create_queries() -> list:
        """
        Возвращает список SQL-запросов для создания таблиц и индексов
        :return: Список SQL-запросов
        """
        return [
            CREATE_EMPLOYERS_TABLE,
            CREATE_VACANCIES_TABLE,
            *CREATE_INDEXES
        ]

    @staticmethod
    def get_table_names() -> tuple:
        """
        Возвращает кортеж с именами таблиц
        :return: (employers_table, vacancies_table)
        """
        return ("employers", "vacancies")

    @staticmethod
    def get_employer_insert_query() -> str:
        """
        Возвращает SQL-запрос для вставки данных о компании
        :return: SQL-запрос INSERT
        """
        return """
        INSERT INTO employers (
            employer_hh_id, name, type, site_url, description, 
            branded_description, area_id, area_name, open_vacancies, trusted
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (employer_hh_id) DO UPDATE SET
            name = EXCLUDED.name,
            open_vacancies = EXCLUDED.open_vacancies,
            description = EXCLUDED.description,
            updated_at = CURRENT_TIMESTAMP
        RETURNING id;
        """

    @staticmethod
    def get_vacancy_insert_query() -> str:
        """
        Возвращает SQL-запрос для вставки данных о вакансии
        :return: SQL-запрос INSERT
        """
        return """
        INSERT INTO vacancies (
            vacancy_hh_id, employer_hh_id, title, salary_from, salary_to,
            currency, gross, area_id, area_name, experience, employment,
            schedule, url, alternate_url, published_at, created_at,
            requirement, responsibility, snippet_requirement,
            snippet_responsibility, archived, response_letter_required,
            has_test, test_required
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (vacancy_hh_id) DO UPDATE SET
            title = EXCLUDED.title,
            salary_from = EXCLUDED.salary_from,
            salary_to = EXCLUDED.salary_to,
            archived = EXCLUDED.archived,
            updated_at = CURRENT_TIMESTAMP
        RETURNING id;
        """

    @staticmethod
    def get_select_queries() -> dict:
        """
        Возвращает словарь с SQL-запросами для выборки данных
        :return: Словарь SQL-запросов
        """
        return {
            'companies_with_counts': """
                SELECT 
                    e.name as company_name,
                    COUNT(v.vacancy_hh_id) as vacancies_count,
                    e.open_vacancies as api_vacancies_count,
                    e.employer_hh_id
                FROM employers e
                LEFT JOIN vacancies v ON e.employer_hh_id = v.employer_hh_id
                GROUP BY e.employer_hh_id, e.name, e.open_vacancies
                ORDER BY vacancies_count DESC, e.name;
            """,
            'all_vacancies': """
                SELECT 
                    e.name as company_name,
                    v.title,
                    v.salary_from,
                    v.salary_to,
                    v.currency,
                    v.url,
                    v.experience,
                    v.employment,
                    v.area_name
                FROM vacancies v
                JOIN employers e ON v.employer_hh_id = e.employer_hh_id
                WHERE v.archived = FALSE
                ORDER BY 
                    CASE 
                        WHEN v.salary_from IS NOT NULL THEN v.salary_from 
                        ELSE 0 
                    END DESC,
                    e.name, v.title;
            """,
            'avg_salary': """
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
                    ) as avg_salary
                FROM vacancies
                WHERE (salary_from IS NOT NULL OR salary_to IS NOT NULL)
                  AND archived = FALSE
                  AND currency IN ('RUR', 'RUB', 'руб.');
            """,
            'vacancies_with_keyword': """
                SELECT DISTINCT
                    e.name as company_name,
                    v.title,
                    v.salary_from,
                    v.salary_to,
                    v.currency,
                    v.url,
                    v.experience,
                    v.requirement
                FROM vacancies v
                JOIN employers e ON v.employer_hh_id = e.employer_hh_id
                WHERE (LOWER(v.title) LIKE LOWER(%s)
                   OR LOWER(v.requirement) LIKE LOWER(%s)
                   OR LOWER(v.snippet_requirement) LIKE LOWER(%s))
                AND v.archived = FALSE
                ORDER BY e.name, v.title;
            """
        }
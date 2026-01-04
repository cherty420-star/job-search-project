import requests
import time
from typing import Dict, List, Optional


class HHAPI:
    """Класс для работы с API HH.ru"""

    BASE_URL = "https://api.hh.ru/"

    def __init__(self, user_agent: str = None):
        self.session = requests.Session()

        # ⚠️ ВАЖНО: HH.ru требует User-Agent или HH-User-Agent
        # Используем ваш email или фиктивный
        default_agent = "CourseworkApp/1.0 (andrey@example.com)"

        self.session.headers.update({
            "User-Agent": user_agent or default_agent,
            "HH-User-Agent": user_agent or default_agent  # Двойная защита
        })

    def get_employer(self, employer_id: int) -> Optional[Dict]:
        """Получить информацию о компании"""
        url = f"{self.BASE_URL}employers/{employer_id}"

        try:
            time.sleep(0.1)  # Уважаем лимиты API
            response = self.session.get(url, timeout=10)

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 400:
                print(f"❌ Ошибка 400: Неверный запрос. Проверьте заголовки.")
                print(f"   Используется User-Agent: {self.session.headers.get('User-Agent')}")
                return None
            elif response.status_code == 404:
                print(f"❌ Компания {employer_id} не найдена")
                return None
            else:
                print(f"❌ Ошибка {response.status_code} для компании {employer_id}")
                return None

        except Exception as e:
            print(f"❌ Ошибка запроса компании {employer_id}: {e}")
            return None

    def get_vacancies(self, employer_id: int, per_page: int = 20) -> List[Dict]:
        """Получить вакансии компании"""
        url = f"{self.BASE_URL}vacancies"
        vacancies = []
        page = 0

        while True:
            try:
                time.sleep(0.2)  # Уважаем лимиты API

                params = {
                    'employer_id': employer_id,
                    'per_page': per_page,
                    'page': page,
                    'only_with_salary': True  # Только вакансии с зарплатой
                }

                response = self.session.get(url, params=params, timeout=10)

                if response.status_code != 200:
                    if response.status_code == 400:
                        print(f"❌ Ошибка 400 в запросе вакансий. Проверьте параметры.")
                    break

                data = response.json()
                items = data.get('items', [])
                vacancies.extend(items)

                # Проверяем пагинацию
                pages = data.get('pages', 1)
                if page >= pages - 1 or page >= 2:  # Ограничим 3 страницы
                    break

                page += 1

            except Exception as e:
                print(f"❌ Ошибка запроса вакансий: {e}")
                break

        return vacancies

    def search_vacancies_by_company_name(self, company_name: str) -> List[Dict]:
        """Альтернативный способ: поиск вакансий по названию компании"""
        url = f"{self.BASE_URL}vacancies"

        params = {
            'text': company_name,
            'per_page': 20,
            'only_with_salary': True
        }

        try:
            time.sleep(0.2)
            response = self.session.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json().get('items', [])
            else:
                print(f"❌ Ошибка {response.status_code} при поиске вакансий")
                return []

        except Exception as e:
            print(f"❌ Ошибка поиска вакансий: {e}")
            return []
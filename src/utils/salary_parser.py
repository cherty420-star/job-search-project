"""
Утилиты для парсинга и обработки данных о зарплате из API HH.ru.
"""

from typing import Dict, Optional, Tuple, Any


class SalaryParser:
    """Класс для парсинга и обработки данных о зарплате"""

    # Курсы валют к рублю (можно обновлять через API ЦБ РФ)
    CURRENCY_RATES = {
        "RUR": 1.0,  # Российский рубль (старый код)
        "RUB": 1.0,  # Российский рубль
        "руб.": 1.0,  # Российский рубль (текстовый)
        "USD": 95.0,  # Доллар США (примерный курс)
        "EUR": 102.0,  # Евро (примерный курс)
        "KZT": 0.20,  # Казахстанский тенге
        "BYR": 30.0,  # Белорусский рубль (старый)
        "BYN": 30.0,  # Белорусский рубль
        "UAH": 2.5,  # Украинская гривна
        "AZN": 55.0,  # Азербайджанский манат
        "KGS": 1.0,  # Киргизский сом (примерно)
        "GEL": 35.0  # Грузинский лари
    }

    @staticmethod
    def parse_salary(salary_data: Optional[Dict]) -> Tuple[Optional[int], Optional[int], Optional[str], Optional[bool]]:
        """
        Парсит данные о зарплате из API HH.ru

        :param salary_data: Словарь с данными о зарплате из API
        :return: Кортеж (salary_from, salary_to, currency, gross)
        """
        if not salary_data:
            return None, None, None, None

        salary_from = salary_data.get('from')
        salary_to = salary_data.get('to')
        currency = salary_data.get('currency')
        gross = salary_data.get('gross')  # True - зарплата до вычета налогов, False - после

        # Проверяем корректность значений
        if salary_from is not None and salary_from <= 0:
            salary_from = None
        if salary_to is not None and salary_to <= 0:
            salary_to = None

        return salary_from, salary_to, currency, gross

    @staticmethod
    def convert_to_rub(salary: Optional[int], currency: Optional[str]) -> Optional[float]:
        """
        Конвертирует зарплату в рубли

        :param salary: Сумма зарплаты
        :param currency: Валюта
        :return: Сумма в рублях или None
        """
        if salary is None or currency is None:
            return None

        rate = SalaryParser.CURRENCY_RATES.get(currency.upper())
        if rate is None:
            # Если валюта не найдена, возвращаем исходное значение
            # В реальном проекте здесь можно добавить логирование
            return float(salary)

        return salary * rate

    @staticmethod
    def calculate_average_salary(salary_from: Optional[int], salary_to: Optional[int]) -> Optional[float]:
        """
        Рассчитывает среднюю зарплату

        :param salary_from: Минимальная зарплата
        :param salary_to: Максимальная зарплата
        :return: Средняя зарплата или None
        """
        if salary_from is not None and salary_to is not None:
            return (salary_from + salary_to) / 2.0
        elif salary_from is not None:
            return float(salary_from)
        elif salary_to is not None:
            return float(salary_to)
        else:
            return None

    @staticmethod
    def format_salary(salary_from: Optional[int], salary_to: Optional[int],
                      currency: Optional[str], gross: Optional[bool] = None) -> str:
        """
        Форматирует зарплату в читаемый вид

        :param salary_from: Минимальная зарплата
        :param salary_to: Максимальная зарплата
        :param currency: Валюта
        :param gross: Указание на "грязную" или "чистую" зарплату
        :return: Отформатированная строка
        """
        if salary_from is None and salary_to is None:
            return "не указана"

        currency_symbol = SalaryParser.get_currency_symbol(currency)

        if salary_from is not None and salary_to is not None:
            formatted = f"{salary_from:,} – {salary_to:,} {currency_symbol}"
        elif salary_from is not None:
            formatted = f"от {salary_from:,} {currency_symbol}"
        elif salary_to is not None:
            formatted = f"до {salary_to:,} {currency_symbol}"
        else:
            return "не указана"

        # Добавляем информацию о налогах
        if gross is not None:
            if gross:
                formatted += " (до вычета налогов)"
            else:
                formatted += " (на руки)"

        return formatted

    @staticmethod
    def get_currency_symbol(currency: Optional[str]) -> str:
        """
        Возвращает символ или сокращение валюты

        :param currency: Код валюты
        :return: Символ валюты
        """
        symbols = {
            "RUR": "₽",
            "RUB": "₽",
            "руб.": "₽",
            "USD": "$",
            "EUR": "€",
            "KZT": "₸",
            "BYN": "Br",
            "UAH": "₴",
            "AZN": "₼",
            "KGS": "с",
            "GEL": "₾"
        }

        if currency is None:
            return "₽"

        return symbols.get(currency.upper(), currency)

    @staticmethod
    def analyze_salary_range(salary_from: Optional[int], salary_to: Optional[int],
                             currency: Optional[str]) -> Dict[str, Any]:
        """
        Анализирует диапазон зарплат и возвращает метаданные

        :param salary_from: Минимальная зарплата
        :param salary_to: Максимальная зарплата
        :param currency: Валюта
        :return: Словарь с метаданными о зарплате
        """
        result = {
            "has_salary": salary_from is not None or salary_to is not None,
            "has_range": salary_from is not None and salary_to is not None,
            "currency": currency,
            "average": None,
            "in_rub": None,
            "formatted": SalaryParser.format_salary(salary_from, salary_to, currency)
        }

        # Рассчитываем среднюю зарплату
        avg_salary = SalaryParser.calculate_average_salary(salary_from, salary_to)
        if avg_salary is not None:
            result["average"] = avg_salary

            # Конвертируем в рубли
            if currency and currency.upper() != "RUB" and currency.upper() != "RUR":
                result["in_rub"] = SalaryParser.convert_to_rub(int(avg_salary), currency)
            else:
                result["in_rub"] = avg_salary

        # Определяем уровень зарплаты (для классификации)
        if result["in_rub"] is not None:
            rub_salary = result["in_rub"]
            if rub_salary < 50000:
                result["level"] = "низкий"
            elif rub_salary < 100000:
                result["level"] = "средний"
            elif rub_salary < 200000:
                result["level"] = "высокий"
            else:
                result["level"] = "очень высокий"

        return result

    @staticmethod
    def validate_salary_data(salary_data: Dict) -> bool:
        """
        Проверяет корректность данных о зарплате

        :param salary_data: Словарь с данными о зарплате
        :return: True если данные корректны, False в противном случае
        """
        # Проверяем обязательные поля
        if not isinstance(salary_data, dict):
            return False

        # Проверяем корректность значений
        salary_from = salary_data.get('from')
        salary_to = salary_data.get('to')

        if salary_from is not None:
            if not isinstance(salary_from, (int, float)) or salary_from < 0:
                return False

        if salary_to is not None:
            if not isinstance(salary_to, (int, float)) or salary_to < 0:
                return False

        # Проверяем, что from <= to если оба указаны
        if salary_from is not None and salary_to is not None:
            if salary_from > salary_to:
                return False

        # Проверяем валюту
        currency = salary_data.get('currency')
        if currency is not None and not isinstance(currency, str):
            return False

        return True


# Функции для удобного импорта
def parse_salary_from_api(api_response: Dict) -> Tuple:
    """
    Упрощенная функция для парсинга зарплаты из API

    :param api_response: Ответ API с данными о вакансии
    :return: (salary_from, salary_to, currency, gross)
    """
    salary_data = api_response.get('salary')
    return SalaryParser.parse_salary(salary_data)


def format_salary_for_display(vacancy: Dict) -> str:
    """
    Форматирует зарплату для отображения в интерфейсе

    :param vacancy: Словарь с данными о вакансии
    :return: Отформатированная строка с зарплатой
    """
    salary_from = vacancy.get('salary_from')
    salary_to = vacancy.get('salary_to')
    currency = vacancy.get('currency')
    gross = vacancy.get('gross')

    return SalaryParser.format_salary(salary_from, salary_to, currency, gross)


def analyze_vacancy_salary(vacancy: Dict) -> Dict:
    """
    Анализирует зарплату вакансии

    :param vacancy: Словарь с данными о вакансии
    :return: Словарь с анализом зарплаты
    """
    salary_from = vacancy.get('salary_from')
    salary_to = vacancy.get('salary_to')
    currency = vacancy.get('currency')

    return SalaryParser.analyze_salary_range(salary_from, salary_to, currency)


if __name__ == "__main__":
    # Тестирование модуля
    print("Тестирование модуля salary_parser.py")
    print("-" * 50)

    # Примеры данных из API
    test_salaries = [
        {"from": 100000, "to": 150000, "currency": "RUR", "gross": True},
        {"from": 80000, "to": None, "currency": "RUB", "gross": False},
        {"from": None, "to": 120000, "currency": "USD", "gross": None},
        {"from": 50000, "to": 50000, "currency": "EUR", "gross": True},
        None,
        {"from": -1000, "to": 50000, "currency": "RUB", "gross": True},  # Некорректные данные
        {"from": 150000, "to": 100000, "currency": "RUB", "gross": True},  # Некорректный диапазон
    ]

    for i, salary_data in enumerate(test_salaries, 1):
        print(f"\nПример {i}:")
        print(f"  Входные данные: {salary_data}")

        # Парсинг
        salary_from, salary_to, currency, gross = SalaryParser.parse_salary(salary_data)
        print(f"  Парсинг: from={salary_from}, to={salary_to}, currency={currency}, gross={gross}")

        # Форматирование
        formatted = SalaryParser.format_salary(salary_from, salary_to, currency, gross)
        print(f"  Форматирование: {formatted}")

        # Анализ
        if salary_from is not None or salary_to is not None:
            analysis = SalaryParser.analyze_salary_range(salary_from, salary_to, currency)
            print(f"  Анализ: {analysis}")

        # Валидация
        if salary_data and isinstance(salary_data, dict):
            is_valid = SalaryParser.validate_salary_data(salary_data)
            print(f"  Валидность: {'Да' if is_valid else 'Нет'}")

    print("\n" + "=" * 50)
    print("Тестирование завершено")
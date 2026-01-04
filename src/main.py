import sys
import os

# Добавляем путь для импорта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DB_CONFIG, API_CONFIG
from database.db_creator import DBCreator
from database.db_manager import DBManager
from api.hh_api import HHAPI
from api.companies import COMPANIES


def format_salary(salary_from, salary_to, currency):
    """
    Безопасное форматирование зарплаты для вывода
    """
    try:
        # Обрабатываем None значения
        salary_from_val = salary_from if salary_from is not None else 0
        salary_to_val = salary_to if salary_to is not None else 0
        currency_val = currency if currency else 'руб.'

        if salary_from_val > 0 and salary_to_val > 0:
            return f"{salary_from_val:,} - {salary_to_val:,} {currency_val}"
        elif salary_from_val > 0:
            return f"от {salary_from_val:,} {currency_val}"
        elif salary_to_val > 0:
            return f"до {salary_to_val:,} {currency_val}"
        else:
            return "не указана"
    except Exception:
        return "ошибка формата"


def setup_database():
    """Настройка базы данных"""
    print("=" * 60)
    print("НАСТРОЙКА БАЗЫ ДАННЫХ")
    print("=" * 60)

    try:
        # Создаем БД и таблицы
        db_creator = DBCreator(**DB_CONFIG)
        db_creator.create_database()
        db_creator.create_tables()

        # Загружаем данные с HH.ru
        print("\n📥 ЗАГРУЗКА ДАННЫХ С HH.RU...")
        api = HHAPI(user_agent=API_CONFIG["user_agent"])

        loaded_companies = 0
        loaded_vacancies = 0

        for i, company in enumerate(COMPANIES[:10], 1):  # Первые 10 компаний
            print(f"\n[{i}/10] Загрузка: {company['name']}")

            # Получаем данные компании
            employer_data = api.get_employer(company['hh_id'])
            if employer_data:
                db_creator.insert_employer(employer_data)
                loaded_companies += 1
                print(f"   ✅ Компания загружена")

                # Получаем вакансии компании
                vacancies = api.get_vacancies(
                    company['hh_id'],
                    per_page=API_CONFIG["per_page"]
                )

                if vacancies:
                    print(f"   📋 Найдено вакансий: {len(vacancies)}")

                    # Сохраняем вакансии
                    for vacancy in vacancies[:50]:  # Ограничим 50 вакансий на компанию
                        db_creator.insert_vacancy(vacancy)
                        loaded_vacancies += 1

                    print(f"   💾 Сохранено вакансий: {min(50, len(vacancies))}")
                else:
                    print(f"   ⚠️  Вакансий не найдено")
            else:
                print(f"   ❌ Не удалось загрузить данные компании")

        print("\n" + "=" * 60)
        print(f"✅ ЗАГРУЗКА ЗАВЕРШЕНА!")
        print(f"   Загружено компаний: {loaded_companies}")
        print(f"   Загружено вакансий: {loaded_vacancies}")
        print("=" * 60)

        return loaded_companies > 0  # Возвращаем True если хоть одна компания загружена

    except Exception as e:
        print(f"\n❌ Ошибка настройки БД: {e}")
        import traceback
        traceback.print_exc()
        return False


def create_test_data():
    """Создание тестовых данных если API не работает"""
    print("\n🔄 СОЗДАНИЕ ТЕСТОВЫХ ДАННЫХ...")

    try:
        db_creator = DBCreator(**DB_CONFIG)

        # Тестовые компании
        test_companies = [
            (1, 'Яндекс', 'IT', 150000, 250000),
            (2, 'Сбер', 'Банк', 120000, 220000),
            (3, 'Тинькофф', 'Банк', 130000, 230000),
            (4, 'VK', 'IT', 110000, 210000),
            (5, 'Альфа-Банк', 'Банк', 100000, 200000),
            (6, 'WILDBERRIES', 'Ритейл', 90000, 180000),
            (7, 'Авито', 'IT', 95000, 190000),
            (8, 'OZON', 'Ритейл', 85000, 170000),
            (9, 'МТС', 'Телеком', 80000, 160000),
            (10, 'Газпром', 'Энергетика', 150000, 300000)
        ]

        # Тестовые вакансии
        test_vacancies = []
        vacancy_id = 1000

        for company_id, company_name, company_type, avg_from, avg_to in test_companies:
            # Добавляем компанию
            employer_data = {
                'id': company_id,
                'name': company_name,
                'type': company_type,
                'site_url': f'https://{company_name.lower()}.ru',
                'description': f'Тестовая компания {company_name}',
                'area': {'id': 1, 'name': 'Москва'},
                'open_vacancies': 10
            }
            db_creator.insert_employer(employer_data)

            # Создаем вакансии для компании
            job_titles = [
                'Python разработчик',
                'Java разработчик',
                'Frontend разработчик',
                'Data Scientist',
                'DevOps инженер',
                'Аналитик данных',
                'Менеджер проектов',
                'Системный администратор',
                'Тестировщик',
                'Дизайнер'
            ]

            for i, title in enumerate(job_titles):
                vacancy_id += 1
                salary_from = avg_from - 20000 + (i * 5000)
                salary_to = avg_to - 20000 + (i * 5000)

                vacancy_data = {
                    'id': vacancy_id,
                    'employer': {'id': company_id},
                    'name': f'{title} в {company_name}',
                    'salary': {
                        'from': salary_from,
                        'to': salary_to,
                        'currency': 'RUB'
                    },
                    'url': f'https://hh.ru/vacancy/{vacancy_id}',
                    'published_at': '2024-01-01T12:00:00+0300'
                }

                db_creator.insert_vacancy(vacancy_data)
                test_vacancies.append(vacancy_data)

        print(f"✅ Создано компаний: {len(test_companies)}")
        print(f"✅ Создано вакансий: {len(test_vacancies)}")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"❌ Ошибка создания тестовых данных: {e}")
        return False


def show_menu():
    """Показывает меню и обрабатывает выбор пользователя"""
    db_manager = None

    try:
        db_manager = DBManager(**DB_CONFIG)

        while True:
            print("\n" + "=" * 60)
            print("МЕНЮ УПРАВЛЕНИЯ ВАКАНСИЯМИ")
            print("=" * 60)
            print("1. 📊 Компании и количество вакансий")
            print("2. 📋 Все вакансии")
            print("3. 💰 Средняя зарплата")
            print("4. 📈 Вакансии с зарплатой выше средней")
            print("5. 🔍 Поиск вакансий по ключевому слову")
            print("6. 📊 Статистика базы данных")
            print("7. 🔄 Перезагрузить данные")
            print("0. 🚪 Выход")
            print("=" * 60)

            choice = input("Выберите пункт меню: ").strip()

            if choice == "1":
                print("\n📊 КОМПАНИИ И КОЛИЧЕСТВО ВАКАНСИЙ:")
                companies = db_manager.get_companies_and_vacancies_count()
                if companies:
                    print(f"   Всего компаний: {len(companies)}")
                    print("-" * 40)
                    for company in companies:
                        print(f"   • {company['company_name']}: {company['vacancies_count']} вакансий")
                else:
                    print("   ❌ Нет данных о компаниях")

            elif choice == "2":
                print("\n📋 ВСЕ ВАКАНСИИ (первые 10):")
                vacancies = db_manager.get_all_vacancies()
                if vacancies:
                    print(f"   Всего вакансий: {len(vacancies)}")
                    print("-" * 60)
                    for i, vacancy in enumerate(vacancies[:10], 1):
                        salary = format_salary(
                            vacancy['salary_from'],
                            vacancy['salary_to'],
                            vacancy['currency']
                        )

                        print(f"   {i}. {vacancy['company_name']}")
                        print(f"      🏢 {vacancy['vacancy_title']}")
                        print(f"      💰 {salary}")

                        # Обрезаем длинную ссылку
                        url = vacancy['url']
                        if len(url) > 80:
                            url = url[:77] + "..."
                        print(f"      🔗 {url}")
                        print()
                else:
                    print("   ❌ Нет данных о вакансиях")

            elif choice == "3":
                print("\n💰 СРЕДНЯЯ ЗАРПЛАТА:")
                avg_salary = db_manager.get_avg_salary()
                if avg_salary > 0:
                    print(f"   Средняя зарплата: {avg_salary:,.0f} руб.")

                    # Дополнительная статистика
                    with db_manager.connection.cursor() as cur:
                        cur.execute(
                            "SELECT COUNT(*) FROM vacancies WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL")
                        with_salary = cur.fetchone()[0]
                        cur.execute("SELECT COUNT(*) FROM vacancies")
                        total = cur.fetchone()[0]
                        print(f"   Вакансий с указанной зарплатой: {with_salary} из {total}")
                else:
                    print("   ❌ Нет данных о зарплате")

            elif choice == "4":
                print("\n📈 ВАКАНСИИ С ЗАРПЛАТОЙ ВЫШЕ СРЕДНЕЙ:")
                high_salary = db_manager.get_vacancies_with_higher_salary()
                if high_salary:
                    print(f"   Найдено вакансий: {len(high_salary)}")
                    print("-" * 60)
                    for i, vacancy in enumerate(high_salary[:5], 1):
                        salary = format_salary(
                            vacancy['salary_from'],
                            vacancy['salary_to'],
                            vacancy['currency']
                        )
                        print(f"   {i}. {vacancy['company_name']}")
                        print(f"      🏢 {vacancy['vacancy_title']}")
                        print(f"      💰 {salary}")
                        print()
                else:
                    print("   ❌ Нет вакансий с зарплатой выше средней")

            elif choice == "5":
                keyword = input("\n🔍 Введите ключевое слово для поиска: ").strip()
                if keyword:
                    print(f"\nПоиск вакансий по запросу '{keyword}':")
                    vacancies = db_manager.get_vacancies_with_keyword(keyword)
                    if vacancies:
                        print(f"   Найдено вакансий: {len(vacancies)}")
                        print("-" * 40)
                        for i, vacancy in enumerate(vacancies[:5], 1):
                            salary = format_salary(
                                vacancy['salary_from'],
                                vacancy['salary_to'],
                                vacancy['currency']
                            )

                            if salary != "не указана":
                                print(f"   {i}. {vacancy['company_name']} - {vacancy['vacancy_title']}")
                                print(f"      💰 {salary}")
                            else:
                                print(f"   {i}. {vacancy['company_name']} - {vacancy['vacancy_title']}")
                    else:
                        print("   ❌ Вакансий не найдено")
                else:
                    print("   ❌ Ключевое слово не введено")

            elif choice == "6":
                print("\n📊 СТАТИСТИКА БАЗЫ ДАННЫХ:")
                with db_manager.connection.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM employers;")
                    companies_count = cur.fetchone()[0]

                    cur.execute("SELECT COUNT(*) FROM vacancies;")
                    vacancies_count = cur.fetchone()[0]

                    cur.execute(
                        "SELECT COUNT(*) FROM vacancies WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL;")
                    with_salary = cur.fetchone()[0]

                    cur.execute("SELECT COUNT(DISTINCT employer_hh_id) FROM vacancies;")
                    companies_with_vacancies = cur.fetchone()[0]

                    print(f"   • Компаний в базе: {companies_count}")
                    print(f"   • Вакансий в базе: {vacancies_count}")
                    print(f"   • Вакансий с зарплатой: {with_salary}")
                    print(f"   • Компаний с вакансиями: {companies_with_vacancies}")

                    if companies_count > 0:
                        cur.execute("""
                            SELECT e.name, COUNT(v.id) as count
                            FROM employers e
                            LEFT JOIN vacancies v ON e.employer_hh_id = v.employer_hh_id
                            GROUP BY e.id, e.name
                            ORDER BY count DESC
                            LIMIT 3;
                        """)
                        top_companies = cur.fetchall()
                        print("\n   🏆 ТОП-3 КОМПАНИИ ПО ВАКАНСИЯМ:")
                        for company, count in top_companies:
                            print(f"     - {company}: {count} вакансий")

            elif choice == "7":
                print("\n🔄 ПЕРЕЗАГРУЗКА ДАННЫХ")
                print("1. Загрузить данные с HH.ru")
                print("2. Создать тестовые данные")
                print("3. Отмена")

                sub_choice = input("Выберите: ").strip()

                if sub_choice == "1":
                    db_manager.close()
                    if setup_database():
                        db_manager = DBManager(**DB_CONFIG)
                        print("✅ Данные успешно загружены")
                    else:
                        print("⚠️  Не удалось загрузить данные")
                        db_manager = DBManager(**DB_CONFIG)

                elif sub_choice == "2":
                    db_manager.close()
                    if create_test_data():
                        db_manager = DBManager(**DB_CONFIG)
                        print("✅ Тестовые данные созданы")
                    else:
                        print("⚠️  Не удалось создать тестовые данные")
                        db_manager = DBManager(**DB_CONFIG)

                else:
                    print("Отменено")

            elif choice == "0":
                print("\n🚪 Завершение работы...")
                break

            else:
                print("\n❌ Неверный выбор. Попробуйте снова.")

            if choice != "7":  # Не запрашиваем нажатие Enter при перезагрузке
                input("\nНажмите Enter чтобы продолжить...")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

    finally:
        if db_manager:
            db_manager.close()


def main():
    """Главная функция программы"""
    print("=" * 60)
    print("КУРСОВАЯ РАБОТА: ПОИСК ВАКАНСИЙ С ПОДКЛЮЧЕНИЕМ БД")
    print("=" * 60)

    # Проверяем, есть ли данные в БД
    try:
        test_db = DBManager(**DB_CONFIG)
        with test_db.connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM employers;")
            companies_count = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM vacancies;")
            vacancies_count = cur.fetchone()[0]

            if companies_count == 0 or vacancies_count == 0:
                print("\n⚠️  База данных пустая или содержит мало данных.")
                print("   Выберите способ загрузки данных:")
                print("   1. Загрузить с HH.ru (требует интернет)")
                print("   2. Создать тестовые данные")
                print("   3. Продолжить с текущими данными")

                choice = input("Ваш выбор (1-3): ").strip()

                if choice == "1":
                    test_db.close()
                    if not setup_database():
                        print("⚠️  Не удалось загрузить данные с HH.ru")
                        if input("Создать тестовые данные? (y/n): ").lower() == 'y':
                            create_test_data()
                elif choice == "2":
                    test_db.close()
                    create_test_data()
                else:
                    print("Продолжаем с текущими данными...")
            else:
                print(f"\n✅ В базе данных:")
                print(f"   • Компаний: {companies_count}")
                print(f"   • Вакансий: {vacancies_count}")

        test_db.close()

    except Exception as e:
        print(f"\n❌ Ошибка проверки БД: {e}")
        print("   Создаю тестовые данные...")
        create_test_data()

    # Запускаем меню
    show_menu()

    print("\n" + "=" * 60)
    print("ПРОГРАММА ЗАВЕРШЕНА")
    print("=" * 60)


if __name__ == "__main__":
    main()
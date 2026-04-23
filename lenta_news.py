# Парсинг архива новостей с lenta.ru и сохранение его в csv или json формате

import sys, time
import requests, csv, json
import argparse
from pathlib import Path
from datetime import date, timedelta
from bs4 import BeautifulSoup

url_main = r'https://lenta.ru'                  # адрес lenta.ru
headers = {                                     # заголовки для requests.get
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,...',
    'Connection': 'keep-alive'
}

# парсер аргументов командной строки
def parse_arguments():
    parser = argparse.ArgumentParser(
        description='Утилита для скачивания ссылок и описаний новостей из архива lenta.ru и сохранение его в csv | json',
        epilog=r'Пример использования: python lenta_news.py -s 2026/03/21 -e 2025/03/01 -m json -p "D:\_MY_SOFT\_PythonProj\book_lessons\news_parser\news" -r 1 -t 60'
    )

    # аргументы

    parser.add_argument(
        '-s', '--start',
        type=date.fromisoformat,
        default=date.today() - timedelta(days=1),
        help='Наибольшая дата, с которой начинается скачивание новостей.\n' \
        'По мере скачивания даты будут уменьшаться до даты --end. Дата в ISO‑формате ГГГГ-ММ-ДД.'
    )

    parser.add_argument(
        '-e', '--end',
        type=date.fromisoformat,        
        default=date.today() - timedelta(days=90),
        help='Наименьшая дата, до которой будут скачаны новости'
    )

    parser.add_argument(
        '-m', '--method',
        choices=['json', 'csv'],
        default='json',
        help='Метод для сохранения новостей: json, csv'
    )

    parser.add_argument(
        '-p', '--path',
        type=Path,
        default=r'D:\_MY_SOFT\_PythonProj\book_lessons\news_parser\news',
        help='Путь для сохранения новостей'
    )

    parser.add_argument(
        '-r', '--response_sleep',
        type=int,
        default=1,
        help='Время задержки (сек) между обращениями к серверу.'
    )
    
    parser.add_argument(
        '-t', '--timeout',
        type=int,
        default=60,
        help='Максимальное время ожидания ответа от url (сек).'
    )

    return parser

# возвращает список дат с _start_date по _end_date
def get_dates_list(_start_date, _end_date):
    list_dates = []
    current_date = _start_date
    while current_date >= _end_date:
        list_dates.append(current_date.strftime('%Y/%m/%d'))
        current_date -= timedelta(days=1)

    return list_dates

# возвращает строку адреса из кнопки Дальше на странце
def get_next_page_url(page_html):
    soup = BeautifulSoup(page_html, 'html.parser')    
    btns_nav = soup.select('a[class^="loadmore js-loadmore _two-buttons"]')

    if '_disabled' not in btns_nav[1]['class']:
        return btns_nav[1]['href']
    
    return None

# парсит html страницу, возвращает список списков новостей из основного блока
# возвращаемый список словарей: 
# [{'title': title, 'date': дата, 'category': мир,эконосмика,..., 'url': url_новости}, ...]
def parse_news(_url, page_html, _date):
    news = [] # возвращаемый список словарей
    soup = BeautifulSoup(page_html, 'html.parser')
    li = soup.find_all('li', class_ = 'archive-page__item _news')

    for l in li:
        title = l.find('h3').text
        dt = l.select('div > time')[0].text
        date_time = f'{_date} {dt}'

        try:
            category = l.select('div > span')[0].text
        except IndexError as e:
            print(f'parse_news({_url}, page_html, _date): exxception: {e}')
            category = ''

        url = f'{_url}{l.find('a')['href']}'
        news.append({'title': title,
                     'date': date_time,
                     'category': category,
                     'url': url})

    return news

# сохраняем новости на дату _date в json
def save_to_json(news_list, _date, path_to_save):
    fname = path_to_save / f'{_date.replace('/', '-')}.json' # имя файла для сохранения

    # запись файла с новостями
    with open(fname, 'w', encoding='utf-8') as f:
        json.dump(news_list, f, indent=4, ensure_ascii=False)

    print(f'Файл {fname} успешно записан')

# сохраняем новости на дату _date в csv
def save_to_csv(news_list, _date, path_to_save):
    fname = path_to_save / f'{_date.replace('/', '-')}.csv' # имя файла для сохранения

    fieldnames = news_list[0].keys() # имена полей, заголовок

    # # запись файла с новостями
    with open(fname, 'w', newline = '', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames = fieldnames, delimiter='\t')
        writer.writeheader()            # записываем заголовки
        writer.writerows(news_list)     # записываем новости

    print(f'Файл {fname} успешно записан')

# проходит по датам _start_date, _end_date, парсит новости
# сохраняет новости в json / csv
def get_pages(_url, _start_date, _end_date, path_to_save, response_sleep, timeout, method):
    dates = get_dates_list(_start_date, _end_date)
    
    error_urls_list = []    # url-адреса, при обработке которых возникли ошибки

    for d in dates:
        news_list = []
       
        url_perfix = f'/{d}'
        while url_perfix:
            url = f'{_url}{url_perfix}'
            print(f'Parsing {url}...')
        
            try:
                time.sleep(response_sleep)   # задержка перед ображением к серверу
                response = requests.get(url, headers = headers, timeout = timeout)

                if response.status_code != 200:
                    print(f'get_pages("{url}", "{_start_date}", "{_end_date}"): \
                          Ошибка статуса: {response.status_code}')
                    error_urls_list.append(url)
                    continue

                page_html = response.text
                url_perfix = get_next_page_url(page_html)
                news = parse_news(_url, page_html, d)
                news_list.extend(news)
                print(f'Parsing {url} done!')

            except requests.exceptions.Timeout as e:
                print(f'get_pages("{url}", "{_start_date}", "{_end_date}"): \
                      Timeout ошибка запроса: {e}')
                error_urls_list.append(url)
                continue

            except requests.exceptions.RequestException as e:
                print(f'get_pages("{url}", "{_start_date}", "{_end_date}"): \
                      Ошибка запроса: {e}')
                error_urls_list.append(url)
                continue

        if method == 'json':
            save_to_json(news_list, d, path_to_save)      # сохраняем новости в json
        elif method == 'csv':
            save_to_csv(news_list, d, path_to_save)       # сохраняем новости в csv
        else:
            print(f'get_pages("{url}", "{_start_date}", "{_end_date}"): \
                  неизвестный method : "{method}". Запись новостей будет произведена в csv файл')
            save_to_csv(news_list, d, path_to_save)       # сохраняем новости в csv
            
    return error_urls_list


def main():
    try:
        # настройка и парсинг аргументов
        parser = parse_arguments()
        args = parser.parse_args()

        print(f"Начальная дата загрузки новостей: {args.start}")
        print(f"Конеччная дата загрузки новостей: {args.end}")
        print(f"Метод для сохранения новостей: {args.method}")        
        print(f"Путь для сохранения новстей: {args.path}")
        print(f"Время задержки (сек) между обращениями к серверу: {args.response_sleep}")
        print(f"Максимальное время ожидания ответа от url (сек): {args.timeout}")
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        return

    error_urls = get_pages(url_main, args.start, args.end, args.path, args.response_sleep, args.timeout, args.method)

    if len(error_urls) > 0:
        print(f'Ошибка загрузки новостей по url-адресам:')
        for u in error_urls:
            print(u)

if __name__ == "__main__":
    main()
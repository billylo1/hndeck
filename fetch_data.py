import csv
import os
import re
from urllib.parse import urlparse

import requests


def fetch_html_story_ids(url):
    response = requests.get(url, timeout=180, headers={'User-Agent': 'hndeck/1.0'})
    response.raise_for_status()
    return re.findall(r'class="athing[^"]*"\s+id="(\d+)"', response.text)


def scrape_item(story):
    try:
        item_url = f'https://hacker-news.firebaseio.com/v0/item/{story}.json?print=pretty'
        item_response = requests.get(item_url, timeout=180)
        item = item_response.json()
    except:
        return

    if not item:
        return
    item.pop('kids', None)
    fields = list(item.keys())
    if 'url' not in fields:
        fields.append('url')
        item['url'] = ''
    if 'text' not in fields:
        fields.append('text')
        item['text'] = ''

    fields.append('domain')
    item['domain'] = ''
    if item['url']:
        parsed_uri = urlparse(item['url'])
        domain = parsed_uri.netloc
        if domain.count('.') > 1:
            if domain.startswith(sub_domains):
                domain = domain.split('.', 1)[1]
        item['domain'] = domain
    return item


if __name__ == '__main__':
    data_dir = 'data'
    os.makedirs(data_dir, exist_ok=True)

    urls = {
        'new': 'https://hacker-news.firebaseio.com/v0/newstories.json?print=pretty',
        'ask': 'https://hacker-news.firebaseio.com/v0/askstories.json?print=pretty',
        'show': 'https://hacker-news.firebaseio.com/v0/showstories.json?print=pretty',
    }

    html_urls = {
        'active': 'https://news.ycombinator.com/active',
        'pool': 'https://news.ycombinator.com/pool',
    }

    sub_domains = ('www.', 'mail.', 'blog.', 'ns.', 'smtp.', 'webmail.', 'docs.', 'jobs.', 'cs.', 'apply.', 'boards.')

    feeds = {**urls, **html_urls}
    for key, value in feeds.items():
        print(f'Scraping {key}')

        try:
            if key in html_urls:
                stories = fetch_html_story_ids(value)
            else:
                response = requests.get(value, timeout=180)
                stories = response.json()
        except Exception as e:
            print(f'Error fetching {key}: {e}')
            continue

        items = []
        for story in stories[:30]:
            item = scrape_item(story)
            if item:
                print(item)
                items.append(item)

        if not items:
            continue

        fieldnames = list(dict.fromkeys(k for item in items for k in item.keys()))
        with open(os.path.join(data_dir, f'{key}.csv'), 'w') as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(items)

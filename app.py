import csv
import os
from datetime import datetime

import humanize
from flask import Flask, render_template

app = Flask(__name__)

PAGE_REFRESH_SECONDS = 10 * 60


def load_csv_stories(data_dir, key, limit=30):
    file_path = os.path.join(data_dir, f'{key}.csv')
    if not os.path.isfile(file_path):
        return []

    items = []
    with open(file_path) as file:
        reader = csv.DictReader(file)
        for item in list(reader)[:limit]:
            time = int(item.pop('time') or 0)
            if time:
                ago_time = humanize.naturaltime(datetime.utcnow() - datetime.utcfromtimestamp(time))
            else:
                ago_time = ''
            item['time'] = ago_time
            item['hn_url'] = f'https://news.ycombinator.com/item?id={item["id"]}'
            item['user_url'] = f'https://news.ycombinator.com/user?id={item["by"]}'
            items.append(item)
    return items


@app.route('/')
def index():
    data_dir = 'data'
    stories = {
        'Active': load_csv_stories(data_dir, 'active'),
        'New': load_csv_stories(data_dir, 'new'),
        'Ask HN': load_csv_stories(data_dir, 'ask'),
        'Show HN': load_csv_stories(data_dir, 'show'),
        'Interesting': load_csv_stories(data_dir, 'pool'),
    }

    return render_template(
        'index.html',
        stories=stories,
        refresh_seconds=PAGE_REFRESH_SECONDS,
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

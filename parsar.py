import os
import re
import json
import emoji
import hashlib
from parsel import Selector
from concurrent.futures import ThreadPoolExecutor, as_completed
from request_v1 import page_request

PAGE_SAVE_DIR = "pages"
OUTPUT_FILE = "output11.json"
MAX_WORKERS = 5

URLS = [
   "https://apify.com/agenscrape/whois-domain-lookup/api/cli"
]

UNICODE_REPLACEMENTS = {
    '\u201c': '"',
    '\u201d': '"',
    '\u2018': "'",
    '\u2019': "'",
    '\u2022': '-',
    '\u2013': '-',
    '\u2014': '-',
    '\t': ' ',
    '\n': ' ',
    '\"': "'",
}

_TRANSLATION_TABLE = str.maketrans(UNICODE_REPLACEMENTS)


def normalize_text(value):
    if isinstance(value, str):
        value = value.translate(_TRANSLATION_TABLE)
        value = emoji.replace_emoji(value, replace='')
        return " ".join(value.split()).strip()

    if isinstance(value, dict):
        return {k: normalize_text(v) for k, v in value.items()}

    if isinstance(value, list):
        return [normalize_text(v) for v in value]

    return value


def get_hash(url):
    return hashlib.md5(url.encode("utf-8")).hexdigest()


def get_file_path(url):
    page_hash = get_hash(url)
    file_path = os.path.join(PAGE_SAVE_DIR, f"{page_hash}.html")
    return page_hash, file_path


def page_save(file_path, html):
    os.makedirs(PAGE_SAVE_DIR, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)


def page_read(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def get_html(url):
    page_hash, file_path = get_file_path(url)

    if os.path.exists(file_path):
        print(f"Reading saved page: {url}")
        html = page_read(file_path)
    else:
        print(f"Requesting page: {url}")
        html = page_request(url)

        if html:
            page_save(file_path, html)

    return html, page_hash


def parse_actor_page(url):
    try:
        html, page_hash = get_html(url)

        if not html:
            return {
                "url": url,
                "status": "failed",
                "error": "No HTML found"
            }

        selector = Selector(text=html)

        title_des = selector.css("p.ActorHeader-ActorDescription::text").get()

        pricing = selector.xpath(
            '//p[text()="Pricing"]/following-sibling::div//p/text()'
        ).get()

        rating = selector.xpath(
            '//p[text()="Rating"]/following-sibling::div//p/text()'
        ).get()

        review_text = selector.xpath(
            '//p[contains(@class,"ActorInfo-Underlined")]//text()'
        ).getall()

        review_text = "".join(review_text).strip()
        final_review_count = review_text.replace("(", "").replace(")", "").strip()

        stats = selector.xpath('//div[contains(@class,"ActorInfo-Stat")]')[:-1]

        actor_state = {}

        for stat in stats:
            value = stat.xpath('./p[1]//text()').get()
            label = stat.xpath('./p[2]//text()').get()

            if value and label:
                actor_state[label.strip()] = value.strip()

        categories = []

        for cat in selector.xpath('//div[contains(@class,"ActorInfo-CategoriesLine")]//a'):
            category_name = cat.xpath('./p//text()').get()
            category_link = cat.xpath('./@href').get()

            categories.append({
                "category_name": category_name.strip() if category_name else None,
                "category_link": f"https://apify.com{category_link}" if category_link else None
            })

        compass_link = selector.xpath('//link[@rel="author"]/@href').get()

        developer = selector.xpath(
            '//span[contains(.,"Maintained by")]//text()'
        ).getall()

        developer = " ".join(x.strip() for x in developer if x.strip())

        table_data = []

        rows = selector.xpath("//table/tbody/tr")

        for row in rows:
            left_col = row.xpath("./td[1]//text()").getall()
            right_col = row.xpath("./td[2]//text()").getall()

            left_text = " ".join(x.strip() for x in left_col if x.strip())
            right_text = " ".join(x.strip() for x in right_col if x.strip())

            if left_text or right_text:
                table_data.append({
                    "key": left_text,
                    "value": right_text
                })

        result = {
            "url": url,
            "page_hash": page_hash,
            "title_des": title_des if title_des else None,
            "pricing": pricing if pricing else None,
            "rating": rating if rating else None,
            "review_count": final_review_count if final_review_count else None,
            "actor_state": actor_state if actor_state else None,
            "categories": categories if categories else None,
            "compass": compass_link if compass_link else None,
            "developer": developer if developer else None,
            "table_data": table_data if table_data else None,
            "status": "done"
        }

        return normalize_text(result)

    except Exception as e:
        return {
            "url": url,
            "status": "failed",
            "error": str(e)
        }


def main():
    final_data = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(parse_actor_page, url) for url in URLS]

        for future in as_completed(futures):
            result = future.result()
            final_data.append(result)
            print(result["url"], result["status"])

    print(f"Total records: {len(final_data)}")


if __name__ == "__main__":
    main()
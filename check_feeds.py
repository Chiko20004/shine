import config
from tools.news import NewsDesk


def main():
    news_desk = NewsDesk()
    for country in config.COUNTRIES.values():
        print(f"\n{country['name']}")
        for outlet in country["outlets"]:
            articles = news_desk.read_feed(outlet)
            status = "OK  " if articles else "FAIL"
            print(f"  {status} {outlet['name']:<25} {len(articles):>3} articles  {outlet['url']}")


if __name__ == "__main__":
    main()

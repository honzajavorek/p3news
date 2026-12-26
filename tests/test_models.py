from p3news.models import newest_first


def test_newest_first(create_article):
    articles = [
        create_article("one", day=1),
        create_article("three", day=3),
        create_article("two", day=2),
    ]

    assert newest_first(articles) == [articles[1], articles[2], articles[0]]

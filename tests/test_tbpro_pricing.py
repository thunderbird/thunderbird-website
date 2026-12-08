"""Check the prices rendered into each tb.pro subscription card."""

from bs4 import BeautifulSoup

import builder
import settings


def test_tbpro_renders_the_resolved_market_price_on_each_page(tmp_path, monkeypatch):
    prices = {'en-US': '$6.50', 'de': '7,25 €', 'fr': '7,25 €', 'it': '7,25 €', 'ja': '￥1,001'}
    monkeypatch.setattr('paddle_pricing.resolve_monthly_prices', lambda languages: prices)
    site = builder.Site(tuple(prices), settings.TBPRO_PATH, str(tmp_path), {},
                        data={'default_plan': settings.TBPRO_DEFAULT_PLAN},
                        extra_searchpaths=[settings.COMMON_SEARCHPATH])
    monkeypatch.setattr(site, 'build_assets', lambda: None)
    site.build_tbpro()
    for lang, price in prices.items():
        for page in ('', 'send', 'appointment', 'waitlist'):
            html = (tmp_path / lang / page / 'index.html').read_text()
            card = BeautifulSoup(html, 'html.parser').select_one('.subscription-callout h4 b')
            assert card.get_text() == price
    assert 'price' not in settings.TBPRO_DEFAULT_PLAN

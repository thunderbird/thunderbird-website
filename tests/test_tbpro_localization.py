import subprocess
import sys
from pathlib import Path

import polib
from bs4 import BeautifulSoup


def test_tbpro_catalog_excludes_legal_text(tmp_path):
    config = Path(__file__).resolve().parents[1] / 'babel.cfg'
    site = tmp_path / 'sites' / 'tb.pro'
    for relative_path in ('index.html', 'terms/index.html', 'privacy/index.html',
                          'includes/legal/terms.html', 'includes/legal/privacy.html'):
        template = site / relative_path
        template.parent.mkdir(parents=True, exist_ok=True)
        template.write_text("{{ _('" + relative_path + "') }}", encoding='utf-8')

    pot = tmp_path / 'messages.pot'
    subprocess.run([sys.executable, '-m', 'babel.messages.frontend', 'extract',
                    '-F', str(config), '-o', str(pot), str(tmp_path)], check=True)
    assert [entry.msgid for entry in polib.pofile(str(pot))] == ['index.html']


def test_plan_renders_in_each_pages_language(tmp_path, monkeypatch):
    from builder import Site
    import settings

    locale_dir = tmp_path / 'locale'
    mo = locale_dir / 'fr' / 'LC_MESSAGES' / 'messages.mo'
    mo.parent.mkdir(parents=True)
    catalog = polib.POFile()
    catalog.metadata = {'Content-Type': 'text/plain; charset=UTF-8'}
    translated_plan_name = 'FR_TEST_PLAN_NAME'
    catalog.append(polib.POEntry(msgid='Early Bird Plan', msgstr=translated_plan_name))
    catalog.append(polib.POEntry(msgid='Subscribe', msgstr='FR_NEWSLETTER'))
    catalog.append(polib.POEntry(msgctxt='paid subscription', msgid='Subscribe', msgstr='FR_PAID_PLAN'))
    catalog.save_as_mofile(str(mo))
    monkeypatch.setattr(settings, 'LOCALE_PATH', str(locale_dir))

    output = tmp_path / 'tb.pro'
    prices = {'en-US': '$6', 'es-MX': 'USD\xa06', 'es-ES': '€6', 'fr': '€6', 'nl': '€6', 'ja': '￥900'}
    site = Site(tuple(prices), settings.TBPRO_PATH, str(output), {},
                data={'default_plan': settings.TBPRO_DEFAULT_PLAN}, extra_searchpaths=[settings.COMMON_SEARCHPATH])
    monkeypatch.setattr(site, 'build_assets', lambda: None)
    site.build_tbpro()
    for page in ('', 'appointment', 'send', 'waitlist'):
        for lang, price in prices.items():
            html = (output / lang / page / 'index.html').read_text()
            card = BeautifulSoup(html, 'html.parser').select_one('.subscription-callout')
            assert card.h3.get_text() == (translated_plan_name if lang == 'fr' else 'Early Bird Plan')
            assert card.select_one('h4 b').get_text() == price
    assert 'FR_PAID_PLAN' in (output / 'fr/index.html').read_text()


def test_language_dropdown_only_offers_published_locales(tmp_path, monkeypatch):
    from builder import Site
    import settings

    output = tmp_path / 'tb.pro'
    site = Site(('en-US', 'fr'), settings.TBPRO_PATH, str(output), {},
                data={'default_plan': settings.TBPRO_DEFAULT_PLAN}, extra_searchpaths=[settings.COMMON_SEARCHPATH])
    monkeypatch.setattr(site, 'build_assets', lambda: None)
    site.build_tbpro()

    for lang in site.languages:
        page = BeautifulSoup((output / lang / 'appointment/index.html').read_text(), 'html.parser')
        assert [option['value'] for option in page.select('#page-language-select option')] == ['en-US', 'fr']
        assert page.select_one('#page-language-select option[selected]')['value'] == lang
    for legal_page in settings.TBPRO_LEGAL_PAGES:
        assert 'id="page-language-select"' not in (output / 'en-US' / legal_page / 'index.html').read_text()

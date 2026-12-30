"""The first-run guide's pages: their text keys live in i18n. No GUI imports, so tests can read it."""

PAGES = tuple(f"tutorial.p{i}" for i in range(1, 10))  # each page has .title and .text keys

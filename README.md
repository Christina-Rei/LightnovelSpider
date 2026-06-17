# LightnovelSpider

A Python-based web scraper for collecting light novel data from BGM.tv's 轻小说 tag page:

- Base tag page: <https://bgm.tv/book/tag/%E8%BD%BB%E5%B0%8F%E8%AF%B4>

The scraper collects:
- Light novel metadata
- Character information
- Up to 3 reviews per light novel

All outputs are stored as UTF-8 CSV files in the `output/` directory.

## Features

- Scrapes paginated light novel list pages
- Extracts details for each novel:
  - Cover URL
  - Title
  - Rating
  - Author
  - Series
  - Serialization status
  - Last update date
  - Synopsis
- Scrapes character pages:
  - Character name
  - Gender
  - Background
- Scrapes review pages:
  - Up to 3 reviews per novel
  - Review content
  - Reviewer
  - Review date
- Request retry with exponential backoff
- Rate limiting (2-3 seconds between requests)
- Console + file logging
- Automatic output directory creation
- Data cleaning and CSV-safe quoting

## Installation

1. Clone this repository.
2. (Optional) create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run with defaults (scrape 1 list page, write to `./output`):

```bash
python main.py
```

Common options:

```bash
python main.py --max-pages 3 --output-dir ./output
```

## Output Files

Generated under `output/`:

- `light_novels.csv`
  - `Cover_URL, Title, Rating, Author, Series, Status, Last_Update, Synopsis, Character_Count, Review_Count`
- `characters.csv`
  - `Novel_Title, Character_Name, Gender, Background`
- `reviews.csv`
  - `Novel_Title, Review_Content, Reviewer, Review_Date`
- `spider.log`

## Project Structure

```text
LightnovelSpider/
├── config.py
├── main.py
├── spider.py
├── requirements.txt
├── README.md
└── output/                # created automatically at runtime
```

## Troubleshooting

- **Requests fail or timeout**
  - Check network access and rerun later.
  - Increase timeout/retry settings in `config.py` if needed.
- **No data scraped**
  - Site structure may have changed; update CSS selectors in `spider.py`.
  - Try reducing `--max-pages` to verify a single page run first.
- **Encoding issues in CSV**
  - Files are written as UTF-8 (`utf-8-sig`) and should display Chinese text correctly in common spreadsheet tools.

## Legal Disclaimer

- This project is for educational and research purposes only.
- Please comply with BGM.tv Terms of Service and robots/crawling policies.
- Do not use this scraper for abusive, excessive, or commercial data collection without permission.

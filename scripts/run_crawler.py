#!/usr/bin/env python
"""Main entry point for running the property crawler."""

import argparse
import logging
import sys

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from config import settings
from crawlers.boligsiden import BoligsidenSpider

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# Available spiders
SPIDERS = {
    "boligsiden": BoligsidenSpider,
    # "boligportal": BoligPortalSpider,  # TODO: implement
    # "nybolig": NyboligSpider,  # TODO: implement
    # "boliga": BoligaSpider,  # TODO: implement
}


def main():
    parser = argparse.ArgumentParser(description="Danish Property Crawler")
    parser.add_argument(
        "--portal",
        type=str,
        choices=list(SPIDERS.keys()) + ["all"],
        default="boligsiden",
        help="Which portal to crawl (default: boligsiden)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of properties to crawl (for testing)",
    )
    args = parser.parse_args()

    logger.info(f"Starting crawler in {settings.env} environment")
    logger.info(f"Storage backend: {settings.storage_backend}")
    logger.info(f"Database backend: {settings.database_backend}")

    # Scrapy settings
    scrapy_settings = {
        "BOT_NAME": "bolig_crawler",
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS": settings.concurrent_requests,
        "DOWNLOAD_DELAY": settings.download_delay,
        "COOKIES_ENABLED": True,
        "LOG_LEVEL": "INFO",
        "REQUEST_FINGERPRINTER_IMPLEMENTATION": "2.7",
        "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
        "FEED_EXPORT_ENCODING": "utf-8",
    }

    process = CrawlerProcess(scrapy_settings)

    # Determine which spiders to run
    if args.portal == "all":
        spiders_to_run = list(SPIDERS.values())
    else:
        spiders_to_run = [SPIDERS[args.portal]]

    # Run spiders
    for spider_cls in spiders_to_run:
        logger.info(f"Starting spider: {spider_cls.name}")
        process.crawl(spider_cls, limit=args.limit)

    process.start()
    logger.info("Crawler finished")


if __name__ == "__main__":
    main()

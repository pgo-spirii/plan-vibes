"""Boligsiden.dk spider - Denmark's #1 real estate site."""

import json
import logging
import re
from typing import Any, Generator, Optional
from urllib.parse import urljoin, urlparse

import scrapy
from scrapy.http import Response

from .base import BasePropertySpider

logger = logging.getLogger(__name__)


class BoligsidenSpider(BasePropertySpider):
    """
    Spider for Boligsiden.dk.
    
    Boligsiden is Denmark's largest property listing site.
    It aggregates listings from various real estate agencies.
    """

    name = "boligsiden"
    portal_name = "boligsiden"
    allowed_domains = ["boligsiden.dk"]
    
    # Start with Copenhagen area listings
    start_urls = [
        "https://www.boligsiden.dk/tilsalg?municipalityCode=101",  # Copenhagen
    ]

    def parse(self, response: Response) -> Generator:
        """Parse search results page and extract property URLs."""
        if self.should_stop():
            return

        logger.info(f"Parsing search results: {response.url}")

        # Extract property listing URLs from the search results
        # Boligsiden uses a structured format for listing cards
        listing_links = response.css("a[href*='/adresse/']::attr(href)").getall()
        
        # Deduplicate
        listing_links = list(set(listing_links))
        logger.info(f"Found {len(listing_links)} property listings")

        for link in listing_links:
            if self.should_stop():
                return
            
            full_url = urljoin(response.url, link)
            yield scrapy.Request(
                url=full_url,
                callback=self.parse_property,
                meta={"listing_url": full_url},
            )

        # Follow pagination
        next_page = response.css("a[rel='next']::attr(href)").get()
        if next_page and not self.should_stop():
            yield scrapy.Request(
                url=urljoin(response.url, next_page),
                callback=self.parse,
            )

    def parse_property(self, response: Response) -> Generator:
        """Parse individual property page."""
        if self.should_stop():
            return

        logger.debug(f"Parsing property: {response.url}")

        try:
            # Extract listing ID from URL
            # URL format: /adresse/street-name-city-zipcode/listing-id
            listing_id = self._extract_listing_id(response.url)
            if not listing_id:
                logger.warning(f"Could not extract listing ID from {response.url}")
                return

            # Extract property details
            address = self._extract_address(response)
            metadata = self._extract_metadata(response)
            image_urls = self._extract_image_urls(response)

            if not image_urls:
                logger.debug(f"No images found for {listing_id}")
                return

            # Process the property
            self.process_property(
                listing_id=listing_id,
                url=response.url,
                address=address,
                metadata=metadata,
                image_urls=image_urls,
            )

        except Exception as e:
            logger.error(f"Error parsing property {response.url}: {e}")

        yield None  # Generator must yield something

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """Extract listing ID from URL."""
        # Try to extract numeric ID from URL path
        path = urlparse(url).path
        
        # Pattern: /adresse/.../12345678
        match = re.search(r"/(\d{7,})(?:/|$|\?)", path)
        if match:
            return match.group(1)
        
        # Fallback: use last path segment
        segments = [s for s in path.split("/") if s]
        if segments:
            return segments[-1]
        
        return None

    def _extract_address(self, response: Response) -> Optional[str]:
        """Extract property address."""
        # Try multiple selectors
        selectors = [
            "h1.property-address::text",
            "[data-testid='property-address']::text",
            "h1::text",
            ".address::text",
        ]
        
        for selector in selectors:
            address = response.css(selector).get()
            if address:
                return address.strip()
        
        # Try from meta tags
        og_title = response.css("meta[property='og:title']::attr(content)").get()
        if og_title:
            return og_title.strip()
        
        return None

    def _extract_metadata(self, response: Response) -> dict[str, Any]:
        """Extract property metadata (price, size, rooms, etc.)."""
        metadata = {}

        # Try to extract from JSON-LD
        json_ld = response.css("script[type='application/ld+json']::text").getall()
        for script in json_ld:
            try:
                data = json.loads(script)
                if isinstance(data, dict):
                    if data.get("@type") == "Product":
                        if "offers" in data:
                            metadata["price"] = data["offers"].get("price")
                    elif data.get("@type") == "RealEstateListing":
                        metadata.update({
                            k: v for k, v in data.items()
                            if k not in ["@context", "@type"]
                        })
            except json.JSONDecodeError:
                continue

        # Extract from page elements
        price_text = response.css("[data-testid='price']::text, .price::text").get()
        if price_text:
            # Parse price (e.g., "2.500.000 kr." -> 2500000)
            price_match = re.search(r"[\d.]+", price_text.replace(".", ""))
            if price_match:
                metadata["price"] = int(price_match.group())

        # Size
        size_text = response.css("[data-testid='size']::text, .size::text").get()
        if size_text:
            size_match = re.search(r"(\d+)", size_text)
            if size_match:
                metadata["size_m2"] = int(size_match.group(1))

        # Rooms
        rooms_text = response.css("[data-testid='rooms']::text, .rooms::text").get()
        if rooms_text:
            rooms_match = re.search(r"(\d+)", rooms_text)
            if rooms_match:
                metadata["rooms"] = int(rooms_match.group(1))

        # Property type
        type_text = response.css("[data-testid='property-type']::text, .property-type::text").get()
        if type_text:
            metadata["property_type"] = type_text.strip()

        return metadata

    def _extract_image_urls(self, response: Response) -> list[str]:
        """Extract all image URLs from the property page."""
        image_urls = []

        # Method 1: Direct image tags
        img_srcs = response.css("img[src*='boligsiden']::attr(src)").getall()
        img_srcs += response.css("img[src*='cloudinary']::attr(src)").getall()
        image_urls.extend(img_srcs)

        # Method 2: data-src for lazy-loaded images
        data_srcs = response.css("img[data-src]::attr(data-src)").getall()
        image_urls.extend(data_srcs)

        # Method 3: Background images in style attributes
        style_imgs = response.css("[style*='background-image']::attr(style)").getall()
        for style in style_imgs:
            match = re.search(r"url\(['\"]?([^'\"]+)['\"]?\)", style)
            if match:
                image_urls.append(match.group(1))

        # Method 4: JSON data in script tags
        scripts = response.css("script::text").getall()
        for script in scripts:
            # Look for image URLs in JSON-like structures
            img_matches = re.findall(r'"(https?://[^"]+\.(?:jpg|jpeg|png|webp))"', script)
            image_urls.extend(img_matches)

        # Clean and deduplicate
        clean_urls = []
        seen = set()
        for url in image_urls:
            # Make absolute
            if url.startswith("//"):
                url = "https:" + url
            elif url.startswith("/"):
                url = urljoin(response.url, url)
            
            # Skip thumbnails and small images
            if any(x in url.lower() for x in ["thumb", "icon", "logo", "avatar", "32x32", "64x64"]):
                continue
            
            # Deduplicate
            if url not in seen:
                seen.add(url)
                clean_urls.append(url)

        logger.debug(f"Found {len(clean_urls)} images for {response.url}")
        return clean_urls

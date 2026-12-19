"""Offline tests: never contact Google or require credentials."""
import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).with_name("google_search_console.py")
spec = importlib.util.spec_from_file_location("gsc", path)
gsc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gsc)


class SitemapAutomationTests(unittest.TestCase):
    def test_sitemap_api_endpoint(self):
        self.assertEqual(
            gsc.sitemap_api_url(),
            "https://www.googleapis.com/webmasters/v3/sites/sc-domain%3A59man.shop/"
            "sitemaps/https%3A%2F%2Fwww.59man.shop%2Fsitemap.xml",
        )

    def test_rss_api_endpoint(self):
        self.assertIn("blog-guide%2Frss.xml", gsc.sitemap_api_url(gsc.FEED_URL))

    def test_blog_guide_rss_has_three_local_pages(self):
        import xml.etree.ElementTree as ET
        feed = ET.parse(gsc.ROOT / "blog-guide/rss.xml").getroot()
        self.assertEqual(feed.tag, "rss")
        items = feed.findall("./channel/item")
        self.assertEqual(len(items), 3)
        links = [item.findtext("link") for item in items]
        self.assertTrue(all(link.startswith(gsc.ORIGIN + "/blog-guide/") for link in links))
        self.assertEqual(len(set(links)), 3)

    def test_published_targets_are_in_local_sitemap(self):
        items = gsc.parse_sitemap((gsc.ROOT / "sitemap.xml").read_bytes())
        self.assertGreaterEqual(len(items), 35)
        # 2026-12-17 사이트맵 대표 페이지 정리로 제외한 브리지 페이지는 우선순위 검사에서도 제외
        exempt = {"/blog-guide/daiso-purple-sim/", "/blog-guide/lg-onechip-number/",
                  "/blog-guide/kt-396-vs-459-data/"}
        self.assertTrue(all(gsc.ORIGIN + path in items for path in gsc.PRIORITY if path not in exempt))

    def test_missing_lastmod_not_allowed(self):
        xml = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               '<url><loc>https://www.59man.shop/</loc></url></urlset>')
        with self.assertRaisesRegex(ValueError, "lastmod"):
            gsc.parse_sitemap(xml)

    def test_foreign_url_not_allowed(self):
        xml = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               '<url><loc>https://example.org/</loc><lastmod>2026-11-09</lastmod></url></urlset>')
        with self.assertRaisesRegex(ValueError, "Unexpected sitemap URL"):
            gsc.parse_sitemap(xml)

    def test_duplicate_url_not_allowed(self):
        item = '<url><loc>https://www.59man.shop/</loc><lastmod>2026-11-09</lastmod></url>'
        xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + item + item + '</urlset>'
        with self.assertRaisesRegex(ValueError, "duplicate"):
            gsc.parse_sitemap(xml)


if __name__ == "__main__":
    unittest.main()

"""Crawl a fresh, offline public build as a visitor without JavaScript."""
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import progress
from public import build


SITE = "https://civ.kairo.icu"
PROJECT = "https://github.com/WebWalker3D/Emergent-Worlds"
ARTICLES = {"/how-it-works/", "/technology/", "/stories/watermills/"}
PROFILES = {f"/residents/{pid}/" for pid in range(1, 101)}
ROUTES = {"/", "/live/", "/residents/"} | PROFILES | ARTICLES
CANONICALS = {SITE + route for route in ROUTES}


class Document(HTMLParser):
    """Keep links in rendered markup separate from metadata and script text."""

    def __init__(self, html):
        super().__init__()
        self.head = self.body = self.script = self.schema = self.style = False
        self.meta = defaultdict(list)
        self.titles, self.headings, self.canonicals, self.graphs = [], [], [], []
        self.ids, self.links, self.refs = set(), set(), set()
        self.text = []
        self.capture = None
        self.nav = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("head", "body", "script", "style"):
            setattr(self, tag, True)
        if self.head:
            if tag == "title":
                self.capture = self.titles
                self.titles.append("")
            if tag == "meta":
                name = a.get("name") or a.get("property")
                if name:
                    self.meta[name].append(a.get("content", ""))
            if tag == "link" and "canonical" in a.get("rel", "").split():
                self.canonicals.append(a.get("href"))
            if tag == "script" and a.get("type") == "application/ld+json":
                self.schema = True
                self.graphs.append("")
        if self.body:
            if tag == "h1":
                self.capture = self.headings
                self.headings.append("")
            if a.get("aria-label") == "Kairo sites":
                self.nav += 1
            if tag == "a" and "href" in a:
                self.links.add(a["href"])
            if "id" in a:
                self.ids.add(a["id"])
        for attr in ("href", "src"):
            if attr in a:
                self.refs.add(a[attr])

    def handle_endtag(self, tag):
        if tag in ("head", "body", "script", "style"):
            setattr(self, tag, False)
        if tag == "script":
            self.schema = False
        if tag in ("title", "h1"):
            self.capture = None

    def handle_data(self, data):
        if self.schema:
            self.graphs[-1] += data
        elif not self.script and not self.style:
            if self.body:
                self.text.append(data)
            if self.capture is not None:
                self.capture[-1] += data


class PublicSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "www"
        build.build(cls.root)
        cls.pages = {}
        for path in cls.root.rglob("*.html"):
            route = "/" + path.relative_to(cls.root).as_posix().removesuffix("index.html")
            cls.pages[route] = Document(path.read_text(encoding="utf-8"))
        snapshot = Path(__file__).resolve().parent / "public/founding.json"
        cls.snapshot = json.loads(snapshot.read_text(encoding="utf-8"))

    def test_sitemap_and_crawl_policy(self):
        self.assertEqual(set(self.pages), ROUTES)
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        sitemap = ElementTree.parse(self.root / "sitemap.xml").getroot()
        self.assertEqual(sitemap.tag, ns + "urlset")
        urls = [entry.findtext(ns + "loc") for entry in sitemap.findall(ns + "url")]
        self.assertCountEqual(urls, CANONICALS)
        robots = RobotFileParser()
        robots.parse((self.root / "robots.txt").read_text(encoding="utf-8").splitlines())
        self.assertIn(SITE + "/sitemap.xml", robots.site_maps() or [])
        for url in urls:
            self.assertTrue(robots.can_fetch("PublicCrawler", url), url)

    def test_descriptive_pages_without_scripts(self):
        titles, descriptions = set(), set()
        for route, doc in self.pages.items():
            with self.subTest(route=route):
                self.assertEqual(len(doc.titles), 1)
                self.assertEqual(len(doc.meta["description"]), 1)
                title, description = doc.titles[0].strip(), doc.meta["description"][0].strip()
                self.assertGreaterEqual(len(title.split()), 3)
                self.assertGreaterEqual(len(description.split()), 8)
                self.assertNotIn(title, titles)
                self.assertNotIn(description, descriptions)
                titles.add(title)
                descriptions.add(description)
                self.assertEqual(doc.canonicals, [SITE + route])
                self.assertEqual(len(doc.headings), 1)
                self.assertTrue(doc.headings[0].strip())
                self.assertEqual(doc.nav, 1)
                self.assertIn("https://kairo.icu/", doc.links)
                self.assertIn("Blaine Bouvier", " ".join(doc.text))
                self.assertIn(PROJECT, doc.links)
                robots = {r.strip().lower() for tag in doc.meta["robots"] for r in tag.split(",")}
                self.assertTrue({"index", "follow"} <= robots)
                self.assertFalse(robots & {"noindex", "nofollow", "none"})

    def test_share_cards(self):
        for route, doc in self.pages.items():
            with self.subTest(route=route):
                meta = doc.meta
                self.assertEqual(meta["og:url"], [SITE + route])
                self.assertEqual(meta["og:type"], ["article" if route in ARTICLES else "website"])
                self.assertEqual(meta["twitter:card"], ["summary_large_image"])
                for prefix in ("og:", "twitter:"):
                    self.assertEqual(meta[prefix + "title"], doc.titles)
                    self.assertEqual(meta[prefix + "description"], meta["description"])
                    self.assertEqual(len(meta[prefix + "image"]), 1)
                    self.assertTrue(any(meta[prefix + "image:alt"]))
                    image = meta[prefix + "image"][0]
                    self.assertTrue(image.startswith(SITE + "/"), image)
                    self.assertTrue((self.root / image.removeprefix(SITE + "/")).is_file(), image)

    def test_schema_describes_the_same_document(self):
        for route, doc in self.pages.items():
            with self.subTest(route=route):
                self.assertEqual(len(doc.graphs), 1)
                data = json.loads(doc.graphs[0])
                self.assertEqual(data["@context"], "https://schema.org")
                graph = {node["@id"]: node for node in data["@graph"]}
                self.assertEqual(len(graph), len(data["@graph"]))
                page = graph[SITE + route + "#page"]
                self.assertEqual(page["url"], SITE + route)
                self.assertEqual(page["name"], doc.titles[0])
                self.assertEqual(page["description"], doc.meta["description"][0])
                site = graph[page["isPartOf"]["@id"]]
                self.assertEqual((site["@type"], site["url"]), ("WebSite", SITE + "/"))
                if route != "/":
                    trail = graph[page["breadcrumb"]["@id"]]
                    self.assertEqual(trail["@type"], "BreadcrumbList")
                    steps = trail["itemListElement"]
                    self.assertEqual(steps[-1]["item"], SITE + route)
                    for i, step in enumerate(steps, 1):
                        self.assertEqual(step["position"], i)
                        self.assertIn(step["item"], CANONICALS)
                if route in ARTICLES:
                    article = page["mainEntity"]
                    self.assertEqual(article["@type"], "Article")
                    self.assertEqual(article["headline"], doc.headings[0])
                    self.assertEqual(article["url"], page["url"])
                    self.assertEqual(article["mainEntityOfPage"]["@id"], page["@id"])
                    self.assertTrue((self.root / article["image"].removeprefix(SITE + "/")).is_file())
                if route in ("/", "/live/"):
                    app = graph[page["mainEntity"]["@id"]]
                    self.assertEqual(app["@type"], "WebApplication")
                    self.assertEqual(app["url"], SITE + "/live/")

    def test_people_list_and_profiles(self):
        directory = self.pages["/residents/"]
        self.assertTrue(PROFILES <= directory.links)
        graph = json.loads(directory.graphs[0])["@graph"]
        index = next(node for node in graph if node.get("url") == SITE + "/residents/")
        people = index["mainEntity"]
        self.assertEqual((people["@type"], people["numberOfItems"]), ("ItemList", 100))
        self.assertCountEqual([p["url"] for p in people["itemListElement"]],
                              [SITE + route for route in PROFILES])
        for resident in self.snapshot["people"]:
            pid, name = resident["id"], resident["name"]
            with self.subTest(pid=pid):
                profile = self.pages[f"/residents/{pid}/"]
                self.assertIn(name, profile.headings[0])
                self.assertIn(name, profile.titles[0])
                self.assertIn(name, profile.meta["description"][0])
                self.assertIn(f"/live/#resident/{pid}", profile.links)
                self.assertIn(f"/live/#turn/{pid}/0", profile.links)
                self.assertIn(f"/live/#turn/{pid}/{self.snapshot['tick']}", profile.links)

    def check_live_route(self, fragment, source):
        fields = fragment.split("/")
        view = fields[0]
        if view in ("resident", "turn"):
            self.assertEqual(len(fields), 3 if view == "turn" else 2)
            self.assertIn(f"/residents/{fields[1]}/", PROFILES)
            if view == "turn":
                # Verified meal and production examples after the founding snapshot.
                if int(fields[2]) > self.snapshot["tick"]:
                    self.assertEqual(source, "/how-it-works/")
                    self.assertIn(fragment, {"turn/32/103", "turn/49/102", "turn/52/126"})
                else:
                    self.assertGreaterEqual(int(fields[2]), 0)
        elif view == "invention":
            self.assertEqual(len(fields), 2)
            self.assertIn(fields[1], progress.CATALOG)
        else:
            self.assertIn(view, {"world", "live", "people", "progress", "log", "names", "lands", "chronicle"})

    def test_internal_urls_and_navigation_from_home(self):
        edges = defaultdict(set)
        for route, doc in self.pages.items():
            for ref in doc.refs:
                with self.subTest(route=route, ref=ref):
                    self.assertTrue(ref)
                    url = urlsplit(urljoin(SITE + route, ref))
                    if url.netloc != "civ.kairo.icu":
                        continue
                    self.assertEqual(url.scheme, "https")
                    path, anchor = unquote(url.path), unquote(url.fragment)
                    if path not in ROUTES:
                        self.assertFalse(path.endswith("/"), path)
                        self.assertTrue((self.root / path.lstrip("/")).is_file(), path)
                        continue
                    if anchor and path == "/live/":
                        self.check_live_route(anchor, route)
                    elif anchor:
                        self.assertIn(anchor, self.pages[path].ids)
                    if ref in doc.links:
                        edges[route].add(path)
        reached, queue = {"/"}, ["/"]
        while queue:
            for link in edges[queue.pop()] - reached:
                reached.add(link)
                queue.append(link)
        self.assertEqual(reached, ROUTES)


if __name__ == "__main__":
    unittest.main()

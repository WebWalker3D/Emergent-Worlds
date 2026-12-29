"""One set of document identities for the website, share cards and sitemap."""
from html import escape
import json
from xml.etree import ElementTree as ET

SITE = "https://civ.kairo.icu"
PROJECT = "https://github.com/WebWalker3D/Emergent-Worlds"
NAME = "Emergent Worlds"
PREVIEW = "/images/emergent-worlds.jpg"
PREVIEW_ALT = "Emergent Worlds and the town of Alderfall on a summer morning, day 12."
PUBLISHED = "2026-12-29"


def structured_data(route, title, description, crumbs, kind, items, article_image):
    url = SITE + route
    site = {"@type":"WebSite", "@id":SITE+"/#website", "url":SITE+"/",
            "name":NAME, "alternateName":"Kairo Civ", "inLanguage":"en"}
    page = {"@type":kind, "@id":url+"#page", "url":url, "name":title,
            "description":description, "isPartOf":{"@id":site["@id"]}, "inLanguage":"en"}
    nodes = [site, page]
    if crumbs:
        breadcrumb = {"@type":"BreadcrumbList", "@id":url+"#breadcrumbs", "itemListElement":[
            {"@type":"ListItem", "position":n, "name":label, "item":SITE+path}
            for n,(label,path) in enumerate(crumbs,1)]}
        page["breadcrumb"] = {"@id":breadcrumb["@id"]}
        nodes.append(breadcrumb)
    if route in ("/","/live/"):
        product = {"@type":"WebApplication", "@id":SITE+"/#simulation",
                   "name":NAME, "url":SITE+"/live/", "applicationCategory":"Simulation",
                   "operatingSystem":"Any", "browserRequirements":"JavaScript enabled",
                   "isAccessibleForFree":True, "image":SITE+PREVIEW,
                   "author":{"@type":"Person","name":"Blaine Bouvier"},
                   "sameAs":PROJECT, "license":PROJECT+"/blob/main/LICENSE"}
        nodes.append(product)
        page["mainEntity"] = {"@id":product["@id"]}
    if items:
        page["mainEntity"] = {"@type":"ItemList","numberOfItems":len(items),
                              "itemListElement":[
            {"@type":"ListItem","position":n,"name":label,"url":SITE+path}
            for n,(label,path) in enumerate(items,1)]}
    if article_image:
        page["mainEntity"] = {"@type":"Article","headline":crumbs[-1][0],"url":url,
                              "mainEntityOfPage":{"@id":page["@id"]},
                              "description":description,"image":SITE+article_image,
                              "datePublished":PUBLISHED, "inLanguage":"en",
                              "publisher":{"@type":"Organization","name":NAME,"url":SITE+"/"}}
    # Text from the archive must never be able to close the script element.
    return json.dumps({"@context":"https://schema.org", "@graph":nodes}, ensure_ascii=False,
                      separators=(',',':')).replace('<',r'\u003c').replace('&',r'\u0026')


def head(route, title, description, *, crumbs=(), kind="WebPage", items=(), article_image=None):
    url = SITE+route
    tags = [f'<title>{escape(title)}</title>', f'<link rel="canonical" href="{url}">']
    for attr, fields in (
        ("name", {"description":description, "robots":"index,follow,max-image-preview:large,max-snippet:-1",
                  "twitter:card":"summary_large_image", "twitter:title":title,
                  "twitter:description":description, "twitter:image":SITE+PREVIEW,
                  "twitter:image:alt":PREVIEW_ALT}),
        ("property", {"og:type":"article" if article_image else "website",
                      "og:site_name":NAME, "og:locale":"en_US", "og:url":url,
                      "og:title":title,"og:description":description,
                      "og:image":SITE+PREVIEW, "og:image:width":"1200","og:image:height":"630",
                      "og:image:type":"image/jpeg","og:image:alt":PREVIEW_ALT})):
        for key,value in fields.items():
            tags.append(f'<meta {attr}="{key}" content="{escape(value, quote=True)}">')
    graph = structured_data(route, title, description, crumbs, kind, items, article_image)
    tags.append(f'<script type="application/ld+json">{graph}</script>')
    return '\n  '.join(tags)


def discovery(target, routes):
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in sorted(routes):
        entry = ET.SubElement(root,"url")
        ET.SubElement(entry,"loc").text = SITE+route
    ET.indent(root)
    ET.ElementTree(root).write(target/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    # JSON is excluded with HTTP X-Robots-Tag so rendering still has access to data.
    (target/'robots.txt').write_text(
        'User-agent: *\nAllow: /\nDisallow: /live/api/live\n\nSitemap: '+SITE+'/sitemap.xml\n')

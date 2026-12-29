"""Build only the public observer and homepage. No owner or engine files."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT/'public'/'site'


def build(target):
    target.mkdir(parents=True, exist_ok=False)
    (target/'live').mkdir()
    (target/'images').mkdir()
    nav = (SITE/'navigation.html').read_text()
    homepage = (SITE/'index.html').read_text().replace('<!-- KAIRO_NAV -->', nav)
    (target/'index.html').write_text(homepage)
    for name in ('navigation.css', 'site.css', 'site.js'):
        shutil.copyfile(SITE/name, target/name)
    for name in ('world.png', 'resident.png'):
        shutil.copyfile(ROOT/'docs'/'screenshots'/name, target/'images'/name)
    for name in ('mark.svg','app.js','map.js','portraits.js','atlas.js','icons.js','style.css','index.html'):
        text = (ROOT/'web'/name).read_text()
        if name == 'index.html':
            text = text.replace('src="/','src="/live/').replace('href="/','href="/live/')
            text = text.replace('</head>','<link rel="stylesheet" href="/navigation.css"></head>')
            text = text.replace('<body>', '<body>'+nav)
        if name == 'app.js':
            text = text.replace("'/api/", "'/live/api/").replace('"/mark.svg"', '"/live/mark.svg"')
        (target/'live'/name).write_text(text)


if __name__=='__main__':
    build(Path(sys.argv[1]))

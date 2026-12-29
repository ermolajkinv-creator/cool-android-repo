#!/usr/bin/env python3
"""Build a factual Google Play link index from public, signed-out HTML pages.

Use Python 3.10+ and an empty cache outside the project for a new snapshot.
No private APIs, account, ads, credentials, APKs, descriptions or image downloads.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "catalog" / "play.jsonl.gz"
BASE = "https://play.google.com"
DETAIL = "/store/apps/details?id="
USER_AGENT = "TerraStoreCatalog/1.0"
PKG = re.compile(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+")
ICON = re.compile(r"https://play-lh\.googleusercontent\.com/[a-zA-Z0-9_/-]+")
FEED = re.compile(r"AF_initDataCallback\(\{key: .{1,1000}?, data:")
LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
COUNTRIES = "US KZ DE RU IN BR JP KR FR GB ID MX TR".split()
CATEGORIES = """SOCIAL COMMUNICATION TOOLS PRODUCTIVITY VIDEO_PLAYERS ENTERTAINMENT
MUSIC_AND_AUDIO PHOTOGRAPHY SHOPPING BUSINESS MAPS_AND_NAVIGATION TRAVEL_AND_LOCAL
SPORTS PERSONALIZATION FINANCE FOOD_AND_DRINK EDUCATION AUTO_AND_VEHICLES ART_AND_DESIGN
COMICS HOUSE_AND_HOME LIFESTYLE HEALTH_AND_FITNESS BEAUTY PARENTING EVENTS
BOOKS_AND_REFERENCE WEATHER ANDROID_WEAR GAME_ACTION GAME_ADVENTURE GAME_ARCADE
GAME_BOARD GAME_CARD GAME_CASUAL GAME_EDUCATIONAL GAME_MUSIC GAME_PUZZLE
GAME_RACING GAME_ROLE_PLAYING GAME_SIMULATION GAME_SPORTS GAME_STRATEGY GAME_TRIVIA
GAME_WORD""".split()
LABELS = {
    "Социальные":"Social", "Связь":"Communication", "Инструменты":"Tools",
    "Работа":"Productivity", "Видеоплееры и редакторы":"Video Players", "Развлечения":"Entertainment",
    "Музыка и аудио":"Music", "Фотография":"Photography", "Покупки":"Shopping",
    "Бизнес":"Business", "Карты и навигация":"Navigation", "Путешествия и места":"Travel",
    "Спорт":"Sports", "Персонализация":"Personalization", "Финансы":"Finance",
    "Еда и напитки":"Food", "Образование":"Education", "Автомобили и транспорт":"Auto",
    "Искусство и дизайн":"Art", "Комиксы":"Comics", "Жилье и дом":"Home",
    "Стиль жизни":"Lifestyle", "Здоровье и фитнес":"Health", "Красота":"Beauty",
    "Родительство":"Parenting", "Мероприятия":"Events", "Книги и справочники":"Books",
    "Погода":"Weather", "Новости и журналы":"News", "Медицина":"Medical",
}
LABELS.update(dict.fromkeys(("Экшен Приключения Аркады Настольные Карточные Казуальные "
                            "Обучающие Музыкальные Головоломки Гонки Ролевые Симуляторы "
                            "Спортивные Стратегии Викторины Словесные").split(), "Games"))
# Priority controls order only. A matching live listing is required for every item.
FEATURED = """org.telegram.messenger com.google.android.youtube com.whatsapp
com.zhiliaoapp.musically com.mojang.minecraftpe com.roblox.client com.discord
com.instagram.android com.vkontakte.android com.spotify.music com.android.chrome
ru.yandex.searchplugin com.openai.chatgpt com.google.android.apps.bard
com.google.android.apps.maps com.google.android.gm com.google.android.apps.photos
com.yandex.browser ru.yandex.yandexmaps ru.yandex.music ru.yandex.taxi
com.valvesoftware.android.steam.community tv.twitch.android.app com.twitter.android
com.netflix.mediaclient com.duolingo com.github.android com.supercell.brawlstars
com.supercell.clashofclans com.tencent.ig com.miHoYo.GenshinImpact com.chess""".split()
PRIORITY = {pid:i for i,pid in enumerate(FEATURED)}
DETAILS = """com.google.android.youtube com.android.chrome ru.yandex.searchplugin
com.google.android.apps.maps com.google.android.gm com.google.android.apps.messaging
com.google.android.googlequicksearchbox com.google.android.deskclock com.google.android.apps.adm
com.twitter.android com.miHoYo.GenshinImpact""".split()


def clean(text):
    if not isinstance(text, str):
        return ""
    return " ".join(re.sub("[\u202a-\u202e\u2066-\u2069]", "", text).split())[:140]


def count_label(count):
    for divisor, label in ((10**9, " млрд"), (10**6, " млн"), (1000, " тыс."), (1, "")):
        if count >= divisor and count % divisor == 0:
            return f"{count // divisor}{label}+ скачиваний"


def make_record(package, title, author, image, category, count):
    name = clean(title)
    if not isinstance(package, str) or not PKG.fullmatch(package) or not name:
        return None
    row = dict(id=package, name=name, source="Google Play", category=category,
               url=BASE + DETAIL + package)
    if clean(author):
        row["author"] = clean(author)
    if isinstance(image, str) and ICON.fullmatch(image):
        row["icon"] = image + "=s144"
    if 0 < count <= 100_000_000_000:
        row["summary"] = count_label(count)
    return count, row


def data_blocks(html):
    # Read JSON literals only. Never run downloaded scripts.
    for m in FEED.finditer(html):
        try:
            yield json.JSONDecoder().raw_decode(html, m.end())[0]
        except ValueError:
            continue


def cards(block):
    if not isinstance(block, list):
        return
    if len(block) > 15 and isinstance(block[0], list) and len(block[0]) == 2 and block[0][1] == 7:
        try:
            package = block[0][0]
            if block[10][4][2] != DETAIL + package:
                return
            downloads = re.sub(r"\s", "", str(block[15]))
            count = int(downloads[:-1]) if re.fullmatch(r"[0-9]{1,12}\+", downloads) else 0
            result = make_record(package, block[3], block[14], block[1][3][2],
                                 LABELS.get(block[5],"Other"), count)
            if result:
                yield result
        except (IndexError, TypeError, KeyError):
            return
    else:
        for part in block:
            if isinstance(part, list):
                yield from cards(part)


def detail(html, pid, blocks):
    for chunk in LD.findall(html):
        try:
            item = json.loads(chunk)
            if item["@type"] != "SoftwareApplication":
                continue
            url = urllib.parse.urlsplit(item["url"])
            if (url.scheme, url.netloc) != ("https", "play.google.com"):
                continue
            if urllib.parse.parse_qs(url.query).get("id") != [pid]:
                continue
            title = item["name"]
            category = item["applicationCategory"]
            category = "Games" if category.startswith("GAME_") else {
                "VIDEO_PLAYERS":"Video Players", "NEWS_AND_MAGAZINES":"News",
                "TRAVEL_AND_LOCAL":"Travel"
            }.get(category,category.replace("_"," ").title())
            count = 0
            for block in blocks:
                try:
                    data = block[1][2]
                    n = data[13][1]
                    if data[0] == [title] and isinstance(n, int) and 0 < n <= 100_000_000_000:
                        count = n
                        break
                except (IndexError, TypeError, KeyError):
                    pass
            return make_record(pid, title, item["author"]["name"], item["image"], category, count)
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
    return None


class Pages:
    def __init__(self, path, offline):
        self.path = path
        self.offline = offline
        self.rules = urllib.robotparser.RobotFileParser(BASE + "/robots.txt")
        if not offline:
            self.rules.read()
            self.path.mkdir(exist_ok=True, parents=True)

    def get(self, key, url):
        cache = self.path / (key + ".html.gz")
        if cache.exists():
            return gzip.decompress(cache.read_bytes()).decode()
        if self.offline:
            return ""
        if not self.rules.can_fetch(USER_AGENT, url):
            raise RuntimeError(f"Access restricted by robots.txt: {url}")
        time.sleep(0.7)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,"Accept-Encoding":"gzip"})
        try:
            with urllib.request.urlopen(req,timeout=25) as r:
                if r.url.partition("?")[0] != url.partition("?")[0]:
                    return ""
                raw = r.read(8_000_000)
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                if b"AF_initDataCallback" not in raw:
                    raise RuntimeError("Unknown format. Stopping to protect the old catalog.")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return ""
            raise
        cache.write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
        return raw.decode()


def build(pages):
    apps = {}
    publishers = {}
    def add(html, pid=None):
        blocks = list(data_blocks(html))
        for block in blocks:
            for n, row in cards(block):
                if row["id"] in apps:
                    continue
                apps[row["id"]] = n, row
                author = row.get("author")
                if author:
                    publishers[author] = publishers.get(author,0) + 1
        if pid:
            result = detail(html, pid, blocks)
            if result:
                apps[pid] = result

    for pid in DETAILS:
        country = "KZ" if pid.startswith("ru.") else "US"
        add(pages.get("p_" + pid, BASE + DETAIL + pid + "&hl=ru&gl=" + country), pid)
    for country in COUNTRIES:
        for cat in CATEGORIES:
            add(pages.get(country+"_"+cat, BASE+"/store/apps/category/"+cat+"?hl=ru&gl="+country))
        print(country, len(apps), flush=True)
    by_frequency = sorted(publishers, key=lambda a: (-publishers[a], a))
    for author in by_frequency[:180]:
        key = "dev_" + hashlib.sha256(author.encode()).hexdigest()[:16]
        url = BASE+"/store/apps/developer?id="+urllib.parse.quote_plus(author)+"&hl=ru&gl=US"
        add(pages.get(key, url))
    print("Publishers", len(apps), flush=True)
    return [apps[pid][1] for pid in sorted(apps,
        key=lambda pid:(PRIORITY.get(pid,len(PRIORITY)), -apps[pid][0], pid))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="directory outside the project")
    parser.add_argument("--offline", action="store_true", help="use cached pages only")
    parser.add_argument("--out",type=Path,default=OUT)
    options = parser.parse_args()
    rows = build(Pages(options.cache,options.offline))
    if len(rows) < 4200 or not all(row.get("icon") for row in rows[:12]):
        sys.exit("Incomplete snapshot, previous output retained.")
    raw = "".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in rows)
    options.out.parent.mkdir(parents=True,exist_ok=True)
    tmp = options.out.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(raw.encode(),compresslevel=9,mtime=0))
    tmp.replace(options.out)
    print(options.out,len(rows))


if __name__ == "__main__":
    main()

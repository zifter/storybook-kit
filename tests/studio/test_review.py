"""Studio review views against the synthetic fixture library (tests/studio/fixture_library.py):
current text versus built edition, the overview's decisions, the standalone edition,
receipts, the contact sheet, scene comparison, versions, the cast and error pages."""

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "plugins/storybook-kit/studio"))
sys.path.insert(0, str(HERE))

from fastapi.testclient import TestClient  # noqa: E402
from fixture_library import BOOK, DRAFT, make_library, write  # noqa: E402

from storybook_studio.app import app  # noqa: E402

PAGE = {"accept": "text/html"}


def links(html: str) -> list[str]:
    return [
        unquote(href.replace("&amp;", "&"))
        for href in re.findall(r'(?:href|src)="(/storybook/[^"#]*)', html)
    ]


class FixtureCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = make_library(Path(cls.tmp.name).resolve() / "library")
        cls.book = cls.root / BOOK
        cls.previous = os.environ.get("STORYBOOK_STUDIO_LIBRARY")
        os.environ["STORYBOOK_STUDIO_LIBRARY"] = str(cls.root)
        cls.client = TestClient(app)
        cls.url = f"/storybook/{BOOK}"

    @classmethod
    def tearDownClass(cls):
        if cls.previous is None:
            os.environ.pop("STORYBOOK_STUDIO_LIBRARY", None)
        else:
            os.environ["STORYBOOK_STUDIO_LIBRARY"] = cls.previous
        cls.tmp.cleanup()

    def get(self, url: str, status: int = 200, **kwargs):
        response = self.client.get(url, **kwargs)
        self.assertEqual(response.status_code, status, f"{url}: {response.text[:300]}")
        return response


class CurrentVersusBuiltTest(FixtureCase):
    def test_manuscript_is_labelled_current_and_flags_the_built_edition(self):
        page = self.get(f"{self.url}/files/manuscript").text
        self.assertIn("<strong>Current manuscript</strong> · English (en)", page)
        self.assertIn("<code>manuscript/v03.md</code>", page)
        self.assertIn("Owner approval: stale", page)
        self.assertIn("2 scenes differ</a></strong>", page)
        self.assertIn('from=edition#scene-S01">S01</a>', page)
        self.assertIn('from=edition#scene-S03">S03</a>', page)
        # The primary text declares its own language even without ?lang.
        self.assertIn('<article class="project-document" lang="en"', page)
        self.assertIn("data-language-page", page)

    def test_reading_is_labelled_built_with_its_source(self):
        page = self.get(f"{self.url}/view/preview").text
        self.assertIn("<strong>Built edition</strong> · English (en)", page)
        self.assertIn("<code>editions/v01/index.html</code>", page)
        self.assertIn("built from <code>manuscript/v02.md</code>", page)
        self.assertIn("2 scenes differ", page)
        self.assertIn('href="/storybook/lantern-bay/files/manuscript" data-keep-scene>', page)
        russian = self.get(f"{self.url}/view/preview?lang=ru").text
        self.assertIn("built from <code>manuscript/v01.ru.md</code>", russian)
        self.assertIn('href="/storybook/lantern-bay/files/manuscript?lang=ru" data-keep-scene', russian)

    def test_same_words_and_unknown_source_are_reported_distinctly(self):
        from storybook_studio import versions

        same = versions.freshness(
            self.book / "manuscript/v02.md", None, self.book / "editions/v01/edition.json"
        )
        self.assertEqual(same["status"], "same")
        unknown = versions.freshness(self.book / "manuscript/v02.md", None, None)
        self.assertEqual(unknown["status"], "unknown")
        html = versions.freshness(
            self.book / "manuscript/v03.md", self.book / "editions/v01/index.html", None
        )
        self.assertEqual(html["scenes"], ["S01", "S03"])


class OverviewTest(FixtureCase):
    def test_overview_shows_stage_decisions_and_evidence(self):
        page = self.get(self.url).text
        self.assertIn("Next step:", page)
        self.assertIn(">Review current text</a>", page)
        self.assertIn(">Read built edition</a>", page)
        self.assertIn("Brief</th><td><span class=\"status status-approved\">Confirmed", page)
        self.assertIn("Text approval · English (en)", page)
        self.assertIn("Approval is stale", page)
        self.assertIn("Text approval · Русский (ru)", page)
        self.assertIn("Current text approval missing", page)
        self.assertIn("approval.py record --language ru", page)
        self.assertIn("Self-check", page)
        self.assertIn("Built edition · English (en)", page)
        self.assertIn("2 scenes differ", page)
        self.assertIn("Cast approval", page)
        self.assertIn("mira-expressions is new", page)
        self.assertIn("2 turnaround sheets · 1 expression sheet · height line-up", page)
        self.assertIn('data-url="/storybook/lantern-bay/api/audit"', page)

    def test_review_api_reports_the_same_data(self):
        data = self.get(f"{self.url}/api/review").json()
        english, russian = data["languages"]
        self.assertEqual(english["approval"]["status"], "stale")
        self.assertEqual(english["freshness"]["scenes"], ["S01", "S03"])
        self.assertEqual(english["edition_source"], "manuscript/v02.md")
        self.assertEqual(russian["approval"]["status"], "missing")
        self.assertEqual(data["cast"]["expressions"], ["mira-expressions"])
        self.assertEqual(data["cast"]["lineup"], ["lineup"])
        self.assertEqual(data["cast"]["approval"]["status"], "stale")
        self.assertEqual(data["selected_style"], "watercolor")
        stages = {stage["stage"]: stage["status"] for stage in data["stage"]["stages"]}
        self.assertEqual(stages["approve"], "stale")

    def test_audit_api_runs_the_ordinary_audit_and_the_publishing_check(self):
        data = self.get(f"{self.url}/api/audit").json()
        self.assertTrue(data["audit"]["ran"], data["audit"])
        self.assertTrue(data["publishing"]["ran"], data["publishing"])
        self.assertIn("--require-approval", data["publishing"]["command"])
        self.assertFalse(data["publishing"]["ok"])
        self.assertTrue(
            any("ru" in problem and "not approved" in problem for problem in data["publishing"]["problems"])
        )
        self.assertIn("checked_at", data["audit"])

    def test_library_card_says_edition_available_and_next_step(self):
        page = self.get("/").text
        self.assertIn("Edition available", page)
        self.assertIn("No edition yet", page)
        self.assertIn('class="card-next">Next:', page)
        self.assertIn("EN · RU", page)
        draft = self.get(f"/storybook/{DRAFT}").text
        self.assertNotIn(">Read built edition<", draft)


class StandaloneEditionTest(FixtureCase):
    def test_external_assets_edition_shows_every_image(self):
        response = self.get(f"{self.url}/view/preview/standalone")
        policy = response.headers["Content-Security-Policy"]
        self.assertIn("img-src 'self' data:", policy)
        self.assertNotIn("script-src", policy)
        images = re.findall(r'<img src="([^"]+)"', response.text)
        self.assertEqual(len(images), 3)
        for src in images:
            image = self.get(src)
            self.assertTrue(image.headers["content-type"].startswith("image/"), src)
        self.assertIn('<html lang="en">', response.text)
        self.assertIn('href="/storybook/lantern-bay/view/preview/standalone?lang=ru"', response.text)
        self.assertIn('<html lang="ru">', self.get(f"{self.url}/view/preview/standalone?lang=ru").text)

    def test_reading_view_links_to_standalone_and_the_original(self):
        page = self.get(f"{self.url}/view/preview").text
        self.assertIn('href="/storybook/lantern-bay/view/preview/standalone"', page)
        self.assertIn("Original HTML file", page)

    def test_original_html_may_load_its_own_images(self):
        raw = self.get(f"{self.url}/materials/editions/v01/index.html?raw=1")
        policy = raw.headers["Content-Security-Policy"]
        self.assertIn("sandbox", policy)
        self.assertIn("img-src 'self' data:", policy)
        self.assertNotIn("allow-scripts", policy)
        self.get(f"{self.url}/materials/editions/v01/images/S01.png")

    def test_a_language_link_inside_the_edition_stays_in_studio(self):
        from storybook_studio.library import local_link

        edition = self.book / "editions/v01/index.html"
        routes = {self.book / "editions/v01/index.ru.html": "/ru-view"}
        self.assertEqual(
            local_link(self.book, edition, BOOK, "index.ru.html", False, routes), "/ru-view"
        )


class ReceiptTest(FixtureCase):
    def test_every_receipt_link_on_every_scene_page_opens(self):
        scenes = self.get(f"{self.url}/scenes").text
        pages = sorted(set(re.findall(r'href="(/storybook/lantern-bay/scenes/S[0-9]+)"', scenes)))
        self.assertEqual(len(pages), 3)
        followed = 0
        for page in pages:
            html = self.get(page).text
            for link in links(html):
                if "/attempts/" in link and "/materials/" not in link:
                    self.get(link)
                    followed += 1
        self.assertGreaterEqual(followed, 4)

    def test_receipt_view_shows_status_inputs_checks_and_a_way_back(self):
        page = self.get(f"{self.url}/scenes/S01/attempts/v03").text
        self.assertIn("S01 v03 · receipt", page)
        self.assertIn("<dt>Status</dt><dd>failed</dd>", page)
        self.assertIn("The generator refused", page)
        self.assertIn("Checks · <code>scenes/S01/attempts/v03/checks.json</code>", page)
        self.assertIn("character: mira</a>", page)
        self.assertIn('href="/storybook/lantern-bay/scenes/S01#attempt-v03"', page)
        self.assertIn("Full receipt (JSON)", page)
        self.assertIn("selected for the next build", self.get(f"{self.url}/scenes/S01/attempts/v01").text)

    def test_unknown_attempts_and_raw_json_stay_unavailable(self):
        self.get(f"{self.url}/scenes/S01/attempts/v09", 404)
        self.get(f"{self.url}/scenes/S01/attempts/..%2Fv01", 404)
        self.get(f"{self.url}/scenes/S01/attempts/x", 404)
        self.get(f"{self.url}/materials/renders/s01/attempts/v01.json?raw=1", 404)


class ContactSheetTest(FixtureCase):
    def test_single_image_sheet_and_selected_scenes_in_reading_order(self):
        page = self.get(f"{self.url}/view/contact_sheet").text
        self.assertIn("Selected scenes in reading order", page)
        order = re.findall(r'<figure data-scene="(S[0-9]+)">', page)
        self.assertEqual(order, ["S01", "S02", "S03"])
        self.assertIn('class="contact-whole"', page)
        self.assertIn("/materials/editions/contact-sheet.png", page)
        self.assertNotIn("no available illustrations", page)
        self.assertIn('href="/storybook/lantern-bay/materials/editions/contact-sheet.html?raw=1"', page)

    def test_parser_reads_a_lone_image_as_the_whole_sheet(self):
        from storybook_studio.contact_sheet import read_contact_sheet

        cards = read_contact_sheet(self.book / "editions/contact-sheet.html")
        self.assertEqual(len(cards), 1)
        self.assertTrue(cards[0].whole)
        self.assertEqual(cards[0].source, "contact-sheet.png")


class ContactSheetStatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.previous = os.environ.get("STORYBOOK_STUDIO_LIBRARY")
        os.environ["STORYBOOK_STUDIO_LIBRARY"] = str(self.root)
        self.client = TestClient(app)

    def tearDown(self):
        if self.previous is None:
            os.environ.pop("STORYBOOK_STUDIO_LIBRARY", None)
        else:
            os.environ["STORYBOOK_STUDIO_LIBRARY"] = self.previous
        self.tmp.cleanup()

    def sheet(self, html: str) -> str:
        write(self.root / "b/sheet.html", html)
        write(
            self.root / "b/project.json",
            {"schema_version": 1, "id": "b", "title": "B", "artifacts": {"contact_sheet": "sheet.html"}},
        )
        return self.client.get("/storybook/b/view/contact_sheet").text

    def test_missing_image_and_unreadable_sheet_are_named(self):
        self.assertIn("Image unavailable", self.sheet('<img src="gone.jpg" alt="3">'))
        self.assertIn("Cannot parse this sheet", self.sheet("<p>nothing here</p>"))


class SceneComparisonTest(FixtureCase):
    def test_spec_strip_and_two_images_come_before_the_details(self):
        page = self.get(f"{self.url}/scenes/S01").text
        spec = page.index('class="scene-spec')
        strip = page.index('class="attempt-strip"')
        compare = page.index('id="compare"')
        details = page.index('id="variants"')
        self.assertLess(spec, strip)
        self.assertLess(strip, compare)
        self.assertLess(compare, details)
        self.assertIn("<strong>A</strong> · v01 · selected baseline", page)
        self.assertIn("<strong>B</strong> · v02", page)
        self.assertIn('rel="next" href="/storybook/lantern-bay/scenes/S02"', page)
        self.assertIn('<h3 id="failed">v03 · failed', page)
        self.assertIn("Select S01 v02 for the next build", page)
        self.assertIn("editions already built stay unchanged", page)
        self.assertIn('class="variant-select-status"', page)
        self.assertIn("Comment on S01 v02", page)
        self.assertIn("Comment on scene S01", page)

    def test_any_two_attempts_can_be_compared(self):
        page = self.get(f"{self.url}/scenes/S01?a=v02&b=v01").text
        self.assertIn("<strong>A</strong> · v02", page)
        self.assertIn("<strong>B</strong> · v01 · selected", page)
        self.assertIn('rel="prev"', self.get(f"{self.url}/scenes/S02").text)

    def test_a_selection_without_a_receipt_is_kept_and_named(self):
        page = self.get(f"{self.url}/scenes/S03").text
        self.assertIn("selected image · no matching receipt", page)
        self.assertIn("It stays selected until you choose another attempt", page)
        index = self.get(f"{self.url}/scenes").text
        self.assertIn("Selected image · no matching receipt", index)
        self.assertIn('2 images · <a href="/storybook/lantern-bay/scenes/S01#failed">1 failed</a>', index)
        counts = {s["scene"]: s for s in self.get(f"{self.url}/api/scenes").json()["scenes"]}
        self.assertEqual((counts["S01"]["images"], counts["S01"]["failed"]), (2, 1))
        self.assertFalse(counts["S03"]["selected_receipt"])


class VersionsTest(FixtureCase):
    def test_versions_list_marks_current_approved_and_built(self):
        page = self.get(f"{self.url}/versions").text
        self.assertIn("status-current\">current", page)
        self.assertIn("approved 2026-12-03", page)
        self.assertIn("status-built\">built edition", page)
        self.assertIn('value="edition" selected', page)
        self.assertIn("2 of 3 scenes differ", page)
        self.assertIn('id="scene-S01"', page)
        self.assertIn("<del>Dad carried</del>", page)
        self.assertIn("<ins>Mum folded</ins>", page)
        self.assertIn("Unchanged: S02", page)

    def test_compare_two_versions_per_language(self):
        page = self.get(f"{self.url}/versions?lang=ru&from=v01.ru.md&to=v02.ru.md").text
        self.assertIn("Русский (ru)", page)
        self.assertIn('id="scene-S01"', page)
        self.assertIn("<ins>Мама сложила карту в карман.</ins>", page)
        self.assertIn('name="lang" value="ru"', page)

    def test_an_earlier_version_opens_read_only_with_a_label(self):
        page = self.get(f"{self.url}/materials/manuscript/v01.md").text
        self.assertIn("<strong>Earlier version</strong>", page)
        self.assertIn("read-only", page)
        self.assertIn('data-editable=""', page)
        self.assertIn("from=v01.md", page)
        current = self.get(f"{self.url}/materials/manuscript/v03.md").text
        self.assertIn("<strong>Current manuscript</strong>", current)
        self.assertIn('data-editable="manuscript"', current)

    def test_paragraph_editor_learns_the_new_version_and_the_approval(self):
        text = self.get(f"{self.url}/workspace/text/manuscript").json()
        page = self.get(f"{self.url}/workspace/text/manuscript/paragraph/5?revision={text['revision']}").json()
        self.assertEqual(page["path"], "manuscript/v03.md")
        self.assertEqual(page["next_version"], "manuscript/v04.md")
        self.assertEqual(page["approval"], "stale")
        ru = self.client.get(f"{self.url}/workspace/text/manuscript?lang=ru").json()
        paragraph = self.get(
            f"{self.url}/workspace/text/manuscript/paragraph/5?revision={ru['revision']}&lang=ru"
        ).json()
        self.assertEqual(paragraph["next_version"], "manuscript/v03.ru.md")
        self.assertEqual(paragraph["approval"], "missing")


class CastTest(FixtureCase):
    def test_sheets_expressions_and_line_up_are_together(self):
        page = self.get(f"{self.url}/characters").text
        self.assertIn("<h1>Cast</h1>", page)
        self.assertIn("Cast approval: <span class=\"status status-stale\">stale", page)
        self.assertLess(page.index('id="cast-lineup"'), page.index('id="cast-characters"'))
        self.assertIn("<strong>Height line-up</strong>", page)
        self.assertIn("<strong>Turnaround sheet</strong> · Mira · turnaround · v02", page)
        self.assertIn("<strong>Expression sheet</strong> · Mira · expressions", page)
        self.assertIn("Not in the cast approval", page)
        self.assertIn("Approved on 2026-12-04", page)
        self.assertIn("Make the raincoat brighter", page)  # earlier note on board v01
        self.assertIn('<a class="cast-state" href="/storybook/lantern-bay/materials/characters/mira/default.md">', page)
        board = self.get(f"{self.url}/artbook").text
        self.assertIn('href="/storybook/lantern-bay/characters#cast-lineup"', board)

    def test_navigation_names(self):
        page = self.get(self.url).text
        for label in ("Cast", "Character studies", "Scene studies", "Render variants",
                      "Built edition", "Contact sheet", "Current manuscript", "Versions and changes"):
            self.assertIn(f">{label}</a>", page)


class LegacyLineupTest(unittest.TestCase):
    def test_legacy_height_card_is_the_line_up(self):
        from storybook_studio.artbook import Board
        from storybook_studio.characters import cast_cards

        board = Board.model_validate(
            {
                "schema_version": 1,
                "version": "v06",
                "items": [
                    {"id": "family-height", "kind": "scene", "title": "Heights", "image": "a.png"},
                    {"id": "scale", "kind": "scene", "title": "Sizes", "image": "b.png"},
                    {"id": "s01", "kind": "scene", "title": "S01", "image": "c.png"},
                    {"id": "hero", "kind": "character", "title": "Hero", "image": "d.png"},
                ],
            }
        )
        cards = cast_cards(board)
        self.assertEqual([item.id for item in cards["lineup"]], ["family-height", "scale"])
        self.assertEqual([item.id for item in cards["sheets"]], ["hero"])


class LanguageAndNavigationTest(FixtureCase):
    def test_language_is_kept_in_language_views_and_the_skip_link_targets_the_book(self):
        page = self.get(f"{self.url}/view/preview?lang=ru").text
        self.assertIn('href="/storybook/lantern-bay/files/manuscript?lang=ru" data-node="manuscript"', page)
        self.assertIn('href="/storybook/lantern-bay?lang=ru" data-node="overview"', page)
        self.assertIn('href="/storybook/lantern-bay/view/preview" hreflang="en" aria-label="English (en)"', page)
        self.assertIn('class="skip-link" href="#book-content"', page)
        self.assertIn('id="book-content" tabindex="-1"', page)
        overview = self.get(f"{self.url}?lang=ru").text
        self.assertIn(f'href="{self.url}/files/manuscript?lang=ru">Review current text', overview)

    def test_page_errors_are_pages_and_api_errors_stay_json(self):
        page = self.get(f"{self.url}/files/manuscript?lang=de", 404, headers=PAGE)
        self.assertIn("text/html", page.headers["content-type"])
        self.assertIn("No language", page.text)
        self.assertIn(f'href="{self.url}">Back to the book</a>', page.text)
        api = self.get(f"{self.url}/api/scenes/S99/selection", 405)
        self.assertIn("application/json", api.headers["content-type"])
        unknown = self.get(f"{self.url}/no-such-view", 404, headers=PAGE)
        self.assertIn("Back to the book", unknown.text)
        missing = self.client.get(f"{self.url}/files/manuscript?lang=de")
        self.assertEqual(missing.json()["detail"], "No language 'de' in this book")

    def test_edition_without_head_does_not_repeat_its_title(self):
        from storybook_studio.edition import read_edition

        path = Path(self.tmp.name) / "plain.html"
        path.write_text("<meta charset=utf-8><title>Duplicate</title><h1>Real</h1>", encoding="utf-8")
        self.assertEqual(read_edition(path, lambda target, image: None), "<h1>Real</h1>")


class EveryLinkTest(FixtureCase):
    def test_every_studio_link_in_the_fixture_opens(self):
        seen, queue, broken = set(), ["/"], []
        while queue:
            url = queue.pop()
            if url in seen:
                continue
            seen.add(url)
            response = self.client.get(url, headers=PAGE)
            if response.status_code >= 400:
                broken.append((response.status_code, url))
                continue
            if "text/html" in response.headers.get("content-type", "") and "raw=1" not in url:
                queue.extend(link for link in links(response.text) if urlsplit(link).path)
        self.assertEqual(broken, [])
        self.assertGreater(len(seen), 40)


if __name__ == "__main__":
    unittest.main()

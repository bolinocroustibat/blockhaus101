"""Tests for weekly exhibition generation, without calling external services."""

import importlib
from datetime import date, datetime
from io import StringIO
from unittest.mock import MagicMock, patch

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase

from blockhaus101_app.models import Artist, ArtistBiography, Exhibition, ExhibitionTitle
from blockhaus101_app.tests.factories import make_artist, make_exhibition, make_language

SUNDAY = date(2026, 12, 27)
THIS_WEEK = (datetime(2026, 12, 21), datetime(2026, 12, 27, 23, 59, 59, 999999))
NEXT_WEEK = (datetime(2026, 12, 28), datetime(2027, 1, 3, 23, 59, 59, 999999))


def _fake_create(startdate: datetime, enddate: datetime) -> Exhibition:
    return make_exhibition(make_artist(), startdate=startdate, enddate=enddate)


class TestWeekToFill(TestCase):
    def test_fills_this_week_when_it_is_free(self) -> None:
        self.assertEqual(Exhibition.week_to_fill(SUNDAY), THIS_WEEK)

    def test_fills_next_week_when_this_one_is_taken(self) -> None:
        make_exhibition(make_artist(), startdate=THIS_WEEK[0], enddate=THIS_WEEK[1])

        self.assertEqual(Exhibition.week_to_fill(SUNDAY), NEXT_WEEK)

    def test_fills_nothing_when_both_weeks_are_taken(self) -> None:
        make_exhibition(make_artist(), startdate=THIS_WEEK[0], enddate=THIS_WEEK[1])
        make_exhibition(make_artist(), startdate=NEXT_WEEK[0], enddate=NEXT_WEEK[1])

        self.assertIsNone(Exhibition.week_to_fill(SUNDAY))

    def test_a_show_running_into_next_week_takes_it(self) -> None:
        make_exhibition(
            make_artist(),
            startdate=datetime(2026, 12, 22, 15, 37),
            enddate=datetime(2026, 12, 29, 15, 37),
        )

        self.assertIsNone(Exhibition.week_to_fill(SUNDAY))


@patch.object(Exhibition, "create_for_week", side_effect=_fake_create)
class TestGenerateNext(TestCase):
    def test_running_twice_creates_one_exhibition(self, create: MagicMock) -> None:
        make_exhibition(make_artist(), startdate=THIS_WEEK[0], enddate=THIS_WEEK[1])

        first = Exhibition.generate_next(SUNDAY)
        second = Exhibition.generate_next(SUNDAY)

        assert first is not None
        self.assertEqual((first.startdate, first.enddate), NEXT_WEEK)
        self.assertIsNone(second)
        create.assert_called_once_with(*NEXT_WEEK)

    def test_a_failure_saves_nothing(self, create: MagicMock) -> None:
        def save_then_fail(startdate: datetime, enddate: datetime) -> Exhibition:
            _fake_create(startdate, enddate)
            raise RuntimeError("image API down")

        create.side_effect = save_then_fail

        with self.assertRaises(RuntimeError):
            Exhibition.generate_next(SUNDAY)

        self.assertFalse(Exhibition.objects.exists())


class TestCreateForWeek(TestCase):
    def test_saves_every_part_with_the_given_dates(self) -> None:
        french = make_language("fr", "French")
        english = make_language("en", "English")
        discipline = make_artist(language=french).discipline

        def fake_artist(artist: Artist) -> None:
            artist.name = "Ada Lovelace"
            artist.gender = "f"
            artist.discipline = discipline

        def fake_titles(exhibition: Exhibition) -> dict[str, ExhibitionTitle]:
            return {
                "fr": ExhibitionTitle(language=french, exhibition=exhibition, text="verre"),
                "en": ExhibitionTitle(language=english, exhibition=exhibition, text="glass"),
            }

        def fake_bios(artist: Artist, expo_titles: dict) -> dict[str, ArtistBiography]:
            return {
                "fr": ArtistBiography(language=french, artist=artist, text="Née."),
                "en": ArtistBiography(language=english, artist=artist, text="Born."),
            }

        with (
            patch.object(Artist, "generate", fake_artist),
            patch.object(Exhibition, "generate_titles", fake_titles),
            patch.object(Exhibition, "generate_image") as generate_image,
            patch.object(Artist, "generate_bios", fake_bios),
            patch("blockhaus101_app.helpers.exhibition_text.create_exhibition_texts") as texts,
        ):
            exhibition = Exhibition.create_for_week(*NEXT_WEEK)

        exhibition.refresh_from_db()
        self.assertEqual((exhibition.startdate, exhibition.enddate), NEXT_WEEK)
        self.assertEqual(exhibition.artist.name, "Ada Lovelace")
        self.assertEqual(ExhibitionTitle.objects.filter(exhibition=exhibition).count(), 2)
        self.assertEqual(ArtistBiography.objects.filter(artist=exhibition.artist).count(), 2)
        generate_image.assert_called_once()
        texts.assert_called_once_with(exhibition)


class TestGenerateExhibitionCommand(TestCase):
    def test_without_save_only_prints_the_week(self) -> None:
        out = StringIO()
        with patch.object(Exhibition, "create_for_week") as create:
            call_command("generate_exhibition", stdout=out)

        self.assertIn("Would generate the exhibition from", out.getvalue())
        create.assert_not_called()

    def test_save_generates_then_does_nothing(self) -> None:
        out = StringIO()
        with patch.object(Exhibition, "create_for_week", side_effect=_fake_create):
            call_command("generate_exhibition", "--save", stdout=out)
            call_command("generate_exhibition", "--save", stdout=out)
            call_command("generate_exhibition", "--save", stdout=out)

        self.assertEqual(out.getvalue().count("Generated exhibition"), 2)
        self.assertIn("This week and next week already have an exhibition.", out.getvalue())
        self.assertEqual(Exhibition.objects.count(), 2)


class TestAlignLatestExhibitionMigration(TestCase):
    def setUp(self) -> None:
        module = importlib.import_module(
            "blockhaus101_app.migrations.0019_align_latest_exhibition_on_week"
        )
        self.align = module.align_latest_exhibition

    def test_ends_the_latest_show_on_the_sunday_of_its_week(self) -> None:
        artist = make_artist()
        older = make_exhibition(
            artist,
            startdate=datetime(2026, 12, 15, 15, 37),
            enddate=datetime(2026, 12, 22, 15, 37),
        )
        latest = make_exhibition(
            artist,
            startdate=datetime(2026, 12, 22, 15, 37),
            enddate=datetime(2026, 12, 29, 15, 37),
        )

        self.align(apps, None)

        latest.refresh_from_db()
        older.refresh_from_db()
        self.assertEqual(latest.enddate, THIS_WEEK[1])
        self.assertEqual(older.enddate, datetime(2026, 12, 22, 15, 37))
        self.assertEqual(Exhibition.week_to_fill(SUNDAY), NEXT_WEEK)

    def test_does_nothing_without_exhibitions(self) -> None:
        self.align(apps, None)

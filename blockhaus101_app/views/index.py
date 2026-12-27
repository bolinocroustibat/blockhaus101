from babel.dates import format_date
from django.http import Http404, HttpResponse
from django.shortcuts import render

from base_data_app.models import Language
from blockhaus101.settings import logger
from blockhaus101_app.helpers import image_size
from blockhaus101_app.models import (
    ArtistBiography,
    Exhibition,
    ExhibitionText,
    ExhibitionTitle,
)


def index(request, lang: str) -> HttpResponse:
    language = Language.objects.get(code=lang)

    # The cron generates exhibitions. Between two of them, the last one stays on show.
    exhibition = Exhibition.get_displayed()
    if exhibition is None:
        logger.error("There is no exhibition to show")
        raise Http404("No exhibition yet")

    exhibition_title = ExhibitionTitle.objects.get(language=language, exhibition=exhibition)
    artist = exhibition.artist
    bio = ArtistBiography.objects.get(language=language, artist=artist)
    logger.info(f'Displayed exhibition: {artist.name} "{exhibition_title.text}" ({exhibition.pk})')
    expo_text = ExhibitionText.objects.filter(language=language, exhibition=exhibition).last()
    if not expo_text:
        logger.error(
            f"No exhibition text found for exhibition {exhibition.pk} in language {language.code}"
        )

    image_width, image_height = image_size(exhibition.image1)
    return render(
        request,
        f"{lang}/index.html",
        {
            "lang": lang,
            "expo_startdate": format_date(exhibition.startdate.date(), format="long", locale=lang)
            if exhibition.startdate
            else "",
            "expo_enddate": format_date(exhibition.enddate.date(), format="long", locale=lang)
            if exhibition.enddate
            else "",
            "artist_name": artist.name,
            "artist_bio": bio.text,
            "expo_title": exhibition_title.text,
            "expo_text": expo_text.text
            if expo_text
            else "",  # Handle None case with error already logged
            "expo_image1": exhibition.image1.url if exhibition.image1 else None,
            "expo_image_width": image_width,
            "expo_image_height": image_height,
            "artist_gender": artist.gender,
            "expo_url": exhibition.page_url(lang),
        },
    )

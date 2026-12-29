import datetime as dt
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.http import QueryDict
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now
from wagtail.models import Page

from home.models import EventsBlock, SidePanelStreamBlock

from .models import Calendar, Centre, Event, EventPage
from .templatetags.upcoming_events import show_upcoming_events


class UpcomingEventsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        root = Page.get_first_root_node()
        cls.start = dt.datetime(
            now().year + 1, 1, 15, 12, tzinfo=dt.timezone.utc
        )
        for i, code in enumerate(('KSL', 'OB', 'KTL')):
            centre = root.add_child(instance=Centre(
                title=code, code=code, address='Oslo', map_query=code,
            ))
            calendar = Calendar.objects.create(centre=centre, public=True)
            page = centre.add_child(instance=EventPage(
                title=f'Event {code}', master_event_id=code, calendar=calendar,
                google_cal_url=f'https://example.org/{code}',
            ))
            start = cls.start + dt.timedelta(hours=i)
            Event.objects.create(
                event_id=code, event_page=page, centre=centre,
                start=start, end=start + dt.timedelta(hours=1),
            )

    def test_editor_saves_multiple_calendar_codes(self):
        block = EventsBlock().child_blocks['centre_code']
        data = QueryDict('cal=OB&cal=KTL')
        codes = block.clean(block.value_from_datadict(data, {}, 'cal'))
        self.assertEqual(codes, ['OB', 'KTL'])
        self.assertEqual(block.to_python(block.get_prep_value(codes)), codes)

    def test_editor_only_offers_public_calendars(self):
        block = EventsBlock().child_blocks['centre_code']
        Calendar.objects.filter(centre__code='OB').update(public=False)
        self.assertEqual(
            list(block.field.choices), [('KSL', 'KSL'), ('KTL', 'KTL')]
        )
        with self.assertRaises(ValidationError):
            block.clean(['OB'])

    def test_clearing_selection_shows_all_upcoming_events(self):
        block = EventsBlock().child_blocks['centre_code']
        codes = block.clean(block.value_from_datadict(QueryDict(), {}, 'cal'))
        yesterday = now() - dt.timedelta(days=1)
        Event.objects.create(
            event_id='past', centre=Centre.objects.get(code='KTL'),
            start=yesterday, end=yesterday + dt.timedelta(hours=1),
        )
        result = show_upcoming_events(3, codes, True)
        self.assertEqual(result['count'], 3)
        self.assertEqual(result['centre_query'], '')

    def test_old_sidepanels_keep_single_and_all_calendar_selections(self):
        cases = [('KTL', ['KTL']), ('ALL', ['KSL', 'OB', 'KTL'])]
        for saved, expected in cases:
            with self.subTest(saved=saved):
                panel = SidePanelStreamBlock().to_python([{
                    'type': 'eventviewer',
                    'value': {'centre_code': saved, 'count': '3'},
                }])
                codes = panel[0].value['centre_code']
                result = show_upcoming_events(3, codes, False)
                self.assertEqual(
                    [e.event_id for e in result['events']], expected
                )
                if saved == 'KTL':
                    self.assertEqual(
                        result['title'], 'Kommende aktiviteter på KTL'
                    )

    def test_calendar_filter_precedes_limit_and_month_grouping(self):
        result = show_upcoming_events(1, ['KTL', 'OB'], True)
        self.assertEqual([e.event_id for e in result['events']], ['OB'])
        self.assertEqual(result['count'], 2)
        month = self.start.strftime('%B')
        self.assertEqual(
            [e.event_id for e in result['full'][month]], ['OB', 'KTL']
        )

    def test_month_link_keeps_the_selected_calendars(self):
        codes = ['OB', 'KTL']
        block = EventsBlock()
        html = block.render(block.to_python({
            'centre_code': codes, 'count': '3', 'display_all': True,
        }))
        url = reverse('display_month', args=[self.start.strftime('%B')])
        url += '?' + urlencode({'centre': codes}, doseq=True)
        self.assertIn(url.replace('&', '&amp;'), html)
        response = self.client.get(url)
        self.assertContains(response, 'Event OB')
        self.assertContains(response, 'Event KTL')
        self.assertNotContains(response, 'Event KSL')

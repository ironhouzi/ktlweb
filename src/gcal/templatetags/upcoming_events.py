import datetime as dt

from collections import OrderedDict
from urllib.parse import urlencode

from django import template
from django.utils.timezone import now as django_now
from gcal.models import Event, Centre

from ktlweb.settings.base import DEBUG_DATE_SKEW

register = template.Library()


@register.inclusion_tag('gcal/tags/upcoming_events.html')
def show_upcoming_events(count, centre_code, display_all):
    if count is not None:
        count = min(max(1, int(count)), 10)

    now = django_now() - dt.timedelta(days=DEBUG_DATE_SKEW)

    title = 'Kommende aktiviteter'
    events = Event.objects.filter(end__gte=now).order_by('start')
    if centre_code:
        events = events.filter(centre__code__in=centre_code)
        if len(centre_code) == 1:
            centre = Centre.objects.filter(code=centre_code[0]).first()
            if centre:
                title = 'Kommende aktiviteter på {}'.format(centre.title)

    grouped = OrderedDict()

    for event in events:
        key = event.start.strftime('%B')

        try:
            grouped[key].append(event)
        except KeyError:
            grouped[key] = []
            grouped[key].append(event)

    return {
        'events': events[:count],
        'count': len(events),
        'title': title,
        'centre_query': urlencode({'centre': centre_code}, doseq=True),
        'full': grouped,
        'display_all': display_all
    }


@register.inclusion_tag('gcal/tags/upcoming_events.html')
def show_event_instances(count, event_page):
    if count is not None:
        count = min(max(1, int(count)), 10)

    now = django_now() - dt.timedelta(days=DEBUG_DATE_SKEW)

    events = event_page.event_instances.filter(
        end__gte=now
    ).order_by('start')[:count]

    return {
        'events': events,
        'centre': event_page.calendar.centre,
        'title': 'Kommende aktiviteter'
    }


@register.inclusion_tag('gcal/tags/full_event_overview.html')
def full_event_overview(event_page):
    overview = OrderedDict()
    now = django_now() - dt.timedelta(days=DEBUG_DATE_SKEW)

    events = event_page.event_instances.filter(end__gte=now).order_by('start')

    if events.count() <= 3:
        return {}

    for event in events:
        month = event.start.strftime('%B')

        try:
            overview[month].append(event)
        except KeyError:
            overview[month] = [event]

    return {'result': overview}

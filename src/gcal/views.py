import datetime as dt
from wagtail.admin import messages
from django.shortcuts import redirect, render

from gcal.utils import sync_events
from gcal.models import Event


def sync_google_calendar(request):
    sync_events(request.user)
    messages.success(request, 'Kalender er synkronisert!')

    return redirect('wagtailadmin_home')


def display(request, month):
    month_number = dt.datetime.strptime(month, '%B').month
    events = Event.objects.filter(start__month=month_number)
    centres = request.GET.getlist('centre')
    if centres:
        events = events.filter(centre__code__in=centres)
    return render(
        request,
        'gcal/display_month.html',
        {
            'month': month,
            'events': events
        }
    )

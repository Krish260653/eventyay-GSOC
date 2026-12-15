import json
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache

from eventyay.base.models import Event, Organizer


@pytest.fixture
def organizer():
    return Organizer.objects.create(name='MRMCD e.V.', slug='mrmcd')


@pytest.mark.django_db
def test_schedule_json_groups_events_by_four_am_day_boundary(organizer, client):
    timezone = ZoneInfo('Europe/Berlin')
    for hour, minute in ((2, 59), (3, 0), (3, 59), (4, 0)):
        local_start = datetime(2027, 6, 1, hour, minute, tzinfo=timezone)
        event = Event.objects.create(
            organizer=organizer,
            name=f'Boundary event {hour:02}:{minute:02}',
            slug=f'boundary-{hour}-{minute}',
            date_from=local_start.astimezone(UTC),
            live=True,
            is_public=True,
        )
        event.settings.timezone = 'Europe/Berlin'

    cache.clear()
    response = client.get('/mrmcd/events/export/schedule.json/')

    assert response.status_code == 200
    days = json.loads(response.content)['conference']['days']

    assert [day['date'] for day in days] == ['2027-05-31', '2027-06-01']
    assert [day['day_start'][:19] for day in days] == [
        '2027-05-31T04:00:00',
        '2027-06-01T04:00:00',
    ]

    first_day_entries = [entry for room in days[0]['rooms'].values() for entry in room]
    second_day_entries = [entry for room in days[1]['rooms'].values() for entry in room]
    assert sorted(entry['start'] for entry in first_day_entries) == ['02:59', '03:00', '03:59']
    assert [entry['start'] for entry in second_day_entries] == ['04:00']

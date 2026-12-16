"""UniCommand 2.0 Planner (docs/design/unicommand-2.0, phase 4): the planner tabs and the month view.

The month view is a Monday-to-Sunday calendar of one month (Africa/Lagos dates) with the assignments due and
the study-plan topics planned on each day. It only reads saved records."""
import calendar
import re
from datetime import date, timedelta

from .templatetags.course_tags import colour_of

# (tab, label, route) in the order shown. The timetable tab holds the Day and Week views.
TABS = (('timetable', 'Timetable', 'timetable'), ('month', 'Month', 'timetable-month'),
        ('assignments', 'Assignments', 'assignment-list'), ('plans', 'Study plans', 'study-plans'))
MONTH = re.compile(r'^(\d{4})-(\d{2})$')
FIRST_YEAR, LAST_YEAR = 2000, 2100
WEEKDAY_NAMES = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')


def tabs():
    return TABS


def month_of(value, today):
    """?month=YYYY-MM, or this month when it is missing. None when the value is not a month we show."""
    if not value:
        return date(today.year, today.month, 1)
    match = MONTH.match(value) if isinstance(value, str) else None
    if not match:
        return None
    year, month = int(match.group(1)), int(match.group(2))
    if not (FIRST_YEAR <= year <= LAST_YEAR and 1 <= month <= 12):
        return None
    return date(year, month, 1)


def shift(first, months):
    index = first.year * 12 + first.month - 1 + months
    year, month = divmod(index, 12)
    if not FIRST_YEAR <= year <= LAST_YEAR:
        return None
    return date(year, month + 1, 1)


def bounds(first):
    """The first Monday and last Sunday that the month's calendar shows."""
    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    return first - timedelta(days=first.weekday()), last + timedelta(days=6 - last.weekday())


def month_grid(first, today, assignments, topics):
    """Weeks of days; each day has its assignments (with a state) and topics, each with a course colour."""
    start, end = bounds(first)
    by_day = {}
    for item in assignments:
        state = 'done' if item.completed else 'late' if item.due_date < today else 'today' if item.due_date == today else 'due'
        by_day.setdefault(item.due_date, []).append({
            'kind': 'assignment', 'title': item.title, 'code': item.course.normalized_code, 'state': state,
            'high': item.priority == 'high', 'colour': colour_of(item.course), 'pk': item.pk})
    for topic in topics:
        by_day.setdefault(topic.planned_date, []).append({
            'kind': 'topic', 'title': topic.title, 'code': topic.plan.course.normalized_code,
            'state': 'done' if topic.done else 'topic', 'high': False, 'colour': colour_of(topic.plan.course),
            'plan': topic.plan_id, 'pk': topic.pk})
    weeks, day = [], start
    while day <= end:
        week = []
        for _ in range(7):
            week.append({'date': day, 'in_month': day.month == first.month, 'today': day == today,
                         'items': by_day.get(day, [])})
            day += timedelta(days=1)
        weeks.append(week)
    return weeks


def month_summary(assignments, topics, today):
    open_items = [a for a in assignments if not a.completed]
    return {'due': len(open_items), 'late': sum(1 for a in open_items if a.due_date < today),
            'high': sum(1 for a in open_items if a.priority == 'high'), 'topics': len(topics)}

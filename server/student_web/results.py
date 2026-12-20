"""UniCommand 2.0 Results hub (docs/design/unicommand-2.0, phase 2): one Results area with five tabs
(Statement of result, CGPA calculator, What-if simulator, Target planner, History).

Everything here is read-only and built from the saved grades the GPA pages already read. The Statement
never computes a hypothetical grade: its "What if" card only sends picks to the What-if simulator page,
which keeps predictions separate and never saves them.
"""
from decimal import Decimal

from .templatetags.course_tags import colour_of

# (url name, tab label). The order is the approved design's order.
TABS = (('overview', 'Statement of result'), ('results-calculator', 'CGPA calculator'),
        ('predictor', 'What-if simulator'), ('planner', 'Target planner'), ('results-history', 'History'))
# Most courses shown in the Statement's quick "What if" card; the full simulator lists them all.
WHAT_IF_LIMIT = 5


def tabs(current):
    return [{'name': name, 'label': label, 'active': name == current} for name, label in TABS]


def statement(workspace, breakdown, selected):
    """The Statement of result for one semester (a semester UUID string, or '' for the default).

    The default is the last semester, in the student's own Semesters order, that has a saved grade; if
    none has one yet, the last semester. Returns None when the student has no valid course at all, or
    when `selected` is not one of the student's semesters with courses (the caller answers 400)."""
    rows = breakdown['semesters']
    if not rows:
        return None if selected else {'empty': True}
    by_id = {row['semester']: row for row in rows}
    if selected and selected not in by_id:
        return None
    if not selected:
        graded = [row for row in rows if row['gpa'] is not None]
        selected = (graded or rows)[-1]['semester']
    names, colours = {}, {}
    for record in workspace['records']:
        names.setdefault(record['code'], record['name'])  # first record per code, like the calculations
    for course in workspace['courses']:
        colours.setdefault(course.normalized_code, colour_of(course))
    summary_rows = {row['semester']: row for row in workspace['summary']['semesters']}
    pills = [{'id': row['semester'], 'label': row['label'], 'active': row['semester'] == selected,
              'in_progress': summary_rows[row['semester']]['ungraded'] > 0} for row in rows]
    row = by_id[selected]
    courses = [{**course, 'name': names.get(course['code'], ''), 'colour': colours.get(course['code'], 1)}
               for course in row['courses']]
    return {'empty': False, 'pills': pills, 'semester': row, 'courses': courses,
            'graded_semesters': sum(1 for item in rows if item['gpa'] is not None),
            'in_progress': summary_rows[selected]['ungraded'] > 0}


def what_if_courses(workspace, selected):
    """Ungraded courses for the Statement's quick "What if" card: those of the shown semester, or if
    it has none, of the last semester (in the student's order) that still has an ungraded course."""
    open_courses = [course for course in workspace['courses'] if not course.actual_grade]
    if not open_courses:
        return None, []
    semester_ids = {str(course.semester_id) for course in open_courses}
    order = {str(item.pk): index for index, item in enumerate(workspace['semesters'])}
    semester = selected if selected in semester_ids else max(semester_ids, key=lambda pk: order.get(pk, -1))
    chosen = [course for course in open_courses if str(course.semester_id) == semester]
    return semester, chosen


def history_line(summary, top, first_class=None):
    """A small server-drawn line of semester GPAs (graded semesters only) for the Statement's GPA history
    card, plus the First Class line when the student has bands. None when fewer than one graded semester."""
    points = [row for row in summary['semesters'] if row['gpa'] is not None]
    if not points:
        return None
    width, height, pad = 330, 90, 8
    top = Decimal(top)
    # The scale starts one point below the lowest value shown (never below 0), so changes are visible.
    lowest = min([row['gpa'] for row in points] + ([Decimal(first_class)] if first_class is not None else []))
    bottom = max(Decimal(0), Decimal(int(lowest)) - 1)

    def y(value):
        return round(pad + float((top - Decimal(value)) / (top - bottom)) * (height - 2 * pad), 1)
    step = (width - 2 * pad) / max(len(points) - 1, 1)
    dots = [{'x': round(pad + step * index if len(points) > 1 else width / 2, 1), 'y': y(row['gpa']),
             'label': row['label'], 'gpa': row['gpa']} for index, row in enumerate(points)]
    path = 'M' + ' L'.join(f"{dot['x']} {dot['y']}" for dot in dots)
    # Up to four labels under the chart: all of them, or the first, two in between and the last.
    if len(dots) <= 4:
        labels = dots
    else:
        labels = [dots[0], dots[len(dots) // 3], dots[2 * len(dots) // 3], dots[-1]]
    return {'width': width, 'height': height, 'dots': dots, 'path': path, 'labels': labels,
            'line': None if first_class is None else {'y': y(first_class), 'value': first_class}}


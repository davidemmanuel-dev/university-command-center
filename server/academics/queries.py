"""Bounded, owner-scoped read services for server-rendered pages.

All data is evaluated inside the existing signed student transaction. Never return
querysets or use the migration connection. Mutations remain in academics.services.
"""
from dataclasses import dataclass
from datetime import timedelta
from django.core.paginator import Paginator, EmptyPage
from django.db.models import Case, Count, F, Q, Value, When
from .models import (ProWaitlist, ProfilePhoto, Assignment, ClassSession, Course, StudyPlan, StudyTopic, MaterialFile, Semester, StudentProfile, StudyAiRequest, StudyAiResult,
                     StudyMaterial, QuizMistake, DailyTask, MAX_MISTAKES_PER_STUDENT, MAX_DAILY_TASKS, DAILY_TASK_KEEP_DAYS)
from .ownership import database_alias, student_transaction
from .services import (AI_DAY_ZONE, MAX_AI_RESULTS_PER_STUDENT, ai_daily_limit, InvalidRecord, RecordNotFound, ai_day_range,
                       record_id)

PAGE_SIZE = 25
MAX_COURSES = 1000
MAX_SEMESTERS = 200
MAX_PREDICTION_COURSES = 200
MAX_EXPORT_ASSIGNMENTS = 20000
MAX_EXPORT_MATERIALS = 5000
MAX_EXPORT_AI_REQUESTS = 20000
MAX_EXPORT_DAILY_TASKS = MAX_DAILY_TASKS * (DAILY_TASK_KEEP_DAYS + 1)  # old days are removed when a task is added
DASHBOARD_RECENT_AI_RESULTS = 5
MODELS = {'semester': Semester, 'course': Course, 'assignment': Assignment}


class WorkspaceLimit(ValueError):
    pass


@dataclass(frozen=True)
class RecordPage:
    items: list
    total: int
    number: int
    pages: int

    @property
    def has_previous(self):
        return self.number > 1

    @property
    def has_next(self):
        return self.number < self.pages

    @property
    def previous(self):
        return self.number - 1

    @property
    def next(self):
        return self.number + 1


def _records(model, owner):
    return model.objects.using(database_alias()).filter(owner_id=owner)


def options(identity, kind):
    if kind not in ('semester', 'course'):
        raise InvalidRecord()
    with student_transaction(identity):
        records = _records(MODELS[kind], identity.student_id)
        limit = MAX_SEMESTERS if kind == 'semester' else MAX_COURSES
        if kind == 'course':
            records = records.order_by('normalized_code', 'id')
        rows = list(records[:limit + 1])
        if len(rows) > limit:
            raise WorkspaceLimit(f'This selector supports up to {limit} {kind}s. No records were changed.')
        return rows


def page(identity, kind, *, number=1, semester_id=None, status='all', sort='due', today=None, search=''):
    if kind not in MODELS or type(number) is not int or not 1 <= number <= 10000:
        raise InvalidRecord()
    if not isinstance(search, str) or len(search) > 80 or (search and kind == 'semester'):
        raise InvalidRecord()
    with student_transaction(identity):
        # The transaction validates the live session and signature before yielding.
        owner = identity.student_id
        records = _records(MODELS[kind], owner)
        if kind == 'course':
            records = records.select_related('semester').order_by(
                'semester__display_order', 'semester__created_at', 'semester_id', 'normalized_code', 'id')
            if semester_id:
                records = records.filter(semester_id=record_id(semester_id))
        elif kind == 'assignment':
            records = records.select_related('course')
            if status not in ('all', 'pending', 'completed', 'upcoming', 'overdue') or sort not in ('due', 'latest', 'priority'):
                raise InvalidRecord()
            if status != 'all':
                records = records.filter(completed=(status == 'completed'))
            if status in ('upcoming', 'overdue'):
                if today is None:
                    raise InvalidRecord()
                records = records.filter(**{'due_date__gte' if status == 'upcoming' else 'due_date__lt': today})
            if sort == 'priority':
                # High, then Normal, then Low; the earliest deadline first within each.
                rank = Case(When(priority='high', then=Value(0)), When(priority='low', then=Value(2)), default=Value(1))
                records = records.order_by(rank, 'due_date', 'id')
            else:
                records = records.order_by('-due_date' if sort == 'latest' else 'due_date', 'id')
        if search:
            if kind == 'course':
                records = records.filter(Q(normalized_code__icontains=search) | Q(name__icontains=search))
            else:
                records = records.filter(Q(title__icontains=search) | Q(course__normalized_code__icontains=search)
                                         | Q(course__name__icontains=search))
        paginator = Paginator(records, PAGE_SIZE)
        try:
            selected = paginator.page(number)
        except EmptyPage:
            raise RecordNotFound() from None
        return RecordPage(list(selected.object_list), paginator.count, selected.number, paginator.num_pages)


def academic_snapshot(identity):
    """One bounded course read with joined semester metadata; no float conversion."""
    with student_transaction(identity):
        # The transaction validates the live session and signature before yielding.
        return _academic_snapshot(identity.student_id)


def standing_snapshot(identity):
    """The academic snapshot plus the student's own profile (for class bands), in one verified read."""
    with student_transaction(identity):
        owner = identity.student_id
        semesters, records = _academic_snapshot(owner)
        return semesters, records, _records(StudentProfile, owner).first()


def _academic_snapshot(owner):
    records = list(_records(Course, owner).select_related('semester').order_by(
        'semester__display_order', 'semester__created_at', 'semester_id', 'created_at', 'id')[:MAX_COURSES + 1])
    semesters = list(_records(Semester, owner)[:MAX_SEMESTERS + 1])
    if len(records) > MAX_COURSES or len(semesters) > MAX_SEMESTERS:
        raise WorkspaceLimit('Analysis supports up to 1,000 courses and 200 semesters. No partial GPA is shown; your records are unchanged.')
    return semesters, records


def _assignment_metrics(owner, today):
    records = _records(Assignment, owner)
    counts = records.aggregate(total_count=Count('id'), completed_count=Count('id', filter=Q(completed=True)),
                               pending_count=Count('id', filter=Q(completed=False)),
                               overdue_count=Count('id', filter=Q(completed=False, due_date__lt=today)))
    totals = {key.removesuffix('_count'): value for key, value in counts.items()}
    upcoming = list(records.filter(completed=False, due_date__gte=today).select_related('course').order_by('due_date', 'id')[:5])
    return totals, upcoming


WEEK_DAYS = 7
WEEK_LIMIT = 50


def _due_this_week(owner, today):
    """Pending assignments due from today through the next six days (at most WEEK_LIMIT + 1, so
    the page can say when there are more)."""
    return list(_records(Assignment, owner).filter(
        completed=False, due_date__gte=today, due_date__lte=today + timedelta(days=WEEK_DAYS - 1))
        .select_related('course').order_by('due_date', 'id')[:WEEK_LIMIT + 1])


MAX_CLASSES = 300


def _classes(owner, weekday=None):
    records = _records(ClassSession, owner).select_related('course')
    if weekday is not None:
        records = records.filter(weekday=weekday)
    rows = list(records.order_by('weekday', 'start_time', 'end_time', 'id')[:MAX_CLASSES + 1])
    if len(rows) > MAX_CLASSES:
        raise WorkspaceLimit(f'The timetable supports up to {MAX_CLASSES} classes. No records were changed.')
    return rows


MAX_PLANS = 100
HOME_PLANS = 4  # study plans shown in Home's Study progress (soonest exam first)


MAX_COURSE_PAGE_ROWS = 200  # assignments, materials and study topics shown on one course page


def course_page(identity, identifier):
    """One course with its semester, assignments, study materials and study topics, for the course page
    (UniCommand 2.0), in one verified read. RecordNotFound for another student's or an unknown course."""
    with student_transaction(identity):
        owner = identity.student_id
        try:
            course = _records(Course, owner).select_related('semester').get(pk=record_id(identifier))
        except Course.DoesNotExist:
            raise RecordNotFound() from None
        assignments = list(_records(Assignment, owner).filter(course_id=course.pk)
                           .order_by('completed', 'due_date', 'id')[:MAX_COURSE_PAGE_ROWS])
        materials = list(_records(StudyMaterial, owner).filter(course_id=course.pk)
                         .order_by(F('week').asc(nulls_last=True), 'created_at', 'id')[:MAX_COURSE_PAGE_ROWS])
        topics = list(_records(StudyTopic, owner).filter(plan__course_id=course.pk).select_related('plan')
                      .order_by('plan__exam_date', 'plan_id', 'planned_date', 'position', 'id')[:MAX_COURSE_PAGE_ROWS])
        return course, assignments, materials, topics


def study_plans(identity):
    """The student's study plans with their course and topic counts, soonest exam first."""
    with student_transaction(identity):
        owner = identity.student_id
        return list(_records(StudyPlan, owner).select_related('course')
                    .annotate(topic_count=Count('topics'), done_count=Count('topics', filter=Q(topics__done=True)))
                    .order_by('exam_date', 'id')[:MAX_PLANS])


def study_plan(identity, identifier):
    """One plan with its course and topics (by date, then order), or RecordNotFound."""
    with student_transaction(identity):
        owner = identity.student_id
        try:
            plan = _records(StudyPlan, owner).select_related('course').get(pk=record_id(identifier))
        except StudyPlan.DoesNotExist:
            raise RecordNotFound() from None
        topics = list(_records(StudyTopic, owner).filter(plan_id=plan.pk).order_by('planned_date', 'position', 'id'))
        return plan, topics


def _study_today(owner, today):
    """Unfinished topics planned for today or earlier, with their course, for the dashboard."""
    return list(_records(StudyTopic, owner).filter(done=False, planned_date__lte=today, plan__exam_date__gt=today)
                .select_related('plan__course').order_by('planned_date', 'plan__exam_date', 'position', 'id')[:20])


def timetable(identity):
    """All of the student's weekly classes with their courses, Monday first, in time order."""
    with student_transaction(identity):
        return _classes(identity.student_id)


WEEK_TOPIC_LIMIT = 200


def timetable_week(identity, monday):
    """The weekly classes and the study-plan topics planned for this Monday-to-Sunday week, in one
    verified transaction (the timetable's day view)."""
    with student_transaction(identity):
        owner = identity.student_id
        topics = list(_records(StudyTopic, owner).filter(planned_date__gte=monday, planned_date__lte=monday + timedelta(days=6))
                      .select_related('plan__course').order_by('planned_date', 'plan__exam_date', 'position', 'id')[:WEEK_TOPIC_LIMIT])
        return _classes(owner), topics


MONTH_ITEM_LIMIT = 400


def planner_month(identity, first, last):
    """The planner's month view: assignments due and study-plan topics planned from first to last (inclusive),
    in one verified transaction. Each list is bounded; more than the limit is reported, never hidden silently."""
    with student_transaction(identity):
        owner = identity.student_id
        assignments = list(_records(Assignment, owner).filter(due_date__gte=first, due_date__lte=last)
                           .select_related('course').order_by('due_date', 'completed', 'title', 'id')[:MONTH_ITEM_LIMIT + 1])
        topics = list(_records(StudyTopic, owner).filter(planned_date__gte=first, planned_date__lte=last)
                      .select_related('plan__course').order_by('planned_date', 'position', 'id')[:MONTH_ITEM_LIMIT + 1])
        more = len(assignments) > MONTH_ITEM_LIMIT or len(topics) > MONTH_ITEM_LIMIT
        return assignments[:MONTH_ITEM_LIMIT], topics[:MONTH_ITEM_LIMIT], more


def assignment_metrics(identity, today):
    with student_transaction(identity):
        return _assignment_metrics(identity.student_id, today)


def dashboard_reads(identity, today):
    """Every dashboard read in ONE verified transaction: records, assignments and greeting name."""
    with student_transaction(identity):
        owner = identity.student_id
        semesters, records = _academic_snapshot(owner)
        totals, upcoming = _assignment_metrics(owner, today)
        # The class bands come in the same profile read (the dashboard's class ladder): no extra query.
        from .services import CLASS_BAND_FIELDS
        row = _records(StudentProfile, owner).values_list('display_name', 'grading_scale', *CLASS_BAND_FIELDS).first()
        name, scale, bands = (row[0], row[1], row[2:]) if row else ('', 'five', ())
        panel = _ai_panel(owner)
        started, studied, tasks, plans = _started(owner, with_activity=True, tasks_on=today, plans_after=today)
        # Study streak: days with study activity, from the AI count query and the checklist query
        # (no extra reads, nothing new stored).
        days = studied | panel.pop('active_days')
        # Home (UniCommand 2.0): the whole weekly timetable (today's classes are picked from it, so the
        # next seven days can show each day's classes); the study plans come in the checklist UNION.
        return (semesters, records, totals, upcoming, name or '', panel, _due_this_week(owner, today),
                _classes(owner), _study_today(owner, today), tasks, plans,
                scale, bands, days, started)


STUDY_HUB_TOPICS = 12
STUDY_HUB_MATERIALS = 4


def study_hub(identity, today):
    """The Study centre (UniCommand 2.0) in ONE verified transaction: today's AI use and recent results,
    saved results per tool, the mistake bank size, study files, the study streak days, the study plans
    that are still ahead and the next seven days of unticked topics. Reads only."""
    with student_transaction(identity):
        owner = identity.student_id
        panel = _ai_panel(owner)
        _, studied = _started(owner, with_activity=True)
        per_tool = dict(_records(StudyAiResult, owner).order_by().values_list('tool').annotate(n=Count('id')))
        mistakes = _records(QuizMistake, owner).count()
        materials = list(_records(StudyMaterial, owner).select_related('course')
                         .order_by('-created_at', 'id')[:STUDY_HUB_MATERIALS + 1])
        plans = list(_records(StudyPlan, owner).filter(exam_date__gte=today).select_related('course')
                     .annotate(topic_count=Count('topics'), done_count=Count('topics', filter=Q(topics__done=True)))
                     .order_by('exam_date', 'id')[:MAX_PLANS])
        topics = list(_records(StudyTopic, owner).filter(done=False, planned_date__gte=today,
                                                         planned_date__lte=today + timedelta(days=6))
                      .select_related('plan__course').order_by('planned_date', 'position', 'id')[:STUDY_HUB_TOPICS + 1])
        behind = _records(StudyTopic, owner).filter(done=False, planned_date__lt=today, plan__exam_date__gte=today).count()
        return {'panel': panel, 'days': studied | panel.pop('active_days'), 'per_tool': per_tool, 'mistakes': mistakes,
                'materials': materials[:STUDY_HUB_MATERIALS], 'more_materials': len(materials) > STUDY_HUB_MATERIALS,
                'plans': plans, 'topics': topics[:STUDY_HUB_TOPICS], 'more_topics': len(topics) > STUDY_HUB_TOPICS,
                'behind': behind}


STREAK_WINDOW_DAYS = 60


def _streak_since():
    start, _ = ai_day_range()
    return start - timedelta(days=STREAK_WINDOW_DAYS - 1)


def _started(owner, with_activity=False, tasks_on=None, plans_after=None):
    """For the dashboard's "Get started" checklist: whether the student has any study file and any
    timetable class. ONE query (a UNION of small reads, same transaction; nothing else is read),
    so the dashboard keeps its query budget. With with_activity, the same query also returns the
    Lagos calendar days of the last 60 on which the student saved a mistake, ticked a study topic,
    completed an assignment, uploaded a file or ticked one of their own daily tasks (for the study
    streak), as (started, days). With tasks_on (a date), it also returns the student's own tasks for
    that day, oldest first, as (started, days, tasks): each a dict of id, title and done. With
    plans_after (a date, needs tasks_on), it also returns up to HOME_PLANS study plans whose exam is
    after that date, soonest first, as (started, days, tasks, plans): each a dict of id, code, exam
    date and topic counts (Home's Study progress), still in the same one query."""
    from django.db.models import CharField, DateField, TextField, Value
    from django.db.models.functions import Cast, JSONObject, TruncDate
    kind = lambda text: Value(text, output_field=CharField())
    none = Cast(Value(None), output_field=DateField())  # NULL::date, so the UNION's column types match
    extra = (Cast(Value(None), output_field=TextField()),) if tasks_on is not None else ()  # the task column, if read
    material = _records(StudyMaterial, owner).order_by().values_list(kind('materials'), none, *extra)[:1]
    session = _records(ClassSession, owner).order_by().values_list(kind('classes'), none, *extra)[:1]
    parts = [session]
    if with_activity:
        since = _streak_since()
        for model, field, match in ((QuizMistake, 'created_at', {}), (StudyTopic, 'updated_at', {'done': True}),
                                    (Assignment, 'updated_at', {'completed': True}), (StudyMaterial, 'created_at', {}),
                                    (DailyTask, 'updated_at', {'done': True})):
            parts.append(_records(model, owner).filter(**{f'{field}__gte': since}, **match).order_by()
                         .annotate(activity_day=TruncDate(field, tzinfo=AI_DAY_ZONE))
                         .values_list(kind('day'), 'activity_day', *extra).distinct()[:STREAK_WINDOW_DAYS])
    if tasks_on is not None:
        task = Cast(JSONObject(id=Cast('id', TextField()), title='title', done='done', at='created_at'), TextField())
        parts.append(_records(DailyTask, owner).filter(day=tasks_on).order_by()
                     .values_list(kind('task'), none, task)[:MAX_DAILY_TASKS])
    if plans_after is not None:
        plan = Cast(JSONObject(id=Cast('id', TextField()), code='course__normalized_code', total=Count('topics'),
                               done=Count('topics', filter=Q(topics__done=True))), TextField())
        parts.append(_records(StudyPlan, owner).filter(exam_date__gt=plans_after).order_by('exam_date', 'id')
                     .values_list(kind('plan'), 'exam_date', plan)[:HOME_PLANS])
    rows = list(material.union(*parts, all=True))
    found = {row[0] for row in rows}
    started = {'materials': 'materials' in found, 'classes': 'classes' in found}
    if not with_activity:
        return started
    days = {row[1] for row in rows if row[0] == 'day' and row[1] is not None}
    if tasks_on is None:
        return started, days
    import json
    tasks = sorted((json.loads(row[2]) for row in rows if row[0] == 'task'), key=lambda item: (item['at'], item['id']))
    tasks = [{'id': item['id'], 'title': item['title'], 'done': item['done']} for item in tasks]
    if plans_after is None:
        return started, days, tasks
    plans = sorted(({**json.loads(row[2]), 'exam_date': row[1]} for row in rows if row[0] == 'plan'),
                   key=lambda item: (item['exam_date'], item['id']))
    return started, days, tasks, plans


def _ai_panel(owner):
    """Today's AI usage and the most recent saved results (two queries, same transaction)."""
    from django.db.models.functions import TruncDate
    start, end = ai_day_range()
    # One grouped count gives today's usage and, for the study streak, the days AI tools were used.
    per_day = {row['day']: row['n'] for row in _records(StudyAiRequest, owner)
               .filter(created_at__gte=_streak_since(), created_at__lt=end).order_by()
               .annotate(day=TruncDate('created_at', tzinfo=AI_DAY_ZONE)).values('day').annotate(n=Count('id'))}
    used = per_day.get(start.date(), 0)
    recent = list(_records(StudyAiResult, owner).order_by('-created_at', 'id')
                  .values('id', 'tool', 'created_at', 'material__title')[:DASHBOARD_RECENT_AI_RESULTS])
    return {'used_today': used, 'daily_limit': ai_daily_limit(), 'recent': recent, 'active_days': set(per_day)}


def code_in_use(identity, code, exclude=None):
    with student_transaction(identity):
        records = _records(Course, identity.student_id).filter(normalized_code=code.strip(' ').upper())
        if exclude is not None:
            records = records.exclude(pk=record_id(exclude))
        return records.exists()


def export_records(identity):
    """Every academic record of one student in ONE verified transaction, or none at all if too large."""
    with student_transaction(identity):
        owner = identity.student_id
        semesters = list(_records(Semester, owner).order_by("display_order", "created_at", "id")[:MAX_SEMESTERS + 1])
        courses = list(_records(Course, owner).order_by("created_at", "id")[:MAX_COURSES + 1])
        assignments = list(_records(Assignment, owner).order_by("due_date", "id")[:MAX_EXPORT_ASSIGNMENTS + 1])
        materials = list(_records(StudyMaterial, owner).order_by("created_at", "id")[:MAX_EXPORT_MATERIALS + 1])
        stored = set(_records(MaterialFile, owner).values_list("material_id", flat=True))
        profile = _records(StudentProfile, owner).first()
        ai_requests = list(_records(StudyAiRequest, owner).order_by("created_at", "id")[:MAX_EXPORT_AI_REQUESTS + 1])
        ai_results = list(_records(StudyAiResult, owner).order_by("created_at", "id")[:MAX_AI_RESULTS_PER_STUDENT + 1])
        classes = list(_records(ClassSession, owner).order_by("weekday", "start_time", "id")[:MAX_CLASSES + 1])
        plans = list(_records(StudyPlan, owner).order_by("exam_date", "id")[:MAX_PLANS + 1])
        topics = list(_records(StudyTopic, owner).order_by("plan_id", "planned_date", "position", "id")[:MAX_PLANS * 60 + 1])
        mistakes = list(_records(QuizMistake, owner).order_by("created_at", "id")[:MAX_MISTAKES_PER_STUDENT + 1])
        daily_tasks = list(_records(DailyTask, owner).order_by("day", "created_at", "id")[:MAX_EXPORT_DAILY_TASKS + 1])
        # Profile photo: its type, size and date only; the picture itself is never exported (like study files).
        photo = _records(ProfilePhoto, owner).values("content_type", "size", "updated_at").first()
        pro_waitlist = _records(ProWaitlist, owner).values_list("created_at", flat=True).first()
    if (len(daily_tasks) > MAX_EXPORT_DAILY_TASKS or len(mistakes) > MAX_MISTAKES_PER_STUDENT or len(classes) > MAX_CLASSES or len(plans) > MAX_PLANS or len(topics) > MAX_PLANS * 60 or len(semesters) > MAX_SEMESTERS or len(courses) > MAX_COURSES
            or len(assignments) > MAX_EXPORT_ASSIGNMENTS or len(materials) > MAX_EXPORT_MATERIALS
            or len(ai_requests) > MAX_EXPORT_AI_REQUESTS or len(ai_results) > MAX_AI_RESULTS_PER_STUDENT):
        raise WorkspaceLimit("Your workspace is too large to export in one file. No file was created.")
    return {"semesters": semesters, "courses": courses, "assignments": assignments,
            "materials": materials, "stored": stored, "profile": profile,
            "ai_requests": ai_requests, "ai_results": ai_results, "classes": classes, "plans": plans, "topics": topics,
            "mistakes": mistakes, "daily_tasks": daily_tasks, "photo": photo, "pro_waitlist": pro_waitlist}

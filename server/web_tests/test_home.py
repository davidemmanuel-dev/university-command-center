"""UniCommand 2.0 Home (owner-approved design, December 2026): next step, standing against the next class
band, today, upcoming work, the next seven days, study progress and the study centre. Built from records
the dashboard already reads; nothing is stored or predicted. Synthetic data only."""
from datetime import date, time, timedelta
from pathlib import Path
from unittest.mock import patch
from django.urls import reverse
from academics import services
from .base import WebsiteCase

TODAY = date(2026, 11, 10)  # a Tuesday; the seeded task is due the next day
STATIC = Path(__file__).resolve().parents[1] / 'student_web/static/student_web'


class HomeTests(WebsiteCase):
    def home(self, client=None):
        with patch('student_web.views.timezone.localdate', return_value=TODAY):
            return (client or self.client_a).get(reverse('student_web:dashboard')).content.decode()

    def section(self, html):
        return html[html.index('<section class="home"'):html.index('</section>', html.index('class="home-more"'))]

    def test_new_student_is_asked_for_a_semester_first(self):
        self.login()
        home = self.section(self.home())
        self.assertIn('Create your first semester', home)
        self.assertIn(f'href="{reverse("student_web:semester-create")}"', home)
        self.assertIn('Your CGPA appears here once a course has a grade.', home)

    def test_home_comes_first_and_keeps_the_existing_dashboard_below(self):
        self.seed()
        html = self.home()
        self.assertLess(html.index('<section class="home"'), html.index('class="command-centre"'))
        self.assertIn('id="actual-cgpa-value">', html)
        self.assertIn('student_web/home.css', html)

    def test_overdue_work_is_the_next_step(self):
        self.seed()
        with patch('student_web.views.timezone.localdate', return_value=TODAY + timedelta(days=3)):
            html = self.client_a.get(reverse('student_web:dashboard')).content.decode()
        home = self.section(html)
        self.assertIn('Clear 1 overdue assignment', home)
        self.assertIn(reverse('student_web:assignment-list') + '?status=overdue', home)
        self.assertIn('home-next is-late', home)

    def test_work_due_today_can_be_marked_done_without_javascript(self):
        self.seed()
        with patch('student_web.views.timezone.localdate', return_value=date(2026, 11, 11)):
            home = self.section(self.client_a.get(reverse('student_web:dashboard')).content.decode())
        self.assertIn('Finish Synthetic A task for ONE', home)
        action = reverse('student_web:assignment-status', args=[self.task_a.pk])
        self.assertIn(f'<form method="post" action="{action}">', home)
        self.assertIn('name="back" value="home"', home)
        response = self.client_a.post(action, {'version': 1, 'completed': 'true', 'back': 'home'})
        self.assertRedirects(response, reverse('student_web:dashboard'), fetch_redirect_response=False)
        refused = self.client_a.post(action, {'version': 2, 'completed': 'true', 'back': 'https://example.invalid/'})
        self.assertEqual(refused.status_code, 400)  # only the fixed value "home" is accepted
        self.assertTrue(services.assignments.retrieve(self.identity_a, self.task_a.pk).completed)
        # Without return=home the assignment list keeps working exactly as before.
        response = self.client_a.post(action, {'version': 2, 'completed': 'false'})
        self.assertRedirects(response, reverse('student_web:assignment-list'), fetch_redirect_response=False)

    def test_tomorrows_work_shows_in_upcoming_and_the_seven_days(self):
        self.seed()
        home = self.section(self.home())
        self.assertIn('Get ahead on Synthetic A task for ONE', home)
        self.assertIn('<span class="home-pill is-soon">Tomorrow</span>', home)
        days = home[home.index('<ol class="home-days">'):]
        days = days[:days.index('</ol>')]
        self.assertEqual(days.count('<li'), 7)
        self.assertIn('<span class="home-chiplet is-due">ONE due</span>', days)
        self.assertNotIn('Synthetic A task', days)  # titles stay in the five-item upcoming list

    def test_standing_shows_the_gap_to_the_next_band_from_actual_grades(self):
        self.seed()  # one B: CGPA 4.00 on the 5-point scale
        home = self.section(self.home())
        self.assertIn('<strong id="actual-cgpa-value">4.00</strong><span> / 5.00</span>', home)
        self.assertIn('<p class="home-chip">Second Class Upper</p>', home)
        self.assertIn('<strong>0.50</strong> below First Class (4.50).', home)
        self.assertIn('stroke-dasharray="80.0 100"', home)
        services.courses.update(self.identity_a, self.course_a.pk, version=1, actual_grade='A')
        home = self.section(self.home())
        self.assertIn('Keep your CGPA at <strong>4.50</strong> or above to stay in First Class.', home)

    def test_ungraded_courses_never_show_a_cgpa(self):
        self.seed()
        services.courses.update(self.identity_a, self.course_a.pk, version=1, actual_grade=None)
        home = self.section(self.home())
        self.assertIn('Your CGPA appears here once a course has a grade.', home)
        self.assertNotIn('home-gauge', home)

    def test_todays_classes_and_study_progress(self):
        self.seed()
        services.class_sessions.create(self.identity_a, course_id=self.course_a.pk, weekday=TODAY.weekday(),
                                       start_time=time(8), end_time=time(10), kind='lecture', venue='Synthetic LT1')
        services.class_sessions.create(self.identity_b, course_id=self.course_b.pk, weekday=TODAY.weekday(),
                                       start_time=time(9), end_time=time(11), kind='lecture', venue='Synthetic B room')
        home = self.section(self.home())
        self.assertIn('<strong>ONE · Lecture</strong>', home)
        self.assertIn('08:00–10:00 · Synthetic LT1', home)
        self.assertIn('<span>1 class</span>', home)
        self.assertIn('aria-label="Days studied, last 7: 0 of 7"', home)
        self.assertNotIn('Synthetic B room', home)

    def test_another_students_records_never_appear(self):
        self.seed()
        home = self.section(self.home(self.client_b))
        self.assertNotIn('Synthetic A', home)
        self.assertIn('Synthetic B task', home)

    def test_study_centre_links_and_usage(self):
        self.seed()
        home = self.section(self.home())
        self.assertRegex(home, r'<span>0 of \d+ AI requests used today</span>')
        self.assertIn(f'href="{reverse("student_web:mistakes")}"', home)

    def test_stylesheet_is_local_small_and_uses_shared_tokens(self):
        css = (STATIC / 'home.css').read_text()
        self.assertLessEqual(len(css.encode()), 9_500)  # + the page heading and week classes
        self.assertNotIn('url(', css)
        self.assertNotIn('@import', css)
        self.assertIn('.home{--home-next-bg', (STATIC / 'theme-dark.css').read_text().replace(' ', ''))
        self.assertNotIn('localStorage', (STATIC / 'home.css').read_text())


class HomeMockupTests(WebsiteCase):
    """The mockup's page heading, per-plan study progress, classes in the next seven days, the class
    wording in "Then" and no repeated blocks below. Same one dashboard transaction, synthetic data."""
    EXAM = date(2027, 1, 20)

    def home(self, client=None, now=None):
        from django.utils import timezone
        lagos = timezone.get_current_timezone()
        moment = now or timezone.datetime(2026, 11, 10, 7, 0, tzinfo=lagos)
        with patch('student_web.views.timezone.localdate', return_value=TODAY), \
                patch('student_web.views.timezone.localtime', return_value=moment):
            return (client or self.client_a).get(reverse('student_web:dashboard')).content.decode()

    def plan(self, client=None, course=None, topics='Sorting\nGraphs\nTrees'):
        response = (client or self.client_a).post(reverse('student_web:study-plan-create'), {
            'course_id': str((course or self.course_a).pk), 'exam_date': self.EXAM.isoformat(),
            'review_days': '1', 'topics': topics})
        self.assertEqual(response.status_code, 302)

    def test_heading_greets_with_the_date_and_offers_the_two_add_buttons(self):
        self.seed()
        self.plan()
        html = self.home()
        heading = html[html.index('home-heading"'):html.index('</header>', html.index('home-heading'))]
        self.assertIn('<time datetime="2026-11-10">Tuesday 10 November</time>', heading)
        self.assertIn(f'ONE exam in {(self.EXAM - TODAY).days} days', heading)
        self.assertIn('href="/courses/new/"', heading)
        self.assertIn('href="/assignments/new/"', heading)
        for gone in ('dashboard-welcome', 'Academic Studio', 'dashboard-attention', 'id="upcoming-title"',
                     'id="today-title"', 'id="study-title"', 'id="week-title"', 'id="cc-due-title"'):
            self.assertNotIn(gone, html)
        self.assertEqual(html.count('id="ucc-due-soon"'), 1)  # deadline pop-ups still get their counts

    def test_study_progress_counts_topics_per_plan(self):
        self.seed()
        self.plan()
        topic = sorted(services.study_topics.list(self.identity_a), key=lambda t: t.position)[0]
        self.client_a.post(reverse('student_web:study-topic-done', args=[topic.pk]), {'version': '1', 'done': 'true'})
        self.plan(client=self.client_b, course=self.course_b, topics='Synthetic B topic')
        html = self.home()
        progress = html[html.index('id="home-progress-h"'):]
        progress = progress[:progress.index('</article>')]
        self.assertIn('aria-label="Exam revision: 1 of 3"', progress)
        self.assertIn('aria-label="ONE: 1 of 3"', progress)
        self.assertNotIn('Days studied', progress)
        self.assertNotIn('Synthetic B', progress)
        other = self.home(self.client_b)  # B's own plan only: one topic, none done
        self.assertIn('aria-label="Exam revision: 0 of 1"', other)
        self.assertNotIn('Sorting', other)

    def test_next_seven_days_show_each_days_classes(self):
        self.seed()
        for weekday, hour in ((TODAY.weekday(), 8), ((TODAY.weekday() + 2) % 7, 14)):
            services.class_sessions.create(self.identity_a, course_id=self.course_a.pk, weekday=weekday,
                                           start_time=time(hour), end_time=time(hour + 1), kind='lecture', venue='Synthetic LT')
        services.class_sessions.create(self.identity_b, course_id=self.course_b.pk, weekday=TODAY.weekday(),
                                       start_time=time(9), end_time=time(10), kind='lecture', venue='Synthetic B room')
        html = self.home()
        week = html[html.index('id="home-week-h"'):]
        days = week[:week.index('</ol>')].split('<li')[1:]
        self.assertIn('<strong>ONE</strong> 08:00', days[0])
        self.assertIn('<strong>ONE</strong> 14:00', days[2])
        self.assertIn('Free', days[3])
        self.assertNotIn('09:00', days[0])  # another student's class

    def test_then_names_the_class_and_its_time(self):
        self.seed()
        services.class_sessions.create(self.identity_a, course_id=self.course_a.pk, weekday=TODAY.weekday(),
                                       start_time=time(15), end_time=time(16), kind='lecture', venue='Synthetic LT')
        html = self.home()
        self.assertIn('ONE lecture at 15:00', html)
        self.assertNotIn('Next: ONE', html)

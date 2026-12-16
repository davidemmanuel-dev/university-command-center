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
        self.assertIn('<strong>4.00</strong><span>CGPA / 5.00</span>', home)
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
        self.assertLessEqual(len(css.encode()), 8_000)
        self.assertNotIn('url(', css)
        self.assertNotIn('@import', css)
        self.assertIn('.home{--home-next-bg', (STATIC / 'theme-dark.css').read_text().replace(' ', ''))
        self.assertNotIn('localStorage', (STATIC / 'home.css').read_text())

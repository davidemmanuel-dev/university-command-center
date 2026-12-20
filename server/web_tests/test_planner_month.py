"""UniCommand 2.0 Planner (docs/design/unicommand-2.0, phase 4): planner tabs, the month view and assignment
priority. The month view only reads saved records; priority is the one new saved field."""
import json
from datetime import date
from unittest import mock
from django.urls import reverse
from academics import services
from student_web import planner
from .base import WebsiteCase

TODAY = date(2026, 11, 16)


class PlannerMonthTests(WebsiteCase):
    def setUp(self):
        super().setUp()
        self.seed()  # course_a with task_a due 2026-11-11 (not done)
        self.url = reverse('student_web:timetable-month')
        patcher = mock.patch('django.utils.timezone.localdate', return_value=TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_month_shows_deadlines_and_topics_on_their_days(self):
        services.assignments.create(self.identity_a, course_id=self.course_a.pk, title='Synthetic high task',
                                    due_date=date(2026, 11, 20), priority='high')
        services.assignments.create(self.identity_a, course_id=self.course_a.pk, title='Synthetic done task',
                                    due_date=date(2026, 11, 2), completed=True)
        services.study_plans.create_with_topics(self.identity_a, course_id=self.course_a.pk, exam_date=date(2026, 12, 20),
                                                review_days=1, topics=[('Synthetic topic', date(2026, 11, 25))])
        page = self.client_a.get(self.url)
        html = page.content.decode()
        self.assertContains(page, '<h2 id="month-title">November 2026</h2>', html=False)
        self.assertContains(page, '<a href="/timetable/month/" aria-current="true">Month</a>', html=False)
        # The 11th is late (before "today"), the 20th is high priority, the 2nd is done, the 25th is a topic.
        self.assertRegex(html, r'datetime="2026-11-11".*?is-late.*?Synthetic A task.*?Late')
        self.assertRegex(html, r'datetime="2026-11-20".*?Synthetic high task.*?month-flag is-high')
        self.assertRegex(html, r'datetime="2026-11-02".*?is-done.*?Synthetic done task')
        self.assertRegex(html, r'datetime="2026-11-25".*?is-topic.*?Synthetic topic')
        self.assertContains(page, '<strong>2</strong> assignments to do', html=False)
        self.assertContains(page, '<strong>1</strong> late', html=False)
        self.assertContains(page, '<strong>1</strong> high priority', html=False)
        # Monday 26 October to Sunday 6 December: six weeks of seven days.
        self.assertEqual(html.count('class="month-day'), 42)
        self.assertContains(page, 'href="?month=2026-10"')
        self.assertContains(page, 'href="?month=2026-12"')
        self.assertNotContains(page, 'This month</a>')

    def test_other_months_and_bad_values(self):
        page = self.client_a.get(self.url, {'month': '2027-02'})
        self.assertContains(page, 'February 2027')
        self.assertContains(page, 'This month</a>')
        self.assertNotContains(page, 'Synthetic A task')
        for bad in ('2027-13', '27-02', '1999-12', 'x', '2101-01'):
            self.assertEqual(self.client_a.get(self.url, {'month': bad}).status_code, 400, bad)
        self.assertEqual(self.client_a.get(self.url, {'month': '2026-11', 'extra': '1'}).status_code, 400)

    def test_owner_only(self):
        self.assertNotContains(self.client_b.get(self.url), 'Synthetic A task')
        self.assertRedirects(self.client.get(self.url), reverse('accounts:login'), fetch_redirect_response=False)

    def test_grid_helpers(self):
        self.assertEqual(planner.month_of('', TODAY), date(2026, 11, 1))
        self.assertEqual(planner.shift(date(2026, 12, 1), 1), date(2027, 1, 1))
        self.assertEqual(planner.shift(date(2026, 1, 1), -1), date(2025, 12, 1))
        self.assertIsNone(planner.shift(date(2100, 12, 1), 1))
        self.assertEqual(planner.bounds(date(2027, 2, 1)), (date(2027, 2, 1), date(2027, 2, 28)))


class PriorityTests(WebsiteCase):
    def setUp(self):
        super().setUp()
        self.seed()

    def test_new_and_existing_assignments_are_normal_and_priority_can_be_set(self):
        self.assertEqual(services.assignments.retrieve(self.identity_a, self.task_a.pk).priority, 'normal')
        response = self.client_a.post(reverse('student_web:assignment-create'), {
            'title': 'Synthetic urgent', 'course_id': str(self.course_a.pk), 'due_date': '2026-12-01', 'priority': 'high'})
        self.assertEqual(response.status_code, 302)
        response = self.client_a.post(reverse('student_web:assignment-create'), {
            'title': 'Synthetic plain', 'course_id': str(self.course_a.pk), 'due_date': '2026-12-02'})
        self.assertEqual(response.status_code, 302)
        saved = {a.title: a.priority for a in services.assignments.list(self.identity_a)}
        self.assertEqual((saved['Synthetic urgent'], saved['Synthetic plain']), ('high', 'normal'))
        bad = self.client_a.post(reverse('student_web:assignment-create'), {
            'title': 'Synthetic bad', 'course_id': str(self.course_a.pk), 'due_date': '2026-12-02', 'priority': 'urgent'})
        self.assertEqual(bad.status_code, 400)

    def test_list_sorts_high_first_and_marks_it(self):
        services.assignments.create(self.identity_a, course_id=self.course_a.pk, title='Synthetic later high',
                                    due_date=date(2027, 1, 30), priority='high')
        services.assignments.create(self.identity_a, course_id=self.course_a.pk, title='Synthetic low',
                                    due_date=date(2026, 10, 1), priority='low')
        html = self.client_a.get(reverse('student_web:assignment-list'), {'sort': 'priority'}).content.decode()
        self.assertLess(html.index('Synthetic later high'), html.index('Synthetic A task'))
        self.assertLess(html.index('Synthetic A task'), html.index('Synthetic low'))
        self.assertIn('Synthetic later high <span class="badge priority-high">High priority</span>', html)
        self.assertIn('Synthetic low <span class="badge neutral">Low priority</span>', html)
        self.assertIn('<a href="/assignments/" aria-current="true">Assignments</a>', html)

    def test_export_includes_priority(self):
        body = json.loads(self.client_a.get(reverse('student_web:data-export')).content)
        self.assertEqual({a['priority'] for a in body['assignments']}, {'normal'})

"""UniCommand 2.0 Study centre (docs/design/unicommand-2.0, phase 5): one page for study tools, this week's
revision, exams ahead and progress. It only reads; the Study section's pages share its tabs."""
from datetime import date, timedelta
from unittest import mock
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from academics import services
from .base import WebsiteCase

TODAY = date(2026, 11, 16)


class StudyCentreTests(WebsiteCase):
    def setUp(self):
        super().setUp()
        self.seed()
        self.url = reverse('student_web:study')
        patcher = mock.patch('django.utils.timezone.localdate', return_value=TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_empty_centre_points_to_the_first_steps(self):
        page = self.client_a.get(self.url)
        self.assertContains(page, '<h1>Study</h1>', html=False)
        self.assertContains(page, '<a href="/study/" aria-current="true">Overview</a>', html=False)
        self.assertContains(page, 'Add your first material')
        self.assertContains(page, 'No study plan yet.')
        self.assertContains(page, '0 questions')
        self.assertContains(page, 'Your saved quizzes, flashcards and summaries will show here.')
        self.assertNotContains(page, 'Practise my mistakes')

    def test_week_plans_and_files_show_with_progress(self):
        plan = services.study_plans.create_with_topics(
            self.identity_a, course_id=self.course_a.pk, exam_date=TODAY + timedelta(days=20), review_days=1,
            topics=[('Synthetic missed topic', TODAY - timedelta(days=2)), ('Synthetic today topic', TODAY),
                    ('Synthetic later topic', TODAY + timedelta(days=10))])
        self.client_a.post(reverse('student_web:material-upload'), {
            'title': 'Synthetic notes file', 'course_id': str(self.course_a.pk),
            'file': SimpleUploadedFile('notes.txt', b'Synthetic notes for the study centre.\n')})
        html = self.client_a.get(self.url).content.decode()
        week = html[html.index('id="sc-week"'):html.index('id="sc-exams"')]
        self.assertIn('Synthetic today topic', week)
        self.assertNotIn('Synthetic later topic', week)  # more than seven days ahead
        self.assertNotIn('Synthetic missed topic', week)
        self.assertIn('1 topic from earlier days is not ticked yet.', week)
        self.assertIn('<time datetime="2026-11-16">Today</time>', week)
        exams = html[html.index('id="sc-exams"'):html.index('id="sc-tools"')]
        self.assertIn('0 of 3 topics done', exams)
        self.assertIn(reverse('student_web:study-plan', args=[plan.pk]), exams)
        self.assertIn('Synthetic notes file', html[html.index('id="sc-tools"'):])
        self.assertIn('<strong class="sc-behind">1 behind</strong>', html)

    def test_owner_only_and_section_tabs(self):
        services.study_plans.create_with_topics(self.identity_a, course_id=self.course_a.pk,
                                                exam_date=TODAY + timedelta(days=5), review_days=1,
                                                topics=[('Synthetic private topic', TODAY)])
        self.assertNotContains(self.client_b.get(self.url), 'Synthetic private topic')
        self.assertRedirects(self.client.get(self.url), reverse('accounts:login'), fetch_redirect_response=False)
        for name, label in (('material-list', 'Materials'), ('mistakes', 'Mistake bank'), ('material-search', 'Search notes')):
            with self.subTest(page=name):
                self.assertContains(self.client_a.get(reverse('student_web:' + name)),
                                    f'<a href="{reverse("student_web:" + name)}" aria-current="true">{label}</a>', html=False)

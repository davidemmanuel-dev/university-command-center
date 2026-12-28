"""UniCommand 2.0 Results hub (docs/design/unicommand-2.0, phase 2): five tabs, the Statement of result with
its semester pills, GPA history and "What if" card, and the new CGPA on the What-if simulator. Read-only."""
from decimal import Decimal
from django.urls import reverse
from academics import services
from .base import WebsiteCase

TABS = ('Statement of result', 'CGPA calculator', 'What-if simulator', 'Target planner', 'History')


class ResultsHubTests(WebsiteCase):
    def setUp(self):
        super().setUp()
        self.seed()  # course_a: ONE, 3 units, B, in "Synthetic A semester"
        services.courses.create(self.identity_a, semester_id=self.sem_a.pk, original_code='TWO', name='Second course',
                                credit_units=Decimal('2'), actual_grade='A')
        self.later = services.semesters.create(self.identity_a, label='Synthetic later semester')
        self.open = services.courses.create(self.identity_a, semester_id=self.later.pk, original_code='OPEN',
                                            name='Open course', credit_units=Decimal('3'), actual_grade=None)

    def test_every_results_page_has_the_five_tabs_with_one_current(self):
        for name in ('overview', 'results-calculator', 'predictor', 'planner', 'results-history'):
            page = self.client_a.get(reverse('student_web:' + name))
            self.assertEqual(page.status_code, 200, name)
            html = page.content.decode()
            self.assertIn('<nav class="results-tabs" aria-label="Results sections">', html)
            for label in TABS:
                self.assertIn(label, html)
            self.assertEqual(html.count('aria-current="page">' + dict(zip(
                ('overview', 'results-calculator', 'predictor', 'planner', 'results-history'), TABS))[name]), 1, name)

    def test_statement_defaults_to_the_last_graded_semester_and_lists_its_courses(self):
        page = self.client_a.get(reverse('student_web:overview'))
        html = page.content.decode()
        self.assertIn('Statement of result', html)
        # Both semesters as pills; the later one is still in progress, the graded one is shown.
        self.assertIn(f'href="?semester={self.sem_a.pk}" aria-current="page">Synthetic A semester</a>', html)
        self.assertIn('Synthetic later semester (in progress)', html)
        self.assertIn('Second course', html)
        self.assertNotIn('Open course</td>', html)
        # (3x4 + 2x5) / 5 = 4.40 for the semester and the CGPA; 12 + 10 = 22 quality points.
        self.assertIn('<span>Semester GPA</span><strong>4.40</strong>', html)
        self.assertIn('<span>CGPA (1 semester)</span><strong class="is-accent">4.40</strong>', html)
        self.assertIn('<td data-label="Quality points" class="is-num">22</td>', html)
        self.assertIn('<strong>Second Class Upper</strong><span>on current results</span>', html)

    def test_choosing_a_semester_shows_it_and_unknown_or_foreign_semesters_are_refused(self):
        page = self.client_a.get(reverse('student_web:overview'), {'semester': str(self.later.pk)})
        self.assertContains(page, 'Open course')
        self.assertContains(page, 'Not graded')
        for value in ('not-a-uuid', str(self.sem_b.pk)):
            refused = self.client_a.get(reverse('student_web:overview'), {'semester': value})
            self.assertEqual(refused.status_code, 400, value)
            self.assertNotContains(refused, 'Synthetic B course', status_code=400)

    def test_what_if_card_posts_ungraded_courses_to_the_simulator_and_nothing_is_saved(self):
        page = self.client_a.get(reverse('student_web:overview'))
        self.assertContains(page, f'action="{reverse("student_web:predictor")}?semester={self.later.pk}"', html=False)
        self.assertContains(page, f'name="grade_{self.open.pk.hex}" value="A"', html=False)
        response = self.client_a.post(reverse('student_web:predictor') + f'?semester={self.later.pk}',
                                      {'grade_' + self.open.pk.hex: 'A'})
        self.assertEqual(response.status_code, 200)
        # (22 + 3x5) / 8 = 4.625 -> 4.63, up from 4.40 (Second Class Upper) to First Class.
        self.assertContains(response, 'New CGPA would be <strong>4.63</strong>, in First Class', html=False)
        self.assertContains(response, 'Nothing is saved.')
        self.assertIsNone(services.courses.retrieve(self.identity_a, self.open.pk).actual_grade)
        self.assertContains(self.client_a.get(reverse('student_web:overview')), 'is-accent">4.40</strong>', html=False)

    def test_a_graded_pick_alone_gives_no_new_cgpa(self):
        response = self.client_a.post(reverse('student_web:predictor'), {'grade_' + self.course_a.pk.hex: 'A'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'New CGPA would be')

    def test_history_line_and_empty_states(self):
        page = self.client_a.get(reverse('student_web:overview'))
        self.assertContains(page, 'First Class line 4.50')
        self.assertContains(page, 'Line of semester GPAs: Synthetic A semester 4.40.')
        empty = self.client_b.get(reverse('student_web:overview'))
        self.assertContains(empty, 'Every course has a saved grade.')
        services.assignments.delete(self.identity_b, self.task_b.pk,
                                    version=services.assignments.retrieve(self.identity_b, self.task_b.pk).record_version)
        services.courses.delete(self.identity_b, self.course_b.pk,
                                version=services.courses.retrieve(self.identity_b, self.course_b.pk).record_version)
        nothing = self.client_b.get(reverse('student_web:overview'))
        self.assertContains(nothing, 'Your academic story starts here')
        self.assertContains(self.client_b.get(reverse('student_web:results-calculator')), 'Nothing to calculate yet')

    def test_new_tabs_are_owner_only(self):
        for name in ('results-calculator', 'results-history'):
            self.assertRedirects(self.client.get(reverse('student_web:' + name)), reverse('accounts:login'),
                                 fetch_redirect_response=False)
        history = self.client_b.get(reverse('student_web:results-history'))
        self.assertNotContains(history, 'Synthetic A semester')

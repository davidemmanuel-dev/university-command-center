"""UniCommand 2.0 course page (docs/design/unicommand-2.0, phase 3): course colours, materials by week, study
topics, assignments, progress and the student's own notes. Owner-only; notes are the only thing it saves."""
import json
from datetime import date
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from academics import services
from student_web.templatetags.course_tags import colour_of
from .base import WebsiteCase


class CoursePageTests(WebsiteCase):
    def setUp(self):
        super().setUp()
        self.seed()  # course_a: ONE (B) with task_a due 2026-11-11
        self.page_url = reverse('student_web:course', args=[self.course_a.pk])

    def upload(self, title, week=''):
        return self.client_a.post(reverse('student_web:material-upload'), {
            'title': title, 'course_id': str(self.course_a.pk), 'week': week,
            'file': SimpleUploadedFile('notes.txt', b'Synthetic notes for the course page.\n')})

    def test_page_groups_materials_by_week_and_shows_progress_and_assignments(self):
        for title, week in (('Week two notes', '2'), ('Outline', ''), ('Week one notes', '1')):
            self.assertEqual(self.upload(title, week).status_code, 302)
        services.assignments.create(self.identity_a, course_id=self.course_a.pk, title='Finished task',
                                    due_date=date(2026, 11, 1), completed=True)
        services.study_plans.create_with_topics(self.identity_a, course_id=self.course_a.pk, exam_date=date(2027, 1, 20),
                                                review_days=1, topics=[('Synthetic topic', date(2027, 1, 10))])
        page = self.client_a.get(self.page_url)
        html = page.content.decode()
        self.assertContains(page, 'Synthetic A course')
        # Week 1, then week 2, then materials without a week.
        self.assertLess(html.index('Week 1</h3>'), html.index('Week one notes'))
        self.assertLess(html.index('Week one notes'), html.index('Week 2</h3>'))
        self.assertLess(html.index('Week two notes'), html.index('No week set'))
        self.assertLess(html.index('No week set'), html.index('Outline'))
        self.assertContains(page, '<strong>1 / 2</strong>', html=False)  # assignments done
        self.assertContains(page, '<strong>0 / 1</strong>', html=False)  # study topics done
        self.assertContains(page, 'Synthetic topic')
        self.assertContains(page, 'Synthetic A task')
        self.assertContains(page, 'course-pill is-late')
        self.assertContains(page, f'course-c{colour_of(self.course_a)}')

    def test_other_students_and_visitors_cannot_open_it(self):
        self.assertEqual(self.client_b.get(self.page_url).status_code, 404)
        self.assertRedirects(self.client.get(self.page_url), reverse('accounts:login'), fetch_redirect_response=False)
        self.assertEqual(self.client_b.post(reverse('student_web:course-notes', args=[self.course_a.pk]),
                                            {'notes': 'x', 'version': 1}).status_code, 404)
        self.assertEqual(services.courses.retrieve(self.identity_a, self.course_a.pk).notes, '')

    def test_notes_save_with_the_version_and_stale_tabs_are_refused(self):
        url = reverse('student_web:course-notes', args=[self.course_a.pk])
        response = self.client_a.post(url, {'notes': '  Ask about past questions.  ', 'version': 1})
        self.assertRedirects(response, self.page_url, fetch_redirect_response=False)
        course = services.courses.retrieve(self.identity_a, self.course_a.pk)
        self.assertEqual((course.notes, course.record_version, course.actual_grade), ('Ask about past questions.', 2, 'B'))
        stale = self.client_a.post(url, {'notes': 'Older tab', 'version': 1})
        self.assertContains(stale, 'changed in another tab', status_code=409)
        too_long = self.client_a.post(url, {'notes': 'x' * 2001, 'version': 2})
        self.assertEqual(too_long.status_code, 400)
        self.assertEqual(services.courses.retrieve(self.identity_a, self.course_a.pk).notes, 'Ask about past questions.')
        self.assertEqual(self.client_a.post(url, {'notes': 'x', 'version': 2, 'grade': 'A'}).status_code, 400)

    def test_colour_is_chosen_in_the_course_form_and_shown_in_the_list_and_statement(self):
        course = services.courses.retrieve(self.identity_a, self.course_a.pk)
        response = self.client_a.post(reverse('student_web:course-edit', args=[course.pk]), {
            'name': course.name, 'original_code': course.original_code, 'credit_units': '3',
            'semester_id': str(course.semester_id), 'actual_grade': 'B', 'colour': '5', 'version': course.record_version})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(services.courses.retrieve(self.identity_a, course.pk).colour, 5)
        self.assertContains(self.client_a.get(reverse('student_web:course-list')), 'class="course-c5" href')
        self.assertContains(self.client_a.get(reverse('student_web:overview')), 'class="course-c5"')
        refused = self.client_a.post(reverse('student_web:course-edit', args=[course.pk]), {
            'name': course.name, 'original_code': course.original_code, 'credit_units': '3',
            'semester_id': str(course.semester_id), 'actual_grade': 'B', 'colour': '9', 'version': 2})
        self.assertEqual(refused.status_code, 400)
        with self.assertRaises(services.InvalidRecord):
            services.courses.update(self.identity_a, course.pk, version=2, colour=9)

    def test_automatic_colour_is_stable_and_never_saved(self):
        first = colour_of(self.course_a)
        self.assertIn(first, range(1, 9))
        self.assertEqual(colour_of(services.courses.retrieve(self.identity_a, self.course_a.pk)), first)
        self.assertIsNone(services.courses.retrieve(self.identity_a, self.course_a.pk).colour)

    def test_upload_week_is_checked_and_add_material_preselects_the_course(self):
        self.assertEqual(self.upload('Bad week', '31').status_code, 400)
        self.assertEqual(self.upload('Good week', '30').status_code, 302)
        page = self.client_a.get(reverse('student_web:material-upload'), {'course': str(self.course_a.pk)})
        self.assertContains(page, f'<option value="{self.course_a.pk}" selected>', html=False)
        foreign = self.client_a.get(reverse('student_web:material-upload'), {'course': str(self.course_b.pk)})
        self.assertNotContains(foreign, 'selected>Synthetic B', html=False)

    def test_export_includes_colour_notes_and_week(self):
        services.courses.update(self.identity_a, self.course_a.pk, version=1, colour=3, notes='Synthetic note')
        self.upload('Week notes', '4')
        data = json.loads(self.client_a.get(reverse('student_web:data-export')).content)
        self.assertEqual((data['courses'][0]['colour'], data['courses'][0]['notes']), (3, 'Synthetic note'))
        self.assertEqual(data['study_materials'][0]['week'], 4)

    def test_existing_records_keep_their_values(self):
        course = services.courses.retrieve(self.identity_a, self.course_a.pk)
        self.assertEqual((course.colour, course.notes, course.credit_units, course.actual_grade), (None, '', Decimal('3'), 'B'))

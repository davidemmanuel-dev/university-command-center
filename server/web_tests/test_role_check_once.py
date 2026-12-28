"""Speed (owner's choice, December 2026): the full database-role safety check runs once per page
per database login (in DatabaseRoleBoundaryMiddleware), not before every session or account read.
A new or reopened connection, and every direct call, still gets the full check. Synthetic data only."""
from unittest.mock import patch
from django.core.exceptions import ImproperlyConfigured
from django.db import connections
from django.test.utils import CaptureQueriesContext
from accounts import boundary
from academics import ownership
from .base import WebsiteCase

ROLE_CHECK = 'rolsuper OR r.rolbypassrls'


class RoleCheckOncePerPageTests(WebsiteCase):
    def role_checks(self, path):
        self.client_a.get(path)
        with CaptureQueriesContext(connections['auth']) as auth, CaptureQueriesContext(connections['runtime']) as runtime:
            self.assertEqual(self.client_a.get(path).status_code, 200)
        return (sum(ROLE_CHECK in q['sql'] for q in auth.captured_queries),
                sum(ROLE_CHECK in q['sql'] for q in runtime.captured_queries))

    def test_each_page_checks_each_login_once(self):
        self.seed()
        for path in ('/', '/courses/', '/assignments/', '/performance/', '/timetable/'):
            with self.subTest(path=path):
                self.assertEqual(self.role_checks(path), (1, 1))

    def test_a_reopened_connection_is_checked_again(self):
        self.seed()
        for alias, ensure, full in (('auth', boundary.ensure_auth_role, 'require_auth_role'),
                                    ('runtime', lambda: ownership.ensure_runtime_role(connections['runtime']),
                                     'require_runtime_role')):
            with self.subTest(alias=alias):
                module = boundary if alias == 'auth' else ownership
                getattr(module, full)(*(() if alias == 'auth' else (connections['runtime'],)))
                with patch.object(module, full) as checked:
                    ensure()
                    checked.assert_not_called()  # the same live connection already passed
                connections[alias].close()
                with patch.object(module, full) as checked:
                    ensure()
                    checked.assert_called_once()  # a new connection is never trusted unchecked

    def test_a_failing_check_is_never_remembered(self):
        self.seed()
        connections['auth'].close()
        with patch.object(boundary, 'maintain_anywhere_sql', return_value='true'):
            with self.assertRaises(ImproperlyConfigured):
                boundary.ensure_auth_role()
            with self.assertRaises(ImproperlyConfigured):
                boundary.ensure_auth_role()
        boundary.ensure_auth_role()

"""UI2 synthetic real-template checks; runtime behavior is tested on PostgreSQL."""
import argparse
from datetime import date, timedelta
from decimal import Decimal
from importlib.metadata import version
import json
import os
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
import uuid
import test_frontend_foundation_browser as foundation
from academic_logic import academic_summary
from student_web.data import due_this_week, home_view, present, study_streak
from grading_policy import SCALES
from datetime import time as clock_time
from student_web.forms import SemesterFilter
from django.template.loader import render_to_string
from django.test import RequestFactory, override_settings
from django.urls import resolve
from playwright.sync_api import sync_playwright

ROOT = foundation.REPO
TODAY = date(2026, 11, 12)
SCENES = ('empty', 'semester-only', 'ungraded', 'zero', 'graded', 'mixed', 'overdue', 'long')


def html_for(scene, task_limit=None):
    request = RequestFactory().get('/')
    request.resolver_match = resolve('/')
    request.student_identity = object()  # Static presentation marker, never a web capability.
    request.user = NS(username='SyntheticStudentLongName1234567' if scene == 'long' else 'Synthetic preview')
    with override_settings(STUDENT_WEBSITE_ENABLED=True):
        context = foundation.navigation(request)
    semesters = [] if scene == 'empty' else [NS(pk=uuid.UUID(int=1), label='Synthetic semester', display_order=1)]
    courses = []
    if scene not in ('empty', 'semester-only'):
        grades = {'zero': ['F'], 'graded': ['A', 'B'], 'mixed': ['A', 'F', None]}.get(scene, [None])
        if scene == 'graded':
            semesters.append(NS(pk=uuid.UUID(int=2), label='Second synthetic semester', display_order=2))
        for index, grade in enumerate(grades):
            semester = semesters[index % len(semesters)]
            courses.append(NS(pk=uuid.UUID(int=20+index), semester_id=semester.pk, semester=semester,
                              normalized_code='SYN-'+str(index+1), name='Synthetic course',
                              credit_units=Decimal(3), actual_grade=grade))
    records = [dict(code=c.normalized_code, name=c.name, credit_units=c.credit_units,
                    grade=c.actual_grade, semester=str(c.semester_id)) for c in courses]
    summary = present(academic_summary(records), {str(s.pk): s for s in semesters})
    tasks = []
    if courses and scene != 'zero':
        for index in range(2 if scene == 'overdue' else 5):
            tasks.append(NS(pk=uuid.UUID(int=100+index), course=courses[0], completed=False,
                            title=('Synthetic long assignment ' + 'x'*160) if scene == 'long' else f'Synthetic assignment {index+1}',
                            due_date=TODAY+timedelta(days=-(index+1) if scene == 'overdue' else index)))
    if task_limit is not None:
        tasks=tasks[:task_limit]
    totals = dict(total=len(tasks), pending=len(tasks), completed=0,
                  overdue=sum(t.due_date < TODAY for t in tasks))
    selector = SemesterFilter({'semester': str(semesters[0].pk)} if courses else {}, semesters=semesters)
    selector.is_valid()
    selected = selector.cleaned_data.get('semester')
    current = next((r for r in summary['semesters'] if r['semester'] == selected), None)
    context.update(request=request, csrf_token='synthetic-token', messages=[], semesters=semesters, courses=courses,
                   summary=summary, selector=selector, totals=totals,
                   upcoming=[t for t in tasks if t.due_date >= TODAY][:5], today=TODAY,
                   current=current, current_selected=bool(selected))
    # UniCommand 2.0 Home, built by the real home_view from the same synthetic records (no classes or plans).
    week = due_this_week([t for t in tasks if t.due_date >= TODAY], TODAY)
    ws = dict(totals=totals, week=week, summary=summary, standing=None, today_classes=[], today_study=[],
              upcoming=context['upcoming'], semesters=semesters, courses=courses, policy=SCALES['five'],
              streak=study_streak(set(), TODAY), daily_tasks=[], timetable=[], study_plans=[],
              ai_panel={'used_today': 0, 'daily_limit': 50, 'recent': []})
    with override_settings(STUDENT_WEBSITE_ENABLED=True):
        context.update(week=week, home=home_view(ws, TODAY, clock_time(12)), scale={'max': '5.00'})
    html = render_to_string('student_web/dashboard.html', context)
    for name in ('site.css', 'dashboard.css', 'home.css'):
        html = html.replace(f'<link rel="stylesheet" href="/static/student_web/{name}">',
                            '<style>'+(ROOT/'server/student_web/static/student_web'/name).read_text()+'</style>')
    return html.replace('<script defer src="/static/student_web/site.js"></script>',
                        '<script>'+(ROOT/'server/student_web/static/student_web/site.js').read_text()+'</script>')


class DashboardBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        executable = os.environ.get('UCC_CHROMIUM_EXECUTABLE')
        cls.browser = cls.driver.chromium.launch(headless=True, executable_path=executable)
        cls.scenes = {s: html_for(s) for s in SCENES}
        cls.scenes['short'] = html_for('ungraded', task_limit=1)
        print('Browser:', cls.browser.version, 'Playwright:', version('playwright'))
        if OUTPUT:
            (OUTPUT/'browser-metadata.json').write_text(json.dumps(dict(browser=cls.browser.version,
              executable=executable or 'Playwright-managed Chromium', playwright=version('playwright'),
              django=foundation.django.get_version(), fixtures='synthetic static records, real academic_summary; no live sessions'), indent=2)+'\n')

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def page(self, scene='graded', width=1440, height=1000, text=100, javascript=True):
        context = self.browser.new_context(viewport={'width': width, 'height': height}, java_script_enabled=javascript)
        self.addCleanup(context.close)
        context.set_default_timeout(5000)
        page = context.new_page()
        page.set_content(self.scenes[scene].replace('</head>', f'<style>html {{font-size:{text}%}}</style></head>'))
        return page

    def test_required_widths_states_and_evidence(self):
        for scene in SCENES:
            for width in (320, 360, 390, 768, 820, 1024, 1280, 1440):
                with self.subTest(scene=scene, width=width):
                    page = self.page(scene, width)
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                    self.assertEqual(page.locator('h1').count(), 1)
                    if width <= 1100:
                        selectors = ['#home-standing-h', '#home-upcoming-h', '#selected-title', '#performance-title']
                        tops = [page.locator(s).bounding_box()['y'] for s in selectors]
                        self.assertEqual(tops, sorted(tops))
                    if OUTPUT and scene in ('empty', 'ungraded', 'zero', 'graded', 'overdue', 'long') and width in (390, 1440):
                        page.screenshot(path=str(OUTPUT/f'{scene}-{width}.png'), full_page=True)
                    page.close()

    def test_prerequisites_actual_values_and_deadline_states(self):
        for scene, path in (('empty','/semesters/new/'), ('semester-only','/courses/new/'), ('ungraded','/assignments/new/')):
            page = self.page(scene)
            self.assertEqual(page.locator('.home-heading .button:not(.secondary)').get_attribute('href'), path)
            if scene == 'empty':
                self.assertEqual(page.locator('a[href="/courses/new/"],a[href="/assignments/new/"]').count(), 0)
            if scene == 'semester-only':
                self.assertEqual(page.locator('a[href="/assignments/new/"]').count(), 0)
        for scene, value in (('zero','0.00'), ('ungraded','Not graded'), ('graded','4.50'), ('mixed','2.50')):
            page = self.page(scene)
            self.assertEqual(page.locator('#actual-cgpa-value').inner_text(), value)
        page = self.page('overdue', width=390)
        # Home: the overdue work is the next step, above (or level with) the standing card.
        self.assertTrue(page.locator('.home-next.is-late').is_visible())
        self.assertLessEqual(page.locator('.home-next.is-late').bounding_box()['y'], page.locator('#home-standing-h').bounding_box()['y'])
        self.assertIn('Nothing due from today on.', page.locator('.home-card:has(#home-upcoming-h)').inner_text())
        self.assertNotIn('All caught up', page.locator('main').inner_text())

    def test_enlarged_text_short_height_and_400_percent_equivalent_reflow(self):
        for scene in ('empty', 'graded', 'long'):
            for width, height, text in ((1280,500,200), (1440,900,200), (320,200,100)):
                page = self.page(scene, width, height, text, javascript=False)
                self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                h = page.locator('h1').bounding_box()
                self.assertGreater(h['width'], 200)
                # Last primary task remains keyboard reachable, even in the 320x200 reflow viewport.
                target = page.locator('.home-heading .button:not(.secondary)')
                page.locator('.skip-link').focus()
                for _ in range(16):
                    page.keyboard.press('Tab')
                    if target.evaluate('(e)=>e===document.activeElement'):
                        break
                else:
                    self.fail('Primary action is not keyboard reachable')
                r = target.bounding_box()
                self.assertGreaterEqual(r['y'], 0)
                self.assertLessEqual(r['y']+r['height'], height)
                if OUTPUT and scene == 'long' and width == 1280:
                    page.screenshot(path=str(OUTPUT/'long-1280x500-text-200.png'), full_page=True)

    def assert_readable_enlarged_content(self, page, scene):
        metrics=page.evaluate(r"""()=>{
            const summary=document.querySelector('.home-standing').getBoundingClientRect();
            const deadlines=document.querySelector('.home-card:has(#home-upcoming-h)').getBoundingClientRect();
            const main=document.querySelector('.home').getBoundingClientRect();
            const root=parseFloat(getComputedStyle(document.documentElement).fontSize);
            const labels=[...document.querySelectorAll('.home-head h3')].map(e=>{
                const node=e.firstChild, text=node.textContent, splitWords=[];
                for(const match of text.matchAll(/\S+/g)){
                    const range=document.createRange();
                    range.setStart(node,match.index);range.setEnd(node,match.index+match[0].length);
                    splitWords.push(new Set([...range.getClientRects()].map(r=>Math.round(r.top))).size);
                }
                return {height:e.getBoundingClientRect().height,line:parseFloat(getComputedStyle(e).lineHeight),
                        overflow:e.scrollWidth>e.clientWidth,splitWords};
            });
            const rows=[...document.querySelectorAll('.home-card:has(#home-upcoming-h) .home-list li')].map(e=>({
                title:e.querySelector('div').getBoundingClientRect().width,
                height:e.getBoundingClientRect().height,
                chars:e.querySelector('a').textContent.length,
                titleBottom:e.querySelector('a').getBoundingClientRect().bottom,
                dateTop:e.querySelector('time').getBoundingClientRect().top
            }));
            return {summary:{top:summary.top,bottom:summary.bottom,width:summary.width},
                deadlines:{top:deadlines.top,width:deadlines.width},mainWidth:main.width,root,labels,rows};
        }""")
        self.assertGreaterEqual(metrics['deadlines']['top'], metrics['summary']['bottom'],
                                'summary and deadlines must stack when text is enlarged')
        if metrics['root'] >= 32:  # 200% text: Home's cards are one full-width column
            self.assertGreaterEqual(metrics['summary']['width'], metrics['mainWidth']*.95, 'summary and deadlines must stack (full width)')
            self.assertGreaterEqual(metrics['deadlines']['width'], metrics['mainWidth']*.95, 'summary and deadlines must stack (full width)')
        for label in metrics['labels']:
            self.assertFalse(label['overflow'])
            self.assertLessEqual(label['height'],label['line']*2+1)
            self.assertTrue(all(lines==1 for lines in label['splitWords']), 'normal heading words must not split')
        selection=page.locator('.dashboard-semester').evaluate("""e=>{
            const s=getComputedStyle(e),content=e.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight);
            return {content,form:e.firstElementChild.getBoundingClientRect().width};
        }""")
        self.assertGreaterEqual(selection['form'],selection['content']*.95,
                                'selected-semester content must reflow with enlarged text too')
        for row in metrics['rows']:
            self.assertGreaterEqual(row['title'],12*metrics['root'], 'deadline titles need a meaningful text column')  # Home's title column is at least 12rem (home.css)
            # The long fixture is 186 characters, below the real 200-character field bound.
            self.assertLessEqual(row['height'],(16 if scene=='long' else 6)*metrics['root'],
                                 'assignment rows must not become narrow text towers')
        return metrics

    def test_enlarged_content_at_150_and_200_percent(self):
        observations=[]
        for width in (1280,1440):
            for text in (150,200):
                for scene in ('graded','long'):
                    with self.subTest(width=width,text=text,scene=scene):
                        page=self.page(scene,width,900,text,javascript=False)
                        metrics=self.assert_readable_enlarged_content(page,scene)
                        observations.append(dict(scene=scene,width=width,text_percent=text,**metrics))
                        if width==1280 and text==200:
                            self.assertTrue(all(r['dateTop']>=r['titleBottom']-1 for r in metrics['rows']))
                        # Traverse every deadline link by keyboard, deep in the actual content.
                        page.locator('.home-card:has(#home-upcoming-h) .home-head a').focus()
                        for task in page.locator('.home-card:has(#home-upcoming-h) .home-list a').all():
                            page.keyboard.press('Tab')
                            self.assertTrue(task.evaluate('(e)=>e===document.activeElement'))
                            r=task.bounding_box()
                            ring=task.evaluate('(e)=>{const s=getComputedStyle(e);return parseFloat(s.outlineWidth)+parseFloat(s.outlineOffset)}')
                            self.assertGreaterEqual(r['y']-ring,0)
                            self.assertLessEqual(r['y']+r['height']+ring,900)
                            self.assertGreaterEqual(r['x']-ring,0)
                            self.assertLessEqual(r['x']+r['width']+ring,width)
                        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),width)
                        if OUTPUT:
                            page.evaluate('window.scrollTo(0,0)')
                            page.screenshot(path=str(OUTPUT/f'{scene}-{width}-text-{text}-full.png'),full_page=True)
                        page.close()
        if OUTPUT:
            (OUTPUT/'enlarged-content-metrics.json').write_text(json.dumps(observations,indent=2)+'\n')

    def test_original_narrow_layout_mutation_is_rejected(self):
        page=self.page('long',1280,900,200)
        # Restore the reviewed desktop rules in the test page only, never on disk.
        page.add_style_tag(content="""
            .home-top {display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}
            .home-row {display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
            .home-list li {flex-wrap:nowrap}
            .home-list li > div {flex:initial;min-width:0}
        """)
        with self.assertRaisesRegex(AssertionError,'summary and deadlines must stack'):
            self.assert_readable_enlarged_content(page,'long')
        if OUTPUT:
            page.screenshot(path=str(OUTPUT/'negative-original-layout-1280-text-200.png'),full_page=True)

    def test_statistics_can_reflow_to_one_column_and_cards_keep_natural_height(self):
        phone=self.page('graded',320)
        lefts=phone.locator('.home-row > .home-card').evaluate_all('(cards)=>cards.map(c=>Math.round(c.getBoundingClientRect().left))')
        self.assertEqual(len(set(lefts)),1)  # one column on phones
        # Home's cards in one row share a height (approved mockup); the list card grows with long titles.
        short=self.page('short',1440).locator('.home-card:has(#home-upcoming-h)').bounding_box()['height']
        long_page=self.page('long',1440)
        self.assertGreater(long_page.locator('.home-card:has(#home-upcoming-h)').bounding_box()['height'],short)

    def test_mobile_header_actions_stay_next_to_the_intro(self):
        for width in (320,360,390,768,820,1024):
            for scene in ('empty','graded','long'):
                page=self.page(scene,width)
                gap=page.locator('.home-heading').evaluate("""e=>{
                    const intro=e.querySelector('div:first-child > p:last-child').getBoundingClientRect();
                    const actions=e.querySelector('.action-row').getBoundingClientRect();
                    return {gap:actions.top-intro.bottom,limit:2*parseFloat(getComputedStyle(document.documentElement).fontSize)};
                }""")
                self.assertLessEqual(gap['gap'],gap['limit'])
                page.close()

    def assert_keyboard_horizontal_scroll(self, page, region, timeout=5):
        region.focus()
        def scroll_state():
            return region.evaluate("""e => ({clientWidth:e.clientWidth,
                scrollWidth:e.scrollWidth, scrollLeft:e.scrollLeft,
                focused:document.activeElement===e,
                activeTag:document.activeElement.tagName,
                overflowX:getComputedStyle(e).overflowX,
                overflowY:getComputedStyle(e).overflowY,
                visibility:document.visibilityState,
                tableWidth:e.querySelector('table').getBoundingClientRect().width})""")
        print('TABLE_KEYBOARD_BEFORE='+json.dumps(scroll_state()), flush=True)
        before = scroll_state()
        self.assertGreater(before['scrollWidth'], before['clientWidth'])
        self.assertTrue(before['focused'])
        self.assertEqual(before['overflowX'], 'auto')
        page.keyboard.press('ArrowRight')
        # Browser-side rAF polling can stop in java_script_enabled=False contexts.
        # Read native state through separate protocol evaluations instead.
        deadline = time.monotonic() + timeout
        while region.evaluate('e=>e.scrollLeft') <= before['scrollLeft'] and time.monotonic() < deadline:
            time.sleep(.05)
        after = scroll_state()
        print('TABLE_KEYBOARD_AFTER='+json.dumps(after), flush=True)
        self.assertGreater(after['scrollLeft'], before['scrollLeft'])
        self.assertTrue(after['focused'])

    def test_keyboard_scroll_probe_rejects_blocked_arrow_keys(self):
        # Test-only mutation: prove focus/overflow alone cannot satisfy movement.
        page = self.page('graded', width=390)
        region = page.get_by_role('region', name='Semester performance')
        # Owner's choice (no sideways scrolling): phones show this table as cards, so the probe gets a
        # test-only wide table to prove it still rejects blocked arrow keys.
        region.evaluate("e=>{e.style.overflowX='auto';const t=e.querySelector('table');t.style.display='table';t.style.minWidth='900px'}")
        region.evaluate("e=>e.addEventListener('keydown',window.blockArrow=e=>e.preventDefault())")
        with self.assertRaisesRegex(AssertionError, 'not greater than'):
            self.assert_keyboard_horizontal_scroll(page, region, timeout=.3)
        region.evaluate("e=>e.removeEventListener('keydown',window.blockArrow)")
        self.assert_keyboard_horizontal_scroll(page, region)

    def test_nonoverflowing_table_does_not_require_horizontal_scrolling(self):
        page = self.page('graded', width=1440, javascript=False)
        region = page.get_by_role('region', name='Semester performance')
        region.focus()
        self.assertTrue(region.evaluate('e=>e===document.activeElement'))
        self.assertGreaterEqual(region.evaluate('e=>e.clientWidth'),
                                region.evaluate('e=>e.scrollWidth'))
        # The scrolling helper must reject a non-overflowing fixture, rather than
        # falsely require movement where the complete table already fits.
        with self.assertRaisesRegex(AssertionError, 'not greater than'):
            self.assert_keyboard_horizontal_scroll(page, region)
        page.keyboard.press('ArrowRight')
        self.assertEqual(region.evaluate('e=>e.scrollLeft'), 0)
        self.assertTrue(region.evaluate('e=>e===document.activeElement'))

    def test_native_get_selection_and_table_keyboard_without_js(self):
        page = self.page('graded', width=390, javascript=False)
        region = page.get_by_role('region', name='Semester performance')
        self.assertEqual(region.locator('tbody tr').count(), 2)
        # Owner's choice: on phones the table is shown as cards with no sideways scrolling;
        # the region stays reachable from the keyboard.
        region.focus()
        self.assertTrue(region.evaluate('e=>e===document.activeElement'))
        self.assertLessEqual(region.evaluate('e=>e.scrollWidth'), region.evaluate('e=>e.clientWidth'))
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 390)
        captured = []
        def respond(route):
            if 'semester=' in route.request.url:
                captured.append((route.request.method,route.request.url))
                route.fulfill(status=200, content_type='text/html', body='<p>Synthetic selection received</p>')
            else:
                route.fulfill(status=200, content_type='text/html', body=self.scenes['graded'])
        page.route('https://ucc.example.invalid/**', respond)
        page.goto('https://ucc.example.invalid/')
        page.locator('[name=semester]').select_option('00000000-0000-0000-0000-000000000002')
        page.get_by_role('button', name='Show semester GPA').click()
        page.get_by_text('Synthetic selection received').wait_for()
        self.assertEqual(captured[0][0], 'GET')
        self.assertIn('semester=00000000-0000-0000-0000-000000000002', captured[0][1])

    def test_actual_surfaces_text_controls_and_focus_contrast(self):
        def lum(color):
            values = [float(v)/255 for v in re.findall(r'[\d.]+', color)[:3]]
            values = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
            return sum(v*w for v,w in zip(values,(.2126,.7152,.0722)))
        def ratio(a,b):
            lo,hi=sorted((lum(a),lum(b)))
            return (hi+.05)/(lo+.05)
        page=self.page('overdue')
        for selector in ('#actual-cgpa-value','.dashboard-note','.home-late a','.dashboard-quick-actions a'):
            locator=page.locator(selector).first
            colors=foundation.FoundationBrowserTests.painted_colors(self,locator)
            self.assertGreaterEqual(ratio(*colors),4.5)
        populated=self.page('graded')
        colors=foundation.FoundationBrowserTests.painted_colors(self,populated.locator('.home-list span').first)
        self.assertGreaterEqual(ratio(*colors),4.5)
        colors=foundation.FoundationBrowserTests.painted_colors(self,page.locator('select'),'borderTopColor')
        self.assertGreaterEqual(ratio(*colors),3)
        focus=page.locator('html').evaluate('(e)=>getComputedStyle(e).getPropertyValue("--color-focus").trim()')
        focus='rgb('+','.join(str(int(focus[i:i+2],16)) for i in (1,3,5))+')'
        for selector in ('.home-standing','.home-card:has(#home-upcoming-h)','.home-heading'):
            bg=foundation.FoundationBrowserTests.painted_colors(self,page.locator(selector))[1]
            self.assertGreaterEqual(ratio(focus,bg),3)

    def test_glass_fallback_forced_colors_and_reduced_motion(self):
        page = self.page('overdue')
        fallback = self.scenes['overdue'].replace('@supports(backdrop-filter:blur(1px))', '@supports(ucc-unsupported:yes)')
        page.set_content(fallback)
        self.assertEqual(page.locator('.home-standing').evaluate('(e)=>getComputedStyle(e).backgroundColor'), 'rgb(255, 255, 255)')
        page.emulate_media(forced_colors='active', reduced_motion='reduce')
        self.assertEqual(page.locator('.home-standing').evaluate('(e)=>getComputedStyle(e).backdropFilter'), 'none')
        page.locator('.home-late a').focus()
        self.assertEqual(page.locator(':focus').evaluate('(e)=>getComputedStyle(e).outlineStyle'), 'solid')
        self.assertEqual(page.locator('.button').first.evaluate('(e)=>getComputedStyle(e).transitionDuration'), '0s')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots-dir',type=Path)
    args,rest=parser.parse_known_args()
    OUTPUT=args.screenshots_dir
    if OUTPUT: OUTPUT.mkdir(parents=True,exist_ok=True)
    unittest.main(argv=[sys.argv[0],*rest])

# UniCommand 2.0: UX review, design system and build plan

*16 December 2026 · Status: design proposal (pictures only, nothing changed on the live site)*

## 1. What's weak today (found in the current code and pages)

| # | Weakness | Evidence | Effect on students |
|---|---|---|---|
| 1 | **Too much navigation** | 13 sidebar links, some with two names ("Command Centre" in the menu, "Dashboard" on the page) | Hard to find things; looks bigger and more complex than it is |
| 2 | **The dashboard shows everything equally** | About 13 blocks; CGPA and "Due this week" each appear **twice**; a semester selector that "does not save" | No clear answer to "what do I do now?"; long scrolling |
| 3 | **Results are split over 3 pages** | GPA & CGPA, What-If Predictor and Target Planner are separate pages | Students jump around to answer one question |
| 4 | **No course identity** | Courses have no colour; timetable, deadlines and materials look alike | Slow to scan |
| 5 | **Gamification competes with grades** | XP, levels and flame sit beside the CGPA | Distracts from what matters |
| 6 | **Technical wording** | e.g. "Africa/Lagos calendar dates", "display order does not establish chronology" | Students don't understand it |
| 7 | **Style debt** | 22 stylesheets (175 KB), several near their size limits | Inconsistent spacing, buttons and cards; risky to change |
| 8 | **Missing planner features** | No month view, no priority labels, no per-course notes, materials not grouped by week | The app isn't yet the "one place" for coursework |

## 2. Design principles

1. **One question per area.** Home = "what now?", Results = "how am I doing?", Courses = "what's in each course?", Planner = "when?", Study = "help me learn".
2. **Importance sets size.** The next step and standing are big; everything else is compact.
3. **Colour has meaning.** Green = progress or OK, red = late, amber = soon, blue = info, course colours = which course. Never decoration.
4. **Real data only.** Every number comes from saved records; predictions are labelled and never saved. Demo screens carry a "Sample data" label.
5. **Calm by default, lively when it helps.** Option 5's energy appears only in small moments: a done-tick animation, a celebration when a plan finishes.

## 3. Design system (tokens)

**Colours**

| Token | Light | Dark | Used for |
|---|---|---|---|
| brand | `#0B4D3B` | `#EDEDED` (light-grey button, dark text) | Primary buttons; in dark mode the next-step card is charcoal with a green label |
| accent | `#047857` | `#4CC38A` | Links, active nav, focus border |
| progress | `#10B981` | `#3EAF7C` | Gauges, progress bars |
| danger / soft | `#B42318` / `#FDECEA` | `#F0716A` / 13% tint | Late, errors |
| warn / soft | `#9A5B00` / `#FDF1DC` | `#E3A73F` / 13% tint | Due soon, priority |
| bg / surface / raised | `#F5F7F6` / `#FFFFFF` / `#F0F3F1` | `#111111` / `#191919` / `#222222` (neutral, no green tint) | Page, cards, inputs |
| course 1–8 | blue, violet, teal, amber, pink, olive, cyan, orange | softened (`#6C95EE`, `#9C88E8`, `#45B3A4`, `#D7A245`, `#DC739F`, `#8FAE55`, `#55A9C4`, `#DB8A55`) | One per course, chosen at creation, editable |

**Dark mode rule (owner's choice, December 2026):** neutral charcoal greys like Notion, Linear and GitHub. Never a green-tinted black, never neon mint, and green only where it means progress, links or the active page. Every text colour is at least 5.9:1 contrast.

**Type:** Inter for everything. Page title 24/700, section title 14.5/650, body 14/400, label 12/500, data figures 26–34/750 with tabular numbers. The serif is used only on the printable Statement of result.

**Spacing and shape:** 4 px grid (4, 8, 12, 16, 20, 24, 32). Card radius 14, control radius 8, chip radius 999. One subtle shadow in light mode, none in dark.

**Motion:** 150 ms for hover and focus, 220 ms for panels opening, ease-out; everything off with "reduce motion". The focus highlight is a 2 px green border on inputs and a 3 px ring on buttons (already live).

## 4. Information architecture (13 links become 5)

| New section | Contains (existing pages are merged, not removed) |
|---|---|
| **Home** | Next step, standing gauge, today, upcoming, week, study progress, study tools |
| **Results** | Tabs: Statement of result · CGPA calculator · What-if · Target planner · History; grading scale setting |
| **Courses** | Course list by semester → course page: materials by week, topics, assignments, notes, progress |
| **Planner** | Day / Week / Month timetable, assignments with priority and status, reminders |
| **Study** | Quiz, flashcards, summary, practice exams (Pro), mistake bank, revision schedule, progress |

Search (Ctrl K) and Settings move to the sidebar header and footer. On phones there are five bottom tabs with the same names.

## 5. Connected workflows (data flows everywhere)

- **Mark an assignment done** → Home next step, Upcoming, Week, course progress and study streak all update.
- **Add or change a grade** → statement, CGPA, gauge, history and the "keep X.XX+" target all update.
- **Tick a study topic** → course progress, study plan progress and the Home bar update.
- **Change the grading scale** → every GPA recalculates from the saved letters (already built).

## 6. Build plan (one small, tested update at a time)

| Phase | What | New data? |
|---|---|---|
| 0 | Design tokens and new shell: 5-item sidebar, phone bottom tabs, search in header | No |
| 1 | **Home** rebuilt to this design (next-step logic from existing assignments, plans and timetable) | No |
| 2 | **Results** hub: tabs merging overview, predictor and planner; statement layout; PDF | No |
| 3 | **Course colours** and the course page (materials by week, topics, notes) | Yes: course colour, material week, course notes |
| 4 | **Planner**: month view, assignment priority, reminders | Yes: assignment priority |
| 5 | **Study centre** hub and progress; practice exams arrive with Pro | Pro later |
| 6 | States and accessibility pass: empty, loading, error and confirmation everywhere; keyboard check | No |

Each phase keeps forced row-level security, the deletion function, the export, backups and the privacy notice in step, and runs the full test suite before going live.

**Before building:** your GitHub account was renamed, so the repository is now `davidemmanuel-dev/university-command-center`. Start a new Claude session with that repository selected, so updates can be opened, checked and merged automatically.

## 7. Status and hand-over (for the next session)

- **Approved by the owner (16 December 2026):** the UniCommand 2.0 direction in this folder. Option 3 is the base, with option 2's gauge and week, option 4's academic story, the Statement of result for Results, and option 5's energy used sparingly.
- **Dark mode approved:** neutral charcoal (section 3). Light mode as drawn.
- **Mockups:** `mockups/` (the final 2.0 screens, plus the five earlier options for reference). **Source:** `source/` (synthetic data only).
- **Waiting to merge:** branch `feature/no-gold-auth-border`, which carries two changes:
  - a thin green focus border;
  - the **Django 5.2.19 → 5.2.20 security update** (7 security fixes). Merge it first.
- **Next:** Phase 0 (tokens and 5-section shell), then Phase 1 (Home). One small pull request per step, following AGENTS.md.
- **Repository:** now `davidemmanuel-dev/university-command-center`, renamed from `jordandavid1812-creator/university-command-center`.

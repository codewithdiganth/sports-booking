## Phase 1 of 16: Foundation
- Built the Flask app factory, SQLAlchemy/Migrate extensions, and `/health` endpoint.
- Added pytest fixtures, initial dependency list, and local setup notes.
- Tested with the focused health-route test; environment is Python 3.13.14.
- Assumption: the absent phase checklist is represented by 16 milestones for the requested flows.

## Phase 2 of 16: Data model
- Added relational models for customers/admins, venues, courts, bookings, and messages.
- Passwords are stored as Werkzeug hashes; bookings keep explicit reservation and payment states.
- Tested by creating all model tables in the isolated SQLite test database.
- Assumption: active booking records are the source of truth for court availability.

## Phase 3 of 16: Local setup and seed data 
- Added idempotent demo venue/court seeding and an administrator creation CLI command. 
- Verified repeat seeding adds no duplicates and admin passwords are hashed.
- Added pytest coverage for both CLI commands.
- Assumption: sample imagery may load from public Unsplash URLs; the core app remains local and free.

## Phase 4 of 16: Venue discovery
- Built responsive venue catalog, sport/text filters, and venue detail pages with court pricing.
- Fixed a base-template navigation context error found by the first browse test run.
- Verified browse filtering and venue details with the focused tests; both pass.
- Assumption: location search initially matches venue address/name/description without geocoding.

## Phase 5 of 16: Court availability
- Added a date picker, customer-facing hourly slots, and a JSON availability endpoint.
- Active holds, pending checkout, and confirmed bookings block overlapping times; expired holds do not.
- Fixed a Windows `strftime` incompatibility exposed by page-rendering tests; focused tests pass.
- Assumption: opening hours are 08:00-22:00 in the venue's local time.

## Phase 6 of 16: Timed holds
- Added a guest hold form and 10-minute reservation hold with a generated booking reference.
- Hold submission rechecks availability; duplicate and expired/past-time attempts are rejected.
- Verified hold creation, hold form rendering, duplicate prevention, and past-date rejection.
- Assumption: a guest can track with the booking reference and email; no customer password setup is required.

## Phase 7 of 16: Checkout review
- Added a booking summary and checkout handoff that transitions a hold to pending payment.
- Expired unpaid holds are released at checkout and become available again.
- Verified customer details, price, state transition, and expiry behavior.
- Assumption: the 10-minute hold covers the complete checkout/payment window.

## Phase 8 of 16: Demo payment and QR
- Added a no-card, no-charge demo payment step and local QR receipt generation.
- Successful demo payment retains pending venue approval, marks payment paid, and removes hold expiry.
- Verified checkout handoff, payment state, booking ID, and embedded QR image.
- Assumption: payment is simulated only; production payments would require a separately selected provider.

## Phase 9 of 16: Booking tracking
- Added tracking lookup with booking reference plus case-insensitive customer email verification.
- QR and receipt links now open the tracking screen with the reference prefilled.
- Verified matching and mismatched lookup behavior, reference prefilling, and QR receipt flow.
- Assumption: reference alone is not treated as authorization to view customer details.

## Phase 10 of 16: Administrator authentication
- Added session-based admin sign-in/sign-out and an admin-only dashboard guard.
- Added CSRF protection to Flask and state-changing customer/admin forms.
- Verified successful admin login, rejected credentials/customer login, and protected dashboard access.
- Assumption: admin accounts are provisioned only through the local Flask CLI.

## Phase 11 of 16: Booking decisions
- Added a paid-booking queue with admin-only confirm and reject actions.
- Decisions require a paid pending booking; repeated and unauthenticated actions are blocked.
- Verified queue visibility, confirmation timestamp, rejection, and decision authorization.
- Assumption: rejected demo-paid bookings are recorded but are not refunded by the simulated payment system.

## Phase 12 of 16: Booking messages
- Added customer/venue message threads to booking tracking and admin booking details.
- Customer messages require the matching booking reference/email; admin replies require an admin session.
- Verified message persistence across both views and rejection of mismatched customer identity.
- Assumption: messages are plain text, capped at 2,000 characters, and stored locally without email notifications.

## Phase 13 of 16: Operational reports
- Added a date-filtered admin report with booking states, demo-paid revenue, and venue counts.
- Report queries are restricted to administrator sessions and reject invalid date ranges.
- Verified date-bounded rows and paid totals against seeded fixture bookings.
- Assumption: revenue means locally recorded demo-paid booking totals, not refunds or accounting-ledger data.

## Phase 14 of 16: Optional AI assistant
- Added a public assistant page and Gemini REST integration guarded by `GEMINI_API_KEY`.
- Missing-key state explicitly says “AI not configured”; booking flows remain independent.
- Verified no-key responses and configured API parsing with a mocked Gemini response.
- Assumption: a supplied key uses Google's available free-tier quota; no AI request occurs without it.

## Phase 15 of 16: Accessibility and errors
- Added skip navigation, visible keyboard focus, reduced-motion support, and friendly HTTP error pages.
- Added a direct regression check for 404 rendering and main-content keyboard skip.
- Corrected the test expectation to match Werkzeug's actual 404 title; both focused tests pass.
- Assumption: system font loading may fall back gracefully when Google Fonts is unreachable.

## Phase 16 of 16: Final verification
- Added the local run entry point, complete migration/admin/setup instructions, and optional key guidance.
- Added one integrated browser-flow test covering browse, hold, checkout, demo payment/QR, tracking, admin message/confirmation, and reports.
- Applied the migration and seeded local venues; full suite and live customer/admin browser flows passed.
- Fixed a missing hidden CSRF field found in live browser testing and added a regression check.
- Assumption: the app is a single-process local demo; production deployment/security review is out of scope.

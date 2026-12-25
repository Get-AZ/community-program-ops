# Week 5 Live Workshop Pilot Notes

## Pilot Metrics Snapshot
- **Event:** Practical Claude Workflows for Builders (Pilot Workshop)
- **Registrations / RSVPs:** 8 / 8
- **Checked-In Attendees:** <update after toggling check-ins>
- **Approved Follow-Ups:** 4 participants (8 total drafts: 4 Claude, 4 Template)
- **7-Day Exercise Submissions:** <update after logging submissions>

## Friction Observations (Feeds Week 6 Usability Fix)
1. **Staff Section Nesting:** `Live Workshop Check-In (Week 5)` was injected inside the `Follow-Up Review & Approval Gate (Week 3)` expander instead of its own dedicated top-level staff expander.
2. **Duplicate Reporting Header:** `SQL Reporting & Governance Views (Week 4)` renders both an outer `st.expander` title and an inner `st.subheader` with identical text.
3. **7-Day Exercise Submission Capture:** Participants/organizers need a direct UI input to record `followup_submission_url` and flip `followup_completed = TRUE` without SQL edits.

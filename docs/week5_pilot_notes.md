# Week 5 Live Workshop Pilot Notes

## Pilot Metrics Snapshot
- **Event:** Practical Claude Workflows for Builders (Pilot Workshop)
- **Registrations / RSVPs:** 8 / 8
- **Checked-In Attendees:** 8 (100% check-in rate on active roster)
- **Approved Follow-Ups:** 4 participants (8 total drafts: 4 Claude, 4 Template)
- **7-Day Exercise Submissions:** 1 logged (`http://github.com/Get-AZ`), 3 pending follow-up window close

## Friction Observations (Feeds Week 6 Usability Fix)
1. **Staff Section Nesting (Fixed in `7c6b8de`):** `Live Workshop Check-In (Week 5)` originally rendered inside the `Follow-Up Review & Approval Gate (Week 3)` expander instead of its own top-level staff expander.
2. **Duplicate Reporting Header (Fixed in `7c6b8de`):** `SQL Reporting & Governance Views (Week 4)` rendered identical outer expander and inner subheader titles.
3. **7-Day Exercise Self-Service & URL Validation (`w6-1` Target):** Participants currently rely on an organizer to paste their 7-day exercise URL in the staff view, and `http://github.com/Get-AZ` was accepted without `https://` normalization or a participant-facing submission lookup.

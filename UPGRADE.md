# Profile fit update

Save experience writes to your profile and reads it back. Try 1.5, save and refresh. A role without a minimum experience requirement can keep the same score even after saving.

Check fit is available on the dashboard, in Jobs and under Applications. It uses your current profile. A résumé attached to an earlier application can have different skills and experience. The recruiter sees the original submission.

In Pip, try a city with no matching jobs and then ask “What skills am I missing?” A new skills question drops an unsuccessful city filter. On the dashboard Pip can use the suggested role. On other pages it can use the strongest matching open role. You can also name a role, for example “What skills am I missing for Data Analyst?”

# TalentBridge • Application updates

Extract to a fresh folder. Copy the existing working TalentBridge-Inbox/backend/.env to this folder's backend/.env. Keep it private. Keep the same database, SMTP settings and signing secret. Back up Atlas and the existing Docker resumes volume. Start Docker Desktop and double-click Start-Atlas.cmd. This uses the same Compose project, port 8127 and resumes volume. Avoid running both builds together.

## Check with two browser profiles

1. Post a job as a recruiter. In the other browser, sign in as a candidate. Check fit shows an automated estimate based on the candidate profile. Apply opens the form and Confirm application submits it.
2. Open Applications, expand Track application and use Contact recruiter. The envelope also lists conversations. These are in-app messages tied to applications. No email is sent. The latest 100 messages per thread are displayed. Use test content for a demonstration.
3. As the job owner, open the bell, select the new message and reply. The bell checks periodically while visible, or when opened. It lists up to 100 recent updates including existing application history. Mark all as read clears the unread count.
4. Select Review. Looking at an applicant alone leaves the status unchanged. Start review records the review stage. Choose Shortlist, Move to interview, Mark offer extended and Mark hired only when each event has occurred. These actions record decisions and send in-app updates. They do not book meetings or issue contracts.
5. Refresh Applications in the other window. Green checks identify recorded milestones. A direct shortlist leaves In review skipped. Rejection closes pending stages. Reset to submitted starts a new sequence and preserves activity history.
6. Ask Pip “Help me with my application” or “How can I contact the recruiter?” With several applications, include a job title. Pip uses the latest submission by default.

This release adds messages and inbox_reads collections. Retain them in database backups. The old release may not understand new application stages. Do not switch back after using those stages without a compatible migration.

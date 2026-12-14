# Incident Response

## Severity & On-Call
Severity 1 incidents (total outage or data loss risk) page the on-call engineer immediately; response targets are one hour for Enterprise, one business day for Standard. The on-call rotation is a weekly schedule with a secondary backup. Engineers carry one pager at a time to keep context manageable.

## During an Incident
The incident commander communicates status every 30 minutes on the status page and in the incident channel. Mitigation always precedes debugging: roll back first, diagnose later. We never mutate production data during an active Severity 1 unless data loss is ongoing.

## Postmortems
Every Severity 1 and 2 incident gets a blameless postmortem within five business days. Postmortems capture timeline, root cause, contributing factors, and action items with owners and due dates. Action items are tracked like product work and reviewed monthly; repeat incidents escalate the severity of future reviews.
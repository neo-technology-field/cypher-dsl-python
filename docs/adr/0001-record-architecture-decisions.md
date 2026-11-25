# 0001: Record architecture decisions

- Status: accepted.

## Context

- The project mirrors vocabulary and rendering behaviour from a Java implementation while using a
  different language, API shape and test harness. A contributor needs the reasoning behind those
  translations, not just the resulting code.
- Some choices are expensive to reverse once published, for example the supported Python range, the
  dependency boundary and the build tooling.
- Decisions discussed only in chat or an issue tracker are lost when the discussion ends and cannot be
  found from the code they govern.

## Decision

- Keep decisions as Markdown records under `docs/adr/`, numbered in sequence with a short task-shaped
  title.
- Every record has the fields `Status`, `Context`, `Decision`, `Consequences` and
  `Alternatives considered`.
- Accept or reject a proposal by updating its status. Replace an accepted decision with a new
  record and mark the original superseded without rewriting its decision.
- Record choices whose reversal would break a supported contract or require substantial rework across
  the project. Put local design rationale next to the code or in the contributor guide.
- Index the records in `docs/adr/index.md` so that readers reach them from the contributor pages and from
  links in code review.

## Consequences

- A later contributor can see why the Python surface differs from the Java one without repeating the
  investigation.
- Superseded records stay in place so that links keep working. The current decision is the latest accepted
  record for that topic.
- Each significant choice costs a short document to write and maintain. That cost is accepted for
  architectural decisions only.

## Alternatives considered

- Keep records with the code, as chosen. Each decision takes time to write and needs a status update
  when replaced.
- Comments in the source. Close to the change, but invisible to someone choosing a design before reading
  code, and scattered across many files.
- A wiki or shared document store. Not versioned with the code, so it drifts and cannot be reviewed
  alongside the change.
- An issue tracker entry. Good for discussion, poor for a durable statement of what was decided and what
  it costs.

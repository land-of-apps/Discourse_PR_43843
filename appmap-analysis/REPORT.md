# AppMap Runtime Analysis: Discourse pull request 43843 (plain-text views)

**Scope:** `lib/markdown_endpoint/topic_renderer.rb` and the topic route, on Discourse `main` at
`e077161` (November 23, 2026). The code under review arrived in pull request 43843
("FEATURE: Add native Markdown endpoints for topics and lists", merged September 21, 2026) and
is unchanged since. · **Date:** 2026-11-23

> ⚠️ **Beta skill, local analysis only.** Produced with the beta `appmap-analyze` skill
> (getappmap/skills). Nothing was posted to Discourse. Discourse ran in its own test image
> with a real PostgreSQL database and Redis; nothing was mocked. Four scenario tests were
> written for this analysis (`spec/requests/appmap_markdown_whispers_spec.rb`). Every test
> asserts what a reader should see, so a failing test is a finding.

## What the change does

Pull request 43843 lets anyone read a topic or a topic list as plain text (Markdown), by adding
`.md` to the address or asking for `text/markdown`. Staff can post hidden notes called
whispers. Who may see whispers is set by the site setting `whispers_allowed_groups`, and the
forum's usual rule (`Guardian#can_see_whispers?`, used by the topic page) also lets
administrators see them.

## Summary

| Severity | Findings | Action required |
| --- | --- | --- |
| 🔴 High | 0 | |
| 🟡 Medium | 0 | |
| 🟢 Low | 1 | Use the forum's usual rule in the plain-text view (#1) |

Nothing private leaks. The risk runs the other way: an administrator outside the whisper
group sees whispers on the topic page but not in the plain-text view.

## Findings

### 1 · 🟢 LOW: the plain-text view hides whispers from administrators who may see them

**File:** `lib/markdown_endpoint/topic_renderer.rb`, `can_see_whispers?` ·
**Evidence:** `evidence/AppMap_scenarios_..._shows_an_administrator_both_posts_in_the_Markdown_view_the_same_as_the_normal_page.appmap.json`

**What happens.** Alex is an administrator and not in `whispers_allowed_groups`. On the topic
page Alex sees both posts, the whisper included (scenario 2 passes). In the plain-text view
Alex sees one post (scenario 3 fails), and the whisper's own `.md` link answers 404
(scenario 4 fails).

**What the recording shows.** Inside `TopicsController#show`, the topic view loads both posts
with post types 1 to 4, whispers included (`SELECT "posts".* ... WHERE "posts"."id" IN (464, 465)`),
because the usual rule lets an administrator see whispers. Then `MarkdownEndpoint::TopicRenderer#render`
runs its own check, recorded as
`SELECT 1 AS one FROM "group_users" WHERE "group_users"."user_id" = 92 AND "group_users"."group_id" = 45 LIMIT 1`.
No row comes back, so the renderer drops the whisper. (`can_see_whispers?` is private, so the
recorder shows its query, not the call itself.)

**Why it was not caught.** The pull request's own spec expects this: `markdown_endpoints_spec.rb`
"filters whispers according to the configured groups, including for admins" asserts that an
admin does not see the whisper. The second rule was added on purpose, so this is a design
choice to confirm with the maintainers, not an accident.

**Fix (on `appmap-fix`).**

```ruby
def can_see_whispers?
  @guardian.can_see_whispers?(@topic)
end
```

After the fix the recording shows `Guardian#can_see_whispers?` called from the renderer, no
separate group lookup, and both posts written out. All four scenario tests pass, and so do
`markdown_endpoints_spec.rb` (with the one changed expectation) and `topics_controller_spec.rb`:
436 examples, 0 failures.

**Risk of the fix.**

| Risk | Likelihood | What happens | Guard |
| --- | --- | --- | --- |
| The maintainers meant admins to be excluded | Medium | The fix changes intended behavior | Ask first; the changed test makes the choice visible |
| Whispers reach a reader who should not see them | Low | Private notes in plain text | The usual rule is the one the topic page already applies; scenario 1 and the spec's anonymous and plain-user checks still pass |
| Different per-topic rules in the future | Low | The two views drift again | One rule in one place removes the drift |

## Confirmed without the recorder

Scenarios 3 and 4 fail with and without AppMap on `appmap-analyze`, and pass with and without
it on `appmap-fix`. One existing example in `markdown_endpoints_spec.rb` failed once when the two
spec files ran together under the recorder, and passed alone and without the recorder: an
ordering effect, not part of the finding.

## Coverage

The PR's spec (59 examples) runs the plain-text renderer for anonymous users, plain users and
group members, but never for an administrator outside the whisper group, the one reader for whom
the two rules disagree.

## Before and after, as AppMap recorded it

The before graph, the code change and the after graph are side by side in
[`before-after/BEFORE-AFTER.md`](before-after/BEFORE-AFTER.md).

# Steps to replicate

Everything runs in Discourse's own test image, `discourse/discourse_test:release`, which has
Ruby, PostgreSQL, Redis and the gems. A real database and cache are used. Nothing is mocked,
and no live forum is touched.

The analysis ran on Discourse `main` at `e077161` (November 23, 2026). The whisper rule from
pull request 43843 is unchanged there. Branches in this repository:

| Branch | What it is |
| --- | --- |
| `main` | Source snapshots: before PR 43843, PR 43843 merged, and `main` at `e077161` |
| `appmap-analyze` | `main` plus the AppMap setup, four scenario tests, recordings and this report |
| `appmap-fix` | `appmap-analyze` plus the one-line fix and the one test it changes |

## 1. Start the container with its database and cache

```sh
docker pull discourse/discourse_test:release
docker run -d --name dsc --network host -v "$PWD":/src --entrypoint sleep discourse/discourse_test:release infinity
docker exec -u discourse -w /var/www/discourse dsc sh -c '
  mkdir -p tmp/test_data/redis && redis-server --dir tmp/test_data/redis --daemonize yes
  script/start_test_db.rb --skip-run
  (nohup script/start_test_db.rb --skip-setup --exec >/tmp/pg.log 2>&1 &); sleep 8
  RAILS_ENV=test SKIP_MULTISITE=1 LOAD_PLUGINS=0 bundle exec rake db:create db:migrate'
```

The image carries its own copy of Discourse in `/var/www/discourse`. To run this repository's
code instead, check out the branch you want and copy it over that folder (or mount it there).

## 2. Add AppMap

From the `appmap-analyze` branch: `Gemfile` adds `gem "appmap", group: :test`, and
`appmap.yml` records the topics controller, `lib/markdown_endpoint`, the guardian, the topic
view and the user model. Then:

```sh
docker exec -u discourse -w /var/www/discourse dsc sh -c 'bundle config set --local frozen false && bundle install'
```

## 3. Run the four scenario tests (two fail before the fix: that is the finding)

```sh
docker exec -u discourse -w /var/www/discourse dsc sh -c 'LOAD_PLUGINS=0 bin/rspec spec/requests/appmap_markdown_whispers_spec.rb'
```

## 4. Record them, and the PR's own spec

```sh
docker exec -u discourse -w /var/www/discourse dsc sh -c 'APPMAP=true APPMAP_DISPLAY_PARAMS=true LOAD_PLUGINS=0 bin/rspec -r appmap/rspec spec/requests/appmap_markdown_whispers_spec.rb spec/requests/markdown_endpoints_spec.rb'
```

Recordings land in `tmp/appmap/rspec/`. The four scenario recordings are in `evidence/`
(before the fix) and `fix-evidence/` (after it). Every recording of that run is in
`traces/before-fix-all/rspec/`.

## 5. The fix

Check out `appmap-fix` and repeat steps 3 and 4: all four scenario tests pass, and so do
`markdown_endpoints_spec.rb` and `topics_controller_spec.rb` (436 examples).

## 6. Diagrams and video

- `diagrams/trim.py` keeps one request from a recording and drops Rails internals. The notes
  files (`before.notes.json`, `after.notes.json`) go to the appmap-diagram skill's `render.mjs`
  (`--appmap <trimmed recording> --notes <notes> --png`).
- The animated walk-throughs come from the appmap-animated-walkthrough skill (`animate.mjs`).
- `showcase/discourse-pr-43843-analysis/` is the Showcase Studio source (Showcase Studio 1.0.0,
  4:3 export). The voiceover is ElevenLabs (voice Sarah, eleven_multilingual_v2), one file per
  caption, made by `showcase/eleven_vo.py`; each caption's time is pinned to its audio.

Tools: discourse_test image (Ruby 4.0), appmap gem 1.1.1, getappmap/skills appmap-analyze (beta).

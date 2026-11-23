# frozen_string_literal: true

# AppMap scenario tests: who sees staff notes (whispers) in the plain-text (Markdown) view
# of a topic, compared with the normal topic page. Written for the AppMap review of pull
# request 43843. Every test asserts what a reader should see, so a failing test is a finding.
require "rails_helper"

RSpec.describe "AppMap scenarios: whispers in the Markdown view" do
  fab!(:whisperers) { Fabricate(:group, name: "whisperers") }
  fab!(:maya) { Fabricate(:user, username: "maya", trust_level: TrustLevel[2]) } # on the team
  fab!(:alex) { Fabricate(:admin, username: "alex") } # administrator, not on the team
  fab!(:author) { Fabricate(:user, username: "sam") }
  fab!(:topic) { Fabricate(:topic, user: author, title: "Planning the spring release") }
  fab!(:first_post) { Fabricate(:post, topic:, user: author, raw: "Public post everyone can read") }
  fab!(:whisper) { Fabricate(:whisper, topic:, user: maya, raw: "Staff note only staff should read") }

  before do
    SiteSetting.enable_markdown_endpoints = true
    SiteSetting.whispers_allowed_groups = whisperers.id.to_s
    whisperers.add(maya)
  end

  it "shows a team member both posts in the Markdown view" do
    sign_in(maya)
    get "/t/#{topic.slug}/#{topic.id}.md"
    expect(response).to have_http_status(:ok)
    expect(response.body).to include(first_post.raw, whisper.raw)
  end

  it "shows an administrator both posts on the normal topic page" do
    sign_in(alex)
    get "/t/#{topic.slug}/#{topic.id}.json"
    expect(response).to have_http_status(:ok)
    ids = response.parsed_body["post_stream"]["posts"].map { |p| p["id"] }
    expect(ids).to include(first_post.id, whisper.id)
  end

  it "shows an administrator both posts in the Markdown view, the same as the normal page" do
    sign_in(alex)
    get "/t/#{topic.slug}/#{topic.id}.md"
    expect(response).to have_http_status(:ok)
    expect(response.body).to include(first_post.raw, whisper.raw)
  end

  it "lets an administrator open the staff note's own Markdown link" do
    sign_in(alex)
    get "/t/#{topic.slug}/#{topic.id}/#{whisper.post_number}.md"
    expect(response).to have_http_status(:ok)
    expect(response.body).to include(whisper.raw)
  end
end

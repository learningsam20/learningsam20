# Portfolio selection and visual direction

## Editorial goal

Position Sam around reliable, governed agent systems, with enough product range
to show the same ideas applied beyond infrastructure. Lead with what a project
does and the engineering decision that makes it worth opening—not a wall of
badges, star counts, or unverified business-impact numbers.

The review covered the 74 public repositories returned by GitHub on December 5,
2026. Eleven candidates received a README review. Selection reflects documented
capabilities and available artifacts, not a code audit, a runtime test, or proof
that cloud deployments are currently online.

## The six featured projects

| Order | Project | Why feature it | Visual treatment |
| :--- | :--- | :--- | :--- |
| 1 | IncidentTwin | Clearest reliability story: checkpoints, incident context, approval-gated action | Actual command-center screenshot; link to walkthrough |
| 2 | Agent Control Plane | Strong complement: identity, policy, delegation, audit chain, lineage | Actual governance console; link to repository video |
| 3 | Agent Flow / Azure | Adds cloud-native orchestration and identity rather than another generic chat app | Workflow canvas from the project's `media/workflow.png`; link to demo |
| 4 | CloudServe Assistant | Adds evaluation discipline, deterministic routing, and retrieval | Labeled pipeline illustration, not a fabricated product screenshot; evaluation and code links |
| 5 | Sahyog Care Companion | Shows an end-to-end, role-aware product with review boundaries | Actual doctor-scribe screenshot; synthetic/public-data and medical-device caveat |
| 6 | VeraFit AI | Adds visual/product breadth and parallel specialist workflows | Existing try-on screenshot; describe as a prototype without validated-outcome claims |

## Kept in “More work”

- **SetuHaul:** strong logistics workflow, but less incremental signal after the
  six above. Retained as a discoverable project rather than dropped.
- **BioMed Hybrid Search:** good focused retrieval work; CloudServe already owns
  the retrieval/evaluation slot in the first six.
- **Cloud-native Agent Flow:** broader multi-cloud architecture, but the Azure
  project has a clearer documented walkthrough and screenshot entry point.
  Revisit when a comparable cross-cloud demonstration is available.
- **NovaMart / Strands:** relevant AWS-specific depth; avoid crowding the hero
  grid with several support-agent projects.

JurisFlow is a reasonable future rotation for a legal-tech audience. Forks,
empty repositories, older coursework, and generic experiments are not the best
first impression for this positioning. A fork is not presented as original work.

## Presentation rules

- Six features in three two-column GitHub-native tables, ordered by complementary
  engineering signal. Each project occupies one continuous cell, removing internal
  horizontal dividers without relying on CSS GitHub strips. Fixed-height media
  and feature panels precede the variable-height native story, preserving
  alignment. Pin the same six repositories manually on the profile.
- Light/dark images use `<picture>` with a normal light fallback.
- Project titles and stories remain native HTML text. Plain titles have compact
  source/video icons beside them, with an evaluation icon where applicable.
  Prominent technical features are presented as equal-sized capsule grids with
  descriptive alternative text; there are no redundant source-code footer links.
- Screenshots use contain scaling rather than cropping away controls.
- No external stats-card services, tracking badges, autoplay, or animated typing.
- Prefer video, code, and committed evaluation evidence to potentially dormant
  “Live” endpoints. No hosted-demo uptime was verified during this work.
- No unsupported claims of production readiness, clinical validation, fit
  prediction accuracy, or measured customer impact.
- The masthead and opening emphasize emerging technology, rapid experimentation,
  and end-to-end systems instead of a personal-name heading. Experience is shown
  through project mechanisms, not invented years, titles, or speed metrics.
- The header reads “From emerging tech to working systems.” with
  “Apps · Applied AI · Cloud · Innovation” and
  “Analyze. Explore. Build. Keep learning.” The opening carries the motto:
  “Solve the issue—tech or otherwise. Understand the problem. Choose what works.”
  “Recent work” introduces the projects without a redundant description.
  “How I work” is a four-part visual sequence with a complete text alternative.
- Capsule images have transparent surroundings in both themes. The HTML preview
  retains each source's original theme identity across repeated toggle cycles,
  rather than inferring it from a media attribute it has already changed.

## Maintenance

Edit `sample-apps.json`, run `python scripts/render_readme.py`, then run
`python -m unittest discover -s tests -v`.

The existing profile-refresh workflow still uses the same data source, script,
and generated asset directory. It must not be bypassed with a README-only edit,
or a later scheduled run could overwrite the design.

The source screenshots remain in `assets/thumbs/`. The two additions were copied
from the featured repositories' existing public documentation; the CloudServe
pipeline is generated locally by the renderer. No new remote image dependency
is required to display the profile.

# 2027 core contributor intake: proposal, not open

Owner review only. The route is `content/apply/_index.md`, marked as a Zola draft. A normal site build does not contain `/apply/`, and there is no navbar, footer or search link. A draft build exposes a fictional-data-only interactive mock-up. Form controls have IDs but no names or form action, no application endpoint, no local/session storage, no cookie, no signature capture and no application analytics. Preview and clear controls never transmit input. Do not enter real applicant data. Browser/OS-level autofill or session restore is outside Wawona's control.

## Open the preview

Build with the repository's pinned Zola 0.22.1, after materializing the existing verified Gallery assets exactly as for the normal build:

```sh
bash scripts/check-gallery-archive.sh
zola build --drafts
python3 scripts/test-maintainer-application.py --built-dir public --engine chromium
zola serve --drafts
# Navigate to http://127.0.0.1:1111/apply/
```

A default `zola build` must not produce `public/apply/index.html`. Do not use a public production deployment for preview.

## Human process

Alex confirmed on December 28, 2026 that Wawona is an independent, unincorporated, noncommercial open-source project. It is not a registered nonprofit or established employer. Do not represent sponsor or fiscal-host status, charitable deductibility, incorporation or employment. Explore an appropriate fiscal host or other arrangements later if necessary, with legal and accounting review. Independent interest in contributing to public FOSS work does not in itself require incorporation.

The intended cohort is eight humans including the founder, across seven proposed workstreams. Applicants describe their relevant public work, approach to reviewing changes produced with AI, preferred responsibility and sustainable availability, and a possible 2027 milestone.

The commitment is voluntary, not assigned unpaid labor. No mandatory hours, paid-tool subscription, artificial commit quota, promise of wages, funding, reimbursement or equity. Participants should be free to decline an issue, reduce participation or leave without penalty. Acknowledge the actual project status, applicable local laws and the responsible entity/organizer before publication. Review eligibility for this voluntary arrangement with counsel; open-source licensing is not itself a labor-law determination.

After private intake, invite a two-way conversation. An applicant can optionally discuss an existing contribution or make a normal open-source contribution they independently choose. Do not require a free trial, unremunerated trial assignment or assigned product deliverable in order to apply. Review the real examples, rather than interpreting the length, style or number of commits as a proxy for ability.

### Draft manual review rubric

Use the same rubric for everyone; a reviewer records concrete examples, rationale and questions, then discusses those with the applicant. No automatic scoring, ranking, or rejection, no assessment of protected traits, no requests for government IDs, citizenship, date of birth, financial details, credentials, school/employer privileges or access to private code. Respect accessibility needs without asking for medical information.

| Dimension | Points | Evidence |
| --- | ---: | --- |
| Technical judgment | 25 | Explains boundaries, risks, alternatives, and a concrete choice relevant to the proposed role. |
| Human-led agent verification | 25 | Understands and verifies AI-produced changes, catches failures, and can own the result independently. Applicants without AI experience can describe a sound review approach. |
| Reproducible evidence and review | 25 | Tests meaningful behavior, reports limitations and negative controls honestly, and asks for or performs independent review. |
| Collaboration and North Star alignment | 15 | Clear communication, respect for peers, shared infrastructure first, platform-native UI and truthful support claims. |
| Sustainable availability | 10 | Realistic self-selected participation plan, communication and handoff when availability changes. Do not reward raw hours or penalize care or access constraints. |

The rubric helps a conversation, not a numerical admission threshold. Alex selects only after human review and mutual agreement. Discuss scoped onboarding and a backup for each workstream. Grant repository permissions incrementally with least privilege after demonstrated trust; do not allow agent-only approval or access to release signing, account ownership, or secrets.

## Private intake choices (no setup, fees or submissions authorized yet)

| Option | Fit and limits |
| --- | --- |
| Dedicated Google Form, owned by the approved project account | Recommended initial option for this small cohort. No extra hosting or custom PII service. Confirm actual account eligibility/free usage. Collect only the fields listed on the preview, disable public response summaries and unnecessary collaboration, no attachment upload, no auto-publication or third-party analytics. Use the private response tab; avoid linked spreadsheet copies unless access and deletion are managed separately. Confirm applicants can access the form and configure a private response receipt. The production Wawona page links to the verified form with a clear Google-hosted destination and actual privacy notice. |
| Private project mailbox | Possible fallback for accessibility or account-access restrictions, explicitly designated and verified by the owner. No application email address is assumed. Private responses and limited reviewer access; acknowledge receipt. Manual effort is greater, but data stays out of repositories. |
| New first-party Vercel intake | Possible later if project status, the Hobby plan's personal/non-commercial restrictions, security and data processor requirements are confirmed. Never reuse the existing beta-survey worker, credentials, or GitHub inbox. A separately scoped private datastore, access control, server-side schema and limits, abuse controls, encrypted storage, disabled payload logging, retention/deletion, origin policy and no-charge usage bounds would need independent testing and approval. Do not implement an intake endpoint until these exist. |

Official references: [Google Forms response management](https://support.google.com/docs/answer/139706?hl=en), [response access and publishing](https://support.google.com/docs/answer/2839588), [response spreadsheet permissions](https://support.google.com/docs/answer/2917686?hl=en), [Vercel Hobby terms](https://vercel.com/legal/terms), [Hobby limits](https://vercel.com/docs/plans/hobby). Do not treat GitHub issues, even private issues, as the applicant datastore. No applicant data belongs in commits, CI artifacts or agent prompts.

## Privacy and signing release gates

1. Confirm responsible legal party and contributor arrangement with appropriate counsel; establish a monitored private contact/account. Obtain approval of the actual privacy notice and service terms before opening intake.
2. Minimize information and prevent public visibility. Only the necessary human reviewers have access. State purpose, recipients/processor, actual retention, how to request access/correction/deletion and how applicants receive a receipt. Proposed retention: delete unsuccessful applications 90 days after decision unless applicant separately opts in to a future cohort. Delete copies in all storage locations too. Accepted signer records use a separate counsel-approved retention schedule, not a public roster.
3. Provision intake independently of the beta survey. Use fictional submissions from an unauthenticated clean browser, verify restricted access and no data in logs/public URLs, exercise deletion, abuse handling, accessibility and response closure. Verify receipt and private review before linking anything. If responding requires a Google account, disclose that and offer an accessible private alternative after approval.
4. Separate application from acceptance and execution of the agreement. No application checkbox is a signature. Send the reviewed versioned agreement privately only after mutual agreement. Provide a retainable copy and time to ask questions. Use a counsel-approved electronic-signature process with explicit intent, verified attribution, timestamp, exact version/hash, both parties' acceptance, secure delivery and an audit trail. Preserve both parties' signed copies; never put them in public GitHub, and do not collect applicant legal names/signatures during initial screening.
5. Original contributions remain licensed under the project's applicable open-source licenses. If adopted, use a clearly published Developer Certificate of Origin sign-off mechanism without broad assignment of unrelated IP. Publish human conduct, security reporting, governance and AI-review policies only after their actual reporting and review channels have been established.
6. Funding is neither guaranteed nor a selection requirement. If funds arrive, handle grant restrictions, accounting, conflicts and allocation openly. Any compensated work requires a separate approved written agreement and budget before the paid work starts. No compensation promise can be inferred from voluntary contribution or acceptance into the cohort.
7. Only after gates pass and owner explicitly approves opening applications, remove the draft-only guard, replace the fictional preview with true private intake, add reviewed privacy/terms text and appropriate public navigation, and verify the deployed route. Keep production applications closed by default.

References for legal review (not legal advice): [Washington volunteer guidance](https://lni.wa.gov/workers-rights/wages/minimum-wage/internships-apprenticeships-and-volunteers), [U.S. Department of Labor nonprofit fact sheet](https://www.dol.gov/agencies/whd/fact-sheets/14a-flsa-non-profits), [Washington electronic transactions law](https://app.leg.wa.gov/RCW/default.aspx?cite=1.80.060), [Developer Certificate of Origin](https://developercertificate.org/). Specific legal entity, classification, actual signature validity and privacy obligations require qualified review.

## Draft verification (December 28, 2026)

- Source base: `7a12d8e4b4d2800686c321db638df26c3d1ab97e`.
- Gallery materialization verified 45 approved entries, 66 catalog entries, zero tombstones.
- Zola 0.22.1 draft build: passed; production build: passed, route, search entry and sitemap entry absent.
- Playwright Firefox 153: ten light/dark viewport combinations (320, 390, 768, 1440, 1780 CSS px) passed layout, required/email validation, fictional input, zero POST or input disclosure in network/storage, keyboard disclosure and reset, actual shared page navigation and back, and no JavaScript errors. JavaScript-disabled direct entry remained readable with both preview buttons disabled and no submitting form.
- Chromium not run: system wrapper lacked the Chromium executable; official Playwright Chrome for Testing download returned HTTP 403 or connection reset. WebKit not run: downloaded successfully but the environment lacked GTK 4 and Graphene libraries. Both remain browser test gates. Physical iOS/Android device tests not run.
- Final real Firefox captures inspected by the implementer. Independent visual review remains open.

- 830c417fb9ff98b73d9cf7afd37ae8112540f10880e6afc266c3f212774c39b1  firefox-light-1440-overview.png
- 482648f8947e797f5b94e790a415f17c5de3da400d0ee76fa5c5ac2b99f2ec74  firefox-dark-390-form.png

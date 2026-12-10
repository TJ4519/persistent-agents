# LangChain’s internal GTM Agent

LangChain built a shared sales desk that works between conversations. Its highest-value documented workflow takes a lead, checks whether outreach is appropriate, builds a sourced draft, and puts it in reach of the responsible rep. The same agent also supports account prioritization, specialist research, daily and weekly briefs, and document preparation across a deal. This is LangChain's internal product. The [pinned Persistent Agent template](04-upstream-examples.md) is a separate, general-purpose example of the same platform.

## One lead through the published system

1. **Arrival and suppression.** The engineering account begins with a new Salesforce lead. The agent checks recent outreach and support history before writing. A live desk needs a dependable answer to both questions. For example, a missing record and an affirmative finding that nobody has reached out support different decisions.
2. **Grounding.** The eligible lead is joined to the account and relationship. The case report describes Salesforce, Gong, and LinkedIn, and Exa as a fallback for sparse internal context. The selected playbook changes with an existing customer, a warm relationship, or a cold contact.
3. **Draft with evidence.** A rep sees the personalized candidate, reasons, and sources in a Slack DM. Keeping the evidence by the draft makes the review decision quick and produces better feedback than a free-standing rating.
4. **Disposition.** The rep can send, edit, or cancel. Approved outreach can lead to follow-up options. The builders first state a blanket approval requirement, then describe a later 48-hour auto-send exception for silver leads. That is a documented change or exception. The public report gives no precise definition of silver, deployment rules, overrides, or current default. The prototype chooses local draft review and leaves outbound sending outside its scope.
5. **Transfer.** The implementation report says substantive edits produce structured style observations keyed to the rep in PostgreSQL, which later drafts read. A weekly compaction job curates them. Feedback, actions, and eventual outcomes are linked back to traces for analysis. A rep preference and a team-wide practice therefore need different evidence and scope. [Original engineering report](https://www.langchain.com/blog/how-we-built-langchains-gtm-agent), [Citizen Evaluator](https://www.langchain.com/blog/citizen-evaluator-developer).

## Other work the same system owns

| Motion | Context | Product of the run |
|---|---|---|
| Account intelligence | Salesforce and BigQuery, call and support history, external company signals. The earlier report describes differentiated research workers for sales and deployed engineering. | Evidence-backed account opportunities, risks, or interventions in periodic briefs. |
| On-demand queries | Authorized user, CRM, calls, usage and other connected data | Answers inside the team's conversations, including jobs the builders say users discovered organically. |
| Daily and pre-meeting routines | User scheduling request, calendar, deal stage and existing work | Opt-in briefs and proposed next artifacts. |
| Deal artifacts | Salesforce account, shared Drive folder, leadership-approved templates, brand kit, owners and stage rules | A draft and handoff with gaps marked. The write-up describes building with Python, rendering via LibreOffice, checking pages visually and delivering editable assets with previews. |

The artifact article is unusually concrete about the source of quality. Stage rules tell the agent which document belongs in a deal. The shared account folder gives subsequent work access to actual rep changes. Leadership owns the templates and supplies corrections. Review consumes real time, so the authors added a stopping rule after observing repeated unnecessary self-reviews. This stack addresses a different job from lead drafting and has independent file, render, and delivery requirements. [Sales artifacts](https://www.langchain.com/blog/gtm-agent-high-quality-sales-artifacts), [Proactive agents](https://www.langchain.com/blog/what-weve-learned-building-proactive-agents).

## What has to exist to run it

| Required property | Publicly reported embodiment | Local port |
|---|---|---|
| Match a trigger to the right entity and owner | Salesforce intake, scheduled briefs and calendar context | Authenticate an intake, bind it to a fixture owner, record a stable event ID |
| Check eligibility against current business records | Recent-contact and support checks precede outreach | Positive evidence for each mandatory check. A missing record defers work and can produce a bounded future recheck |
| Apply business knowledge and show the receipt | Relationship-sensitive skills, tool output, sources and rationale | Versioned Markdown with a bounded context packet and evidence IDs the worker can validate |
| Keep scoped human judgment retrievable | Rep edits, per-rep memory, weekly maintenance. A later platform report also describes private and team scopes | An authenticated owner approves a sourced lesson, and the next Codex session receives it only in scope |
| Review and resume without depending on a window | Slack DMs, scheduled runs, a web bulk-review UI and managed deployments | Durable proposal IDs, same state over CLI and HTTP, stored decisions |
| Use the right principal for the operation | Shared Salesforce access, user-delegated email in DMs, gateway credentials and sandboxing | Distinct local authenticated reps, read-only team summary, a local worker identity. Credentials for real systems require their own design |
| Evaluate the path and effect | Mocked APIs and tool-order checks in CI, trace-linked review actions and delayed business results | Repeat public synthetic proofs with real Codex runs, plus scripted checks of authority and duplicate/skip behavior |

[Company harness](https://www.langchain.com/blog/components-building-company-harness), [GTM Engineering](https://www.langchain.com/blog/how-we-built-langchains-gtm-agent), [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents).

A reproduction of the original deployment would require LangChain's source, production model and tool configuration, signal taxonomy, data schema and ingestion, chosen OAuth and service principals, authorized contents, normal and exception workflows, templates, evaluator assets, review UX and exact runtime versions. Public evidence supports the functional shapes above. It does not establish the repository location, exact current send rules, prompts, schemas, customer data, or settings. LangChain's published gains are self-reported, and the source does not establish a controlled counterfactual for the complete deployment.

## What the existing Codex subscription supplies

The local Codex CLI can sign in to ChatGPT, run non-interactively, and return a structured result. This makes it usable as a bounded workspace worker. CLI access is subject to the plan's usage limits. A ChatGPT login does not supply a Salesforce identity, domain evidence, a scheduler, a durable inbox, or an always-running machine. API-key authentication is a separate path and is unnecessary for the local prototype. [Codex authentication](https://learn.chatgpt.com/docs/auth), [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode).

A workspace-first toolbox makes the workflow legible before the model gets involved. The goal, decision rules, and evidence structure live in the repo. The runtime retrieves the right account, checks which facts are known and what actor is in scope, then creates a small packet. Codex writes a candidate with source IDs. The state store retains the candidate, the action reviewer took, and the evidence revision, so a fresh task has a reason to behave differently. A scheduler can invoke the same pathway later. There is no need to depend on one permanent conversation to retain the work.

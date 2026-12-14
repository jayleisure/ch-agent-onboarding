# ClickHouse Cloud: First-Run Experience Teardown

_Signup to sample data, observed as a new user on December 14, 2026  |  Jialee Chau_

## How I did this
I signed up for the free trial as a brand-new user and went from the signup form to the sample-data import, noting every moment I hesitated. I used Claude to help organize my notes and pressure-test the recommendations. This is one session from one new user, with no access to ClickHouse's analytics, so everything below is a hypothesis to test, not a conclusion.

## How I'd measure success
Activation: a first successful query on data (sample or my own), ideally in the first session. Headline metric: time from signup to first query. Guardrails: trial credits spent per organization, support contacts, and trial-to-paid conversion. ClickHouse's own definition of activation may differ, and agreeing on it with the Growth lead and data science would be my first step.

## What already works
- The password field checks each rule live, so there is no guessing after submitting.
- Sample datasets are available inside the console, a few clicks from signup.
- The Data sources page already has a "Let your coding agent load your data" card, which shows the team is treating agents as users.
- The trial length is visible from the first screen, so there are no billing surprises.

## Friction findings

### 1. Signup asks for more than it needs
**What I saw:** The form had a company name field and a free-text "How did you hear about us?" field beside the password, and the terms checkbox was already ticked.

**Why it matters:** Every extra field at the top of the funnel costs completions, and a pre-ticked consent box deserves a second look from legal.

**What I'd test:** Remove company name, make the source question a one-tap choice shown later, and replace the checkbox with a "By continuing you agree to..." line.

### 2. The "Check your email" screen doesn't help me reach my inbox
**What I saw:** The dark primary button was "Resend confirmation link". There was no shortcut to open my email, no spam-folder hint, and no way to correct a mistyped address from this screen.

**Why it matters:** Email verification is a natural place for new users to drift away, and the emphasized action is the one most people don't need.

**What I'd test:** Add "Open Gmail / Outlook" buttons and a spam hint, make resend a delayed secondary link, and continue automatically in the original tab once the email is verified.

### 3. The first screen after verification asks a hard question with no guidance
**What I saw:** I was asked to choose between "Real-time analytics", "Observability", and "Data warehousing". The descriptions use terms like "lakehouse flexibility", the audience tags overlap ("Developers" and "Everyone"), and nothing says what to pick if I'm just exploring. The only visible button was "Skip personalization", so I wasn't sure whether to click a card or skip. The header also showed an organization name auto-generated from my email address, with an underscore where the @ was.

**Why it matters:** It is the first decision a new user faces, and it asks them to know their use case before they have seen the product. "Skip" reads as the main button but opts out of help.

**What I'd test:** Ask one plain question ("What do you want to do first?") with outcome-based choices: "Try it on sample data (about 2 minutes)" marked Recommended, "Analyze my own data", and "Connect my app or agent". Show "Step 1 of 3".

### 4. Default service settings are sized for production, not a first look
**What I saw:** The setup screen defaulted to 16 to 120 GiB of memory per replica and 2 replicas, with a choice of AWS, GCP, or Azure and terms like "replica" and "GiB" that aren't explained. A note said the region would be auto-selected.

**Why it matters:** A trial user with limited credits can't tell what these defaults will cost, so the safe-feeling move is to hesitate.

**What I'd test:** One-click "Create service" with small trial defaults and a plain line ("Uses your trial credits and idles when not in use"), with provider, region, and scaling under "Customize".

### 5. Data sources: seven equal-weight paths, and the fastest is the least prominent
**What I saw:** The page offered a coding-agent card, ClickPipes, a data catalog, "Connect with your app", "Upload file", "Add sample data", and "Create an empty table". The two fastest ways to see data (sample data and file upload) were small tiles under the larger cards. A banner said the service was still provisioning without saying what I could do meanwhile, and "Add a payment method" sat in the sidebar from the first minute.

**Why it matters:** More equally weighted choices means more hesitation, and a payment prompt at minute zero competes with the first-value moment.

**What I'd test:** Make "Load sample data" the single recommended action with a progress checklist (Create service, Load data, Run your first query), put the other paths under "More ways to load data", and show the payment prompt after the first query or as credits run low.

### 6. The sample-data step has two confirmations and no progress
**What I saw:** Each dataset had a "Get started" button, then an "Import dataset" button on the next step, then a "Loading data" spinner with no time estimate. Datasets were labeled by size (1.1 GB, 4 GB, 930 MB) rather than by what I could learn from them.

**Why it matters:** Two confirm clicks plus an open-ended spinner invites people to leave, and file size tells a newcomer nothing about which dataset to choose.

**What I'd test:** One-click import of a recommended dataset with a row count and estimated time, a progress bar, and an automatic jump into the SQL console with a starter query filled in.

### 7. The empty state after import doesn't say what to do next
**What I saw:** On the monitoring overview, the page said "No tables with data found" beside a seven-day chart with nothing in it, with no button to open the SQL console or retry the import. The API keys page, which an agent would need, sits inside a long account menu.

**Why it matters:** An empty screen with no next step is a dead end at the moment a new user is closest to value, and for agents the front door (the API key) is hard to find.

**What I'd test:** Replace the empty state with a next-step card ("Run your first query"), and surface "Create API key" in the Connect flow and beside the agent card.

## Experiments, in priority order
1. **Recommended sample-data path with a ready-to-run query (findings 5 to 7).** Success: Share of new organizations with a successful query in the first session; time to first query. Guardrail: Share who later connect their own data.
2. **Outcome-based question replaces "Personalize your experience" (finding 3).** Success: Signup-to-service-created rate; skip rate. Guardrail: Downstream activation by chosen use case.
3. **Trial-safe default service settings (finding 4).** Success: Service-created rate; credits spent per trial organization. Guardrail: Performance complaints and support contacts.
4. **Lighter signup and verification screens (findings 1 and 2).** Success: Signup completion; email verification within 10 minutes. Guardrail: Spam or fake signups.
5. **Payment prompt at milestones instead of day zero (finding 5).** Success: Share reaching a first query. Guardrail: Trial-to-paid conversion.

## Agent experience (AX)
- Agent-initiated access. Today the agent card asks a person to copy a prompt and download a key. An agent could instead request access and show a one-time code that the person approves in one click, the way many command-line tools sign in.
- A first-value check an agent can call. One call that confirms the service is running and a sample table is queryable, so both the agent and the metrics know when onboarding succeeded. My prototype, ch-agent-onboarding, does a small version of this by timing seconds to first query.
- One activation metric for both. Measure agent and human paths with the same definition so improving one doesn't quietly break the other.

## Next steps
First 30 days: agree the activation definition with the Growth lead and data science, build the signup-to-first-query funnel, and run experiment 1 first, since it addresses the largest share of what I saw.
